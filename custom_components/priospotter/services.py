"""Actions for automations and own buttons."""

from datetime import datetime, timedelta

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .manager import Manager, refuse

LINE = {vol.Required("list"): cv.entity_id, vol.Required("uid"): cv.string}


def running(hass: HomeAssistant) -> Manager:
    """The manager, as long as it runs."""
    if (manager := hass.data.get(DOMAIN)) is None:
        raise refuse("not_loaded")
    return manager


@callback
def async_setup(hass: HomeAssistant) -> None:
    """Register all actions."""

    def target(call: ServiceCall) -> tuple[Manager, str]:
        found = er.async_get(hass).async_get(call.data["list"])
        if found is None or found.platform != DOMAIN or not found.config_subentry_id:
            raise refuse("no_list")
        return running(hass), found.config_subentry_id

    async def done(call: ServiceCall) -> None:
        manager, key = target(call)
        await manager.async_done(key, call.data["uid"])

    async def snooze(call: ServiceCall) -> None:
        manager, key = target(call)
        manager.snooze(key, call.data["uid"], later(call.data.get("until"), call.data.get("hours")))

    hass.services.async_register(DOMAIN, "done", done, vol.Schema(LINE))
    hass.services.async_register(
        DOMAIN, "snooze", snooze,
        vol.Schema({**LINE, vol.Exclusive("until", "end"): cv.datetime, vol.Exclusive("hours", "end"): vol.All(vol.Coerce(float), vol.Range(0.1, 8760))}),
    )


def later(until: datetime | None, hours: float | None) -> datetime:
    """The end of the pause, an hour if nothing is said."""
    if until is None:
        return dt_util.utcnow() + timedelta(hours=hours or 1)
    return until if until.tzinfo else until.replace(tzinfo=dt_util.get_default_time_zone())
