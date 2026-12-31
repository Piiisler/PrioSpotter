"""Guided setup: what to watch, the house, the first list. Lists and rules can be added later."""

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry, ConfigFlow, ConfigFlowResult, ConfigSubentryFlow, OptionsFlow, SubentryFlowResult,
)
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.selector import (
    BooleanSelector, EntitySelector, NumberSelector, SelectSelector, TextSelector,
)

from .const import (
    ABOVE, BELOW, CONF_AHEAD, CONF_CALENDARS, CONF_COLD, CONF_ENTITY, CONF_EVE, CONF_FOR, CONF_LEVEL, CONF_LIGHTS,
    CONF_MINUTES, CONF_NOTIFY, CONF_OPENINGS, CONF_PARCELS, CONF_SKIP, CONF_SOURCES, CONF_SYSTEM, CONF_TASKS,
    CONF_TEMP, CONF_TEST, CONF_VALUE, CONF_WATCH, CONF_WEATHER, DAYS_AHEAD, DOMAIN, LIST, MISSING, NOTICES,
    REPAIRS, RULE, SOURCES, TESTS, UPDATES,
)
from .engine import LEVELS
from .manager import own_lists

SYSTEM = [NOTICES, REPAIRS, UPDATES]


def _entities(*filters: dict[str, Any], without: set[str] = frozenset(), many: bool = True) -> EntitySelector:  # type: ignore[assignment]
    return EntitySelector({"multiple": many, "filter": list(filters), **({"exclude_entities": sorted(without)} if without else {})})  # type: ignore[typeddict-item]


def _select(options: list[str], key: str, many: bool = False) -> SelectSelector:
    return SelectSelector({"options": options, "multiple": many, "translation_key": key, "mode": "list" if many else "dropdown"})  # type: ignore[typeddict-item]


def _number(unit: str, low: float, high: float) -> NumberSelector:
    return NumberSelector({"min": low, "max": high, "step": 1, "mode": "box", "unit_of_measurement": unit})  # type: ignore[typeddict-item]


def _watch(hass: HomeAssistant) -> vol.Schema:
    return vol.Schema(
        {
            vol.Optional(CONF_TASKS): _entities({"domain": "todo"}, without=own_lists(hass)),
            vol.Required(CONF_AHEAD, default=DAYS_AHEAD): _number("d", 0, 365),
            vol.Optional(CONF_CALENDARS): _entities({"domain": "calendar"}),
            vol.Optional(CONF_EVE): _entities({"domain": "calendar"}),
            vol.Optional(CONF_PARCELS): _entities({"domain": "sensor"}),
            vol.Optional(CONF_SYSTEM): _select(SYSTEM, CONF_SYSTEM, True),
            vol.Optional(CONF_SKIP): TextSelector({"multiple": True}),
        }
    )


HOUSE = vol.Schema(
    {
        vol.Optional(CONF_OPENINGS): _entities(
            {"domain": "binary_sensor", "device_class": ["window", "door", "opening", "garage_door"]},
            {"domain": "cover", "device_class": ["garage", "gate", "door", "window"]},
            {"domain": "lock"},
        ),
        vol.Optional(CONF_LIGHTS): _entities({"domain": "light"}),
        vol.Optional(CONF_WEATHER): _entities({"domain": "weather"}, many=False),
        vol.Optional(CONF_TEMP): _entities({"domain": "sensor", "device_class": "temperature"}, many=False),
        vol.Required(CONF_COLD, default=12): _number("°C", -30, 30),
        vol.Required(CONF_MINUTES, default=30): _number("min", 1, 1440),
    }
)


def _phones(hass: HomeAssistant) -> list[str]:
    return sorted(x for x in hass.services.async_services_for_domain("notify") if x.startswith("mobile_app_"))


def _list(hass: HomeAssistant) -> vol.Schema:
    phones = _phones(hass)
    return vol.Schema(
        {
            vol.Required(CONF_NAME): TextSelector(),
            vol.Required(CONF_SOURCES, default=list(SOURCES)): _select(list(SOURCES), CONF_SOURCES, True),
            **({vol.Optional(CONF_NOTIFY): SelectSelector({"options": phones, "mode": "dropdown"}), vol.Optional(CONF_WATCH): BooleanSelector()} if phones else {}),  # type: ignore[typeddict-item]
        }
    )


RULE_FORM = vol.Schema(
    {
        vol.Required(CONF_NAME): TextSelector(),
        vol.Required(CONF_ENTITY): EntitySelector(),
        vol.Required(CONF_TEST, default=BELOW): _select(list(TESTS), CONF_TEST),
        vol.Optional(CONF_VALUE): TextSelector(),
        vol.Required(CONF_FOR, default=0): _number("min", 0, 10080),
        vol.Required(CONF_LEVEL, default="warning"): _select(list(LEVELS[:4]), CONF_LEVEL),
    }
)


def suggest(hass: HomeAssistant) -> dict[str, Any]:
    """What probably fits, so that most people only have to confirm."""
    def pick(domain: str, *classes: str) -> list[str]:
        return [
            s.entity_id for s in hass.states.async_all(domain)
            # Groups would tell everything twice.
            if "entity_id" not in s.attributes and (not classes or s.attributes.get("device_class") in classes)
        ]

    ours = own_lists(hass)
    outside = [s for s in pick("sensor", "temperature") if any(x in s for x in ("aussen", "outdoor", "outside", "balkon", "garten"))]
    found = {
        CONF_TASKS: [x for x in pick("todo") if x not in ours],
        CONF_SYSTEM: SYSTEM,
        CONF_OPENINGS: [*pick("binary_sensor", "window", "garage_door"), *pick("cover", "garage", "gate")],
        CONF_LIGHTS: pick("light"),
        CONF_WEATHER: next(iter(pick("weather")), None),
        CONF_TEMP: next(iter(outside), None),
    }
    return {k: v for k, v in found.items() if v}


def _clean(answer: Mapping[str, Any]) -> dict[str, Any]:
    """Drop everything left empty."""
    return {k: v for k, v in answer.items() if v not in (None, "", [])}


class PrioSpotterConfigFlow(ConfigFlow, domain=DOMAIN):
    """Three short steps."""

    VERSION = 1

    def __init__(self) -> None:
        self._answers: dict[str, Any] = {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Lists, calendars and Home Assistant itself."""
        if user_input is not None:
            self._answers |= _clean(user_input)
            return await self.async_step_house()
        return self.async_show_form(step_id="user", data_schema=self.add_suggested_values_to_schema(_watch(self.hass), suggest(self.hass)), last_step=False)

    async def async_step_house(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Windows, doors, lights and the weather."""
        if user_input is not None:
            self._answers |= _clean(user_input)
            return await self.async_step_person()
        return self.async_show_form(step_id="house", data_schema=self.add_suggested_values_to_schema(HOUSE, suggest(self.hass)), last_step=False)

    async def async_step_person(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The first list."""
        if user_input is not None:
            data = _clean(user_input)
            first = {"title": data.pop(CONF_NAME), "data": data, "subentry_type": LIST, "unique_id": None}
            return self.async_create_entry(title="PrioSpotter", data=self._answers, subentries=[first])  # type: ignore[list-item]
        person = next(iter(self.hass.states.async_all("person")), None)
        name = {CONF_NAME: person.name} if person else {}
        return self.async_show_form(step_id="person", data_schema=self.add_suggested_values_to_schema(_list(self.hass), name), last_step=True)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """The cogwheel asks the same questions again."""
        return PrioSpotterOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(cls, config_entry: ConfigEntry) -> dict[str, type[ConfigSubentryFlow]]:
        """More lists and own rules."""
        return {LIST: ListFlow, RULE: RuleFlow}


class PrioSpotterOptionsFlow(OptionsFlow):
    """Change what is watched."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """What to change."""
        return self.async_show_menu(step_id="init", menu_options=["watch", "house"])

    async def async_step_watch(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Lists, calendars and Home Assistant itself."""
        return self._ask("watch", _watch(self.hass), user_input)

    async def async_step_house(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Windows, doors, lights and the weather."""
        return self._ask("house", HOUSE, user_input)

    def _ask(self, step: str, schema: vol.Schema, user_input: dict[str, Any] | None) -> ConfigFlowResult:
        data = self.config_entry.data
        if user_input is None:
            return self.async_show_form(step_id=step, data_schema=self.add_suggested_values_to_schema(schema, data))
        # A field left empty is meant to be empty.
        rest = {k: v for k, v in data.items() if k not in schema.schema}
        self.hass.config_entries.async_update_entry(self.config_entry, data=rest | _clean(user_input))
        return self.async_create_entry(data={})


class _SubFlow(ConfigSubentryFlow):
    """Add and change are the same form."""

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Add."""
        return self._ask("user", user_input, {})

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Change."""
        found = self._get_reconfigure_subentry()
        return self._ask("reconfigure", user_input, {CONF_NAME: found.title, **found.data})

    def _schema(self) -> vol.Schema:
        raise NotImplementedError

    def _errors(self, data: dict[str, Any]) -> dict[str, str]:
        return {}

    def _ask(self, step: str, user_input: dict[str, Any] | None, known: dict[str, Any]) -> SubentryFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            data = _clean(user_input)
            if not (errors := self._errors(data)):
                title = data.pop(CONF_NAME)
                if step == "user":
                    return self.async_create_entry(title=title, data=data)
                return self.async_update_and_abort(self._get_entry(), self._get_reconfigure_subentry(), title=title, data=data)
        return self.async_show_form(
            step_id=step, data_schema=self.add_suggested_values_to_schema(self._schema(), user_input or known), errors=errors
        )


class ListFlow(_SubFlow):
    """The list of one person."""

    def _schema(self) -> vol.Schema:
        return _list(self.hass)


class RuleFlow(_SubFlow):
    """Something else that belongs into the lists."""

    def _schema(self) -> vol.Schema:
        return RULE_FORM

    def _errors(self, data: dict[str, Any]) -> dict[str, str]:
        test, value = data[CONF_TEST], data.get(CONF_VALUE)
        if test != MISSING and value is None:
            return {CONF_VALUE: "value_needed"}
        if test in (ABOVE, BELOW):
            try:
                float(str(value).replace(",", "."))
            except ValueError:
                return {CONF_VALUE: "number_needed"}
        return {}
