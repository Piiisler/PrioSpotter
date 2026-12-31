"""Watches the sources, keeps what is hidden and refreshes the widgets."""

import logging
from collections.abc import Iterable
from datetime import datetime, timedelta
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.components.todo import TodoListEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, State, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import (
    TrackStates,
    async_call_later,
    async_track_state_change_filtered,
    async_track_time_interval,
)
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.helpers.translation import async_get_translations
from homeassistant.util import dt as dt_util

from . import sources
from .const import (
    CALM_SECONDS, CONF_CALENDARS, CONF_ENTITY, CONF_EVE, CONF_LIGHTS, CONF_NOTIFY, CONF_OPENINGS,
    CONF_PARCELS, CONF_SOURCES, CONF_TASKS, CONF_TEMP, CONF_WATCH, CONF_WEATHER, DOMAIN, FETCH, LIST,
    PUSH_IMPORTANT, PUSH_INFO, PUSH_PER_DAY, RULE, SAVE_SECONDS, SIGNAL, SOURCES, TICK,
)
from .engine import Hidden, Item, order
from .texts import text

_LOGGER = logging.getLogger(__name__)
type PrioSpotterConfigEntry = ConfigEntry[Manager]


def refuse(key: str) -> ServiceValidationError:
    """An error with a translated reason."""
    return ServiceValidationError(key, translation_domain=DOMAIN, translation_key=key)


class Manager:
    """The one place where everything comes together."""

    def __init__(self, hass: HomeAssistant, entry: PrioSpotterConfigEntry) -> None:
        self.hass, self.entry, self.data = hass, entry, entry.data
        self.items: list[Item] = []
        self.tasks: dict[str, list[dict[str, Any]]] = {}
        self.events: dict[str, list[dict[str, Any]]] = {}
        self.notices: dict[str, Any] = {}
        self.weather: dict[str, str] = {}
        self.hidden: dict[str, Hidden] = {}
        self._forecast: list[dict[str, Any]] = []
        self._titles: dict[str, str] = {}
        self._times: dict[str, float] = {}
        self._store = Store[dict[str, Any]](hass, 1, f"{DOMAIN}.{entry.entry_id}")
        self._off: list[CALLBACK_TYPE] = []
        self._calm: CALLBACK_TYPE | None = None
        self._last: Any = None
        self._fetching = self._again = False
        self._push = {key: Push(hass, sub.data[CONF_NOTIFY], sub.data.get(CONF_WATCH, False)) for key, sub in self.lists.items() if sub.data.get(CONF_NOTIFY)}

    @property
    def lists(self) -> dict[str, Any]:
        """One list per person."""
        return {k: s for k, s in self.entry.subentries.items() if s.subentry_type == LIST}

    def text(self, key: str, **values: object) -> str:
        """A sentence in the language of the system."""
        return text(self.hass.config.language, key, **values)

    # Life

    async def async_start(self) -> None:
        """Load the memory and start to listen."""
        saved = await self._store.async_load() or {}
        self._times = saved.get("times", {})
        self.hidden = {key: Hidden(saved.get("hidden", {}).get(key)) for key in self.lists}
        self.notices = sources.current_notices(self)
        entities = {
            *self.data.get(CONF_OPENINGS, []), *self.data.get(CONF_LIGHTS, []), *self.data.get(CONF_PARCELS, []),
            *(s.data[CONF_ENTITY] for s in self.entry.subentries.values() if s.subentry_type == RULE),
        }
        entities |= {x for key in (CONF_TEMP, CONF_WEATHER) if (x := self.data.get(key))}
        self._slow = {*self.data.get(CONF_TASKS, []), *self._calendars, *([self.data[CONF_WEATHER]] if self.data.get(CONF_WEATHER) else [])}
        track = async_track_state_change_filtered(self.hass, TrackStates(False, entities | self._slow, {"update", "person"}), self._changed)
        self._off += [
            track.async_remove,
            async_track_time_interval(self.hass, self._tick, TICK),
            async_track_time_interval(self.hass, self._refetch, FETCH),
            self.hass.bus.async_listen(ir.EVENT_REPAIRS_ISSUE_REGISTRY_UPDATED, self._refetch),
            persistent_notification.async_register_callback(self.hass, self._bell),
            async_at_started(self.hass, self.async_fetch),
        ]
        self.build()

    async def async_stop(self) -> None:
        """Let go of everything."""
        for off in [*self._off, *([self._calm] if self._calm else []), *(p.stop for p in self._push.values())]:
            off()
        self._off, self._calm = [], None
        await self._store.async_save(self._memory())

    async def async_remove(self) -> None:
        """Forget everything."""
        await self._store.async_remove()

    @callback
    def _memory(self) -> dict[str, Any]:
        return {"hidden": {k: h.book for k, h in self.hidden.items()}, "times": self._times}

    # News

    @callback
    def _changed(self, event: Event[Any]) -> None:
        if event.data["entity_id"] in self._slow:
            self._refetch()
        else:
            self._soon()

    @callback
    def _bell(self, kind: persistent_notification.UpdateType, news: dict[str, Any]) -> None:
        self.notices = sources.current_notices(self)
        self._soon()

    @callback
    def _tick(self, now: datetime) -> None:
        self.build()

    @callback
    def _refetch(self, *_: Any) -> None:
        self.entry.async_create_background_task(self.hass, self.async_fetch(), f"{DOMAIN} fetch")

    @callback
    def _soon(self) -> None:
        if self._calm is None:
            self._calm = async_call_later(self.hass, CALM_SECONDS, self._calmed)

    @callback
    def _calmed(self, now: datetime) -> None:
        self._calm = None
        self.build()

    @property
    def _calendars(self) -> list[str]:
        return list(dict.fromkeys([*self.data.get(CONF_CALENDARS, []), *self.data.get(CONF_EVE, [])]))

    async def async_fetch(self, *_: Any) -> None:
        """Ask everything that does not simply have a state."""
        if self._fetching:
            self._again = True
            return
        self._fetching = True
        try:
            while True:
                self._again = False
                await self._fetch()
                if not self._again:
                    break
        finally:
            self._fetching = False
        self.build()

    async def _fetch(self) -> None:
        start = dt_util.start_of_local_day()
        for entity in self.data.get(CONF_TASKS, []):
            if (answer := await self._ask("todo", "get_items", entity, status=["needs_action"])) is not None:
                self.tasks[entity] = answer.get("items", [])
        for entity in self._calendars:
            days = {"start_date_time": start.isoformat(), "end_date_time": (start + timedelta(days=2)).isoformat()}
            if (answer := await self._ask("calendar", "get_events", entity, **days)) is not None:
                self.events[entity] = answer.get("events", [])
        if entity := self.data.get(CONF_WEATHER):
            answer = await self._ask("weather", "get_forecasts", entity, type="hourly")
            self._forecast = (answer or {}).get("forecast") or []
        domains = {domain for domain, _ in ir.async_get(self.hass).issues}
        self._titles = await async_get_translations(self.hass, self.hass.config.language, "issues", domains) if domains else {}

    async def _ask(self, domain: str, action: str, entity: str, **data: Any) -> dict[str, Any] | None:
        """The answer of one entity. None keeps what was known, a silent source is no empty one."""
        state = self.hass.states.get(entity)
        if state is None or state.state == "unavailable" or not self.hass.services.has_service(domain, action):
            return None
        try:
            answer = await self.hass.services.async_call(domain, action, data, blocking=True, return_response=True, target={"entity_id": [entity]})
        except (HomeAssistantError, TimeoutError) as err:
            _LOGGER.debug("No answer from %s: %s", entity, err)
            return None
        return (answer or {}).get(entity)  # type: ignore[return-value]

    # What the sources need

    @property
    def away(self) -> bool:
        """Nobody at home. If the place of one person is unknown, nobody can tell."""
        # People without a phone or tracker are never anywhere.
        people = [s for s in self.hass.states.async_all("person") if s.attributes.get("device_trackers") != []]
        return bool(people) and not any(s.state in ("home", *sources.GONE) for s in people)

    @property
    def outside(self) -> float | None:
        """Outdoor temperature from the sensor or else from the weather."""
        sensor, weather = self.hass.states.get(self.data.get(CONF_TEMP) or "-"), self.hass.states.get(self.data.get(CONF_WEATHER) or "-")
        for value in (sensor and sensor.state, weather and weather.attributes.get("temperature")):
            try:
                return float(value)  # type: ignore[arg-type]
            except TypeError, ValueError:
                continue
        return None

    def since(self, key: str, active: bool | None, state: State | None) -> float | None:
        """Since when something has been the case, over restarts. A silent sensor changes nothing."""
        if active:
            if key not in self._times:
                self._times[key] = (state.last_changed if state else dt_util.utcnow()).timestamp()
                self._save()
        elif active is False and self._times.pop(key, None):
            self._save()
        return self._times.get(key)

    def issue_title(self, domain: str, key: str, placeholders: dict[str, str] | None) -> str:
        """The headline of a repair as the settings show it."""
        title = self._titles.get(f"component.{domain}.issues.{key}.title")
        try:
            return title.format(**(placeholders or {})) if title else self.text("repair", domain=domain)
        except (KeyError, IndexError, ValueError):
            return self.text("repair", domain=domain)

    # The lists

    @callback
    def build(self) -> None:
        """Put everything together and tell whoever listens, if something changed."""
        now = dt_util.now()
        self.weather = sources.read_weather(self, self._state(CONF_WEATHER), self._forecast, now)
        self.items = sources.collect(self, now)
        seen = {key: tuple([(i.uid, i.line, i.text) for i in half(key)] for half in (self.important, self.infos)) for key in self.lists}
        if seen == self._last:
            return
        for key, push in self._push.items():
            push.news(self._last is None or seen[key][0] != self._last[key][0])
        self._last = seen
        async_dispatcher_send(self.hass, SIGNAL)

    def _state(self, key: str) -> State | None:
        return self.hass.states.get(self.data.get(key) or "-")

    def wanted(self, list_id: str) -> Iterable[Item]:
        """What this person wants to see at all."""
        chosen = self.lists[list_id].data.get(CONF_SOURCES, SOURCES)
        return (i for i in self.items if i.source in chosen)

    def visible(self, list_id: str) -> list[Item]:
        """What is left after ticking off."""
        now, hidden = dt_util.utcnow().timestamp(), self.hidden[list_id]
        return order(i for i in self.wanted(list_id) if not hidden.hides(i, now))

    def important(self, list_id: str) -> list[Item]:
        """The upper half."""
        return [i for i in self.visible(list_id) if i.important]

    def infos(self, list_id: str) -> list[Item]:
        """The lower half."""
        return [i for i in self.visible(list_id) if not i.important]

    def find(self, list_id: str, uid: str) -> Item:
        """One entry of a list."""
        if list_id not in self.lists:
            raise refuse("no_list")
        if item := next((i for i in self.wanted(list_id) if i.uid == uid), None):
            return item
        raise refuse("gone")

    async def async_done(self, list_id: str, uid: str) -> None:
        """Ticked off: finished at its origin where that is possible, otherwise hidden until something new."""
        item, now = self.find(list_id, uid), dt_util.utcnow().timestamp()
        match item.origin:
            case ("todo", entity, task) if self._can_finish(entity):
                await self.hass.services.async_call("todo", "update_item", {"item": task, "status": "completed"}, blocking=True, target={"entity_id": [entity]})
                self.tasks[entity] = [r for r in self.tasks.get(entity, []) if str(r.get("uid") or r.get("summary")) != task]
            case ("notice", key):
                persistent_notification.async_dismiss(self.hass, key)
            case _:
                self.hidden[list_id].hide(item, now)
        self._after()

    def _can_finish(self, entity: str) -> bool:
        state = self.hass.states.get(entity)
        return bool(state and state.attributes.get("supported_features", 0) & TodoListEntityFeature.UPDATE_TODO_ITEM)

    @callback
    def snooze(self, list_id: str, uid: str, until: datetime) -> None:
        """Put off."""
        item, now = self.find(list_id, uid), dt_util.utcnow().timestamp()
        if until.timestamp() <= now:
            raise refuse("past")
        self.hidden[list_id].hide(item, now, until.timestamp())
        self._after()

    @callback
    def restore(self, list_id: str) -> None:
        """Show everything again."""
        if list_id not in self.lists:
            raise refuse("no_list")
        self.hidden[list_id] = Hidden()
        self._after()

    def _after(self) -> None:
        self._save()
        self.build()

    @callback
    def _save(self) -> None:
        now = dt_util.utcnow().timestamp()
        for hidden in self.hidden.values():
            hidden.prune(now)
        self._store.async_delay_save(self._memory, SAVE_SECONDS)


class Push:
    """Asks the phone to reload its widgets, as rarely as iOS wants it."""

    def __init__(self, hass: HomeAssistant, target: str, watch: bool) -> None:
        self.hass, self.target, self.watch = hass, target.removeprefix("notify."), watch
        self.sent: list[float] = []
        self._timer: CALLBACK_TYPE | None = None
        self._at = float("inf")

    @callback
    def news(self, important: bool) -> None:
        """Send at once if the last time is long enough ago, otherwise later."""
        now = dt_util.utcnow().timestamp()
        at = max(now, (self.sent[-1] if self.sent else 0) + (PUSH_IMPORTANT if important else PUSH_INFO))
        if at < self._at:
            self.stop()
            self._at, self._timer = at, async_call_later(self.hass, at - now, self._send)

    @callback
    def stop(self) -> None:
        """Send nothing more."""
        if self._timer:
            self._timer()
        self._timer, self._at = None, float("inf")

    async def _send(self, _: datetime) -> None:
        self._timer, self._at = None, float("inf")
        now = dt_util.utcnow().timestamp()
        self.sent = [x for x in self.sent if now - x < 86400]
        if len(self.sent) >= PUSH_PER_DAY or not self.hass.services.has_service("notify", self.target):
            return
        self.sent.append(now)
        for message in ("update_widgets", *(["update_complications"] if self.watch else [])):
            await self.hass.services.async_call("notify", self.target, {"message": message})


def own_lists(hass: HomeAssistant) -> set[str]:
    """Our own to-do lists must never be a source."""
    return {x.entity_id for x in er.async_get(hass).entities.values() if x.platform == DOMAIN}


