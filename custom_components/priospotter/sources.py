"""Turn what Home Assistant knows into entries."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.components import persistent_notification
from homeassistant.const import STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import State
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util

from . import engine as e
from .const import (
    CALENDARS, CONF_AHEAD, CONF_COLD, CONF_ENTITY, CONF_EVE, CONF_FOR, CONF_LEVEL, CONF_LIGHTS, CONF_MINUTES,
    CONF_OPENINGS, CONF_PARCELS, CONF_SKIP, CONF_SYSTEM, CONF_TEST, CONF_VALUE, DAYS_AHEAD, LIGHTS, NOTICES, OPENINGS,
    PARCELS, REPAIRS, RULE, RULES, TASKS, UPDATES,
)
from .engine import Item

if TYPE_CHECKING:
    from .manager import Manager

GONE = (STATE_UNAVAILABLE, STATE_UNKNOWN)
RAINY = ("rainy", "pouring", "lightning-rainy", "snowy-rainy", "hail")
STORMY = ("lightning", "lightning-rainy", "exceptional")
STORM_KMH = 60
SPEED = {"km/h": 1, "m/s": 3.6, "mph": 1.609, "kn": 1.852, "ft/s": 1.097}
# Rain gets in through these, a gate or a lock does not mind.
WET = ("window", "door", "opening")
# Notifications that somebody has to look at.
# What somebody else has written can be left out by its title.
SKIPPABLE = (TASKS, NOTICES, REPAIRS)
URGENT = ("invalid_config", "http-login")


def name_of(state: State) -> str:
    """The name as somebody would say it."""
    return e.shorten(state.name)


def is_open(state: State) -> bool | None:
    """Open or unlocked, None while the sensor is silent."""
    if state.state in GONE:
        return None
    return state.state in (STATE_ON, "open", "opening", "unlocked", "unlocking")


def tasks(m: Manager, now: datetime) -> list[Item]:
    """To-do lists, message boxes included."""
    found, last = [], now.date() + timedelta(days=m.data.get(CONF_AHEAD, DAYS_AHEAD))
    for entity, rows in m.tasks.items():
        for row in rows:
            title, body = str(row.get("summary") or ""), str(row.get("description") or "")
            level, due, whole, more = e.read_level(title, body), None, False, e.readable(body)
            if raw := row.get("due"):
                moment, whole = _moment(raw)
                due = moment.timestamp()
                if moment.date() <= now.date():
                    level = min(e.TODAY if level is None else level, e.TODAY)
                    late = moment.date() < now.date()
                    note = m.text("overdue", date=f"{moment:%d.%m.}") if late else m.text("due") if whole else m.text("due_time", time=f"{moment:%H:%M}")
                elif level is None and moment.date() > last:
                    continue
                else:
                    note = m.text("due_on", date=f"{moment:%d.%m.}")
                more = f"{note}. {more}" if more else note
            uid = str(row.get("uid") or title)
            found.append(
                Item(f"{TASKS}:{entity}:{uid}", TASKS, e.INFO if level is None else level, e.plain(title), more[:400],
                     due=due, whole=whole, marks=frozenset({title}), entity=entity, origin=("todo", entity, uid))
            )
    return found


def notices(m: Manager, now: datetime) -> list[Item]:
    """The bell of Home Assistant."""
    return [
        Item(f"{NOTICES}:{key}", NOTICES, e.WARNING if key in URGENT else e.INFO, e.plain(str(n["title"] or n["message"].split("\n")[0]))[:120],
             e.readable(str(n["message"]))[:400] if n["title"] else "", n["created_at"].timestamp(),
             marks=frozenset({n["created_at"].isoformat()}), origin=("notice", key))
        for key, n in m.notices.items()
    ]


def repairs(m: Manager, now: datetime) -> list[Item]:
    """What Home Assistant wants to have repaired."""
    found = []
    for (domain, issue), entry in ir.async_get(m.hass).issues.items():
        if not entry.active or entry.dismissed_version is not None:
            continue
        title = m.issue_title(domain, entry.translation_key or issue, entry.translation_placeholders)
        serious = entry.severity in (ir.IssueSeverity.CRITICAL, ir.IssueSeverity.ERROR)
        found.append(Item(f"{REPAIRS}:{domain}:{issue}", REPAIRS, e.WARNING if serious else e.INFO, title, since=entry.created.timestamp()))
    return found


def updates(m: Manager, now: datetime) -> list[Item]:
    """All updates in one line at the very end."""
    waiting = [s for s in m.hass.states.async_all("update") if s.state == STATE_ON]
    if not waiting:
        return []
    names = sorted(str(s.attributes.get("title") or name_of(s)) for s in waiting)
    return [
        Item(UPDATES, UPDATES, e.QUIET, m.text("update" if len(waiting) == 1 else "updates", n=len(waiting)), ", ".join(names),
             marks=frozenset(f"{s.entity_id}@{s.attributes.get('latest_version')}" for s in waiting))
    ]


def openings(m: Manager, now: datetime) -> list[Item]:
    """Windows, doors, gates and locks, but only when it matters."""
    found = []
    for entity in m.data.get(CONF_OPENINGS, []):
        state = m.hass.states.get(entity)
        since = m.since(f"open:{entity}", is_open(state) if state else None, state)
        if state is None or since is None:
            continue
        lock, reasons, brief, marks, level = entity.startswith("lock."), [], [], {f"open:{since:.0f}"}, e.TODAY
        if m.away:
            reasons.append(m.text("away"))
            brief.append(m.text("away_brief"))
            marks.add("away")
            level = e.WARNING
        if state.attributes.get("device_class") in WET and not lock:
            for mark in ("storm", "rain"):
                if m.weather.get(mark):
                    reasons.append(m.weather[mark])
                    brief.append(m.weather[mark])
                    marks.add(mark)
                    level = e.WARNING
            outside, opened = m.outside, dt_util.as_local(dt_util.utc_from_timestamp(since))
            if not reasons and outside is not None and outside < m.data.get(CONF_COLD, 12) and now.timestamp() - since >= m.data.get(CONF_MINUTES, 30) * 60:
                reasons.append(m.text("cold", time=f"{opened:%H:%M}", temp=round(outside)))
                brief.append(f"{round(outside)} °C")
        if reasons:
            title = m.text("unlocked" if lock else "open", name=name_of(state))
            found.append(
                Item(f"{OPENINGS}:{entity}", OPENINGS, level, title, " · ".join(reasons),
                     since, brief=f"{title} · {brief[-1]}", marks=frozenset(marks), entity=entity)
            )
    return found


def lights(m: Manager, now: datetime) -> list[Item]:
    """Forgotten lights, once everybody is gone."""
    on = [s for x in m.data.get(CONF_LIGHTS, []) if (s := m.hass.states.get(x)) and s.state == STATE_ON]
    if not on or not m.away:
        return []
    names = ", ".join(sorted(name_of(s) for s in on))
    title = m.text("light", names=names) if len(on) == 1 else m.text("lights", n=len(on))
    return [Item(LIGHTS, LIGHTS, e.TODAY, title, names if len(on) > 1 else "", max(s.last_changed.timestamp() for s in on),
                 marks=frozenset(s.entity_id for s in on), entity=on[0].entity_id if len(on) == 1 else None)]


def calendars(m: Manager, now: datetime) -> list[Item]:
    """Today and tomorrow."""
    found, seen = [], set()
    for entity, rows in m.events.items():
        eve = entity in m.data.get(CONF_EVE, [])
        for row in rows:
            (start, whole), (end, _) = _moment(row["start"]), _moment(row["end"])
            title, day = str(row.get("summary") or "?"), start.date()
            key = (title, row["start"])
            if end <= now or day > now.date() + timedelta(days=1) or key in seen:
                continue
            seen.add(key)
            tomorrow, soon = day > now.date(), not whole and start - now <= timedelta(hours=2)
            # Bins go out the evening before, or early the next morning.
            put_out = eve and ((tomorrow and now.hour >= 17) or (day == now.date() and now.hour < 10))
            label = "tomorrow_day" if whole and tomorrow else "tomorrow" if tomorrow else "day" if whole or day < now.date() else "today"
            found.append(
                Item(f"{CALENDARS}:{entity}:{row['start']}:{title}", CALENDARS, e.TODAY if soon or put_out else e.INFO,
                     m.text(label, title=title, time=f"{start:%H:%M}"), str(row.get("location") or ""), due=max(start, dt_util.start_of_local_day(now)).timestamp(), whole=True,
                     brief=title if whole or day < now.date() else f"{start:%H:%M} {title}", entity=entity)
            )
    return found


def parcels(m: Manager, now: datetime) -> list[Item]:
    """Sensors that count parcels."""
    found = []
    for entity in m.data.get(CONF_PARCELS, []):
        state = m.hass.states.get(entity)
        try:
            count = int(float(state.state)) if state else 0
        except ValueError, OverflowError:
            continue
        if state and count > 0:
            found.append(Item(f"{PARCELS}:{entity}", PARCELS, e.INFO, f"{e.shorten(state.name.rsplit(' | ', 1)[-1])}: {count}", since=state.last_changed.timestamp(),
                              marks=frozenset(str(x) for x in range(1, min(count, 99) + 1)), entity=entity))
    return found


def rules(m: Manager, now: datetime) -> list[Item]:
    """What the owner wants to know besides."""
    found = []
    for sub in m.entry.subentries.values():
        if sub.subentry_type != RULE:
            continue
        rule, state = sub.data, m.hass.states.get(sub.data[CONF_ENTITY])
        raw = state.state if state else STATE_UNAVAILABLE
        met = e.compare(raw, rule[CONF_TEST], str(rule.get(CONF_VALUE, "")))
        silent = raw in GONE and rule[CONF_TEST] != "missing"
        since = m.since(f"rule:{sub.subentry_id}", None if silent else met, state)
        if since is None or silent or now.timestamp() - since < rule.get(CONF_FOR, 0) * 60:
            continue
        unit = state.attributes.get("unit_of_measurement") if state else None
        value = f"{raw} {unit}" if unit else raw
        found.append(Item(f"{RULES}:{sub.subentry_id}", RULES, e.LEVELS.index(rule[CONF_LEVEL]), sub.title.replace("{state}", value),
                          "" if state is None or "{state}" in sub.title else f"{name_of(state)}: {value}",
                          since, marks=frozenset({f"on:{since:.0f}"}), entity=rule[CONF_ENTITY]))
    return found


def collect(m: Manager, now: datetime) -> list[Item]:
    """Everything there is, sorted."""
    system = m.data.get(CONF_SYSTEM, [])
    found = [*tasks(m, now), *openings(m, now), *lights(m, now), *calendars(m, now), *parcels(m, now), *rules(m, now)]
    for key, read in ((NOTICES, notices), (REPAIRS, repairs), (UPDATES, updates)):
        if key in system:
            found += read(m, now)
    skip = m.data.get(CONF_SKIP, [])
    return e.order(i for i in found if i.source not in SKIPPABLE or not e.skipped(i.title, skip))


def read_weather(m: Manager, state: State | None, forecast: list[dict[str, Any]], now: datetime) -> dict[str, str]:
    """Rain and storm, now and within the next three hours."""
    if state is None or state.state in GONE:
        return {}
    found: dict[str, str] = {}
    unit = SPEED.get(state.attributes.get("wind_speed_unit", "km/h"), 1)
    if state.state in RAINY:
        found["rain"] = m.text("raining")
    if state.state in STORMY or (state.attributes.get("wind_gust_speed") or 0) * unit >= STORM_KMH:
        found["storm"] = m.text("storm")
    for hour in forecast:
        start = dt_util.parse_datetime(str(hour.get("datetime")))
        if start is None or not now - timedelta(hours=1) < start <= now + timedelta(hours=3):
            continue
        if "rain" not in found and start > now and (hour.get("condition") in RAINY or (hour.get("precipitation") or 0) >= 0.3):
            found["rain"] = m.text("rain", time=f"{dt_util.as_local(start):%H:%M}")
        if hour.get("condition") in STORMY or (hour.get("wind_gust_speed") or 0) * unit >= STORM_KMH:
            found.setdefault("storm", m.text("storm"))
    return found


def current_notices(m: Manager) -> dict[str, Any]:
    """The bell has no public way to read it, listening is the public part."""
    return dict(persistent_notification._async_get_or_create_notifications(m.hass))


def _moment(value: Any) -> tuple[datetime, bool]:
    """A date is a whole day in local time."""
    if isinstance(value, datetime):
        return dt_util.as_local(value), False
    if isinstance(value, date):
        return dt_util.start_of_local_day(value), True
    if len(value) <= 10:
        return dt_util.start_of_local_day(date.fromisoformat(value)), True
    return dt_util.as_local(datetime.fromisoformat(value)), False


