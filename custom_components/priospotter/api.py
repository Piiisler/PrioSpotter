"""What the dashboard card needs: read, tick off and put off."""

from collections.abc import Awaitable, Callable
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.components.websocket_api import ActiveConnection
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import DOMAIN, SIGNAL
from .manager import Manager
from .sensor import row
from .services import later, running

type Message = dict[str, Any]
LIST = {vol.Optional("list"): str}


@callback
def async_setup(hass: HomeAssistant) -> None:
    """Register all commands."""
    for command in (ws_subscribe, ws_done, ws_snooze, ws_restore):
        websocket_api.async_register_command(hass, command)


def pick(manager: Manager, wanted: str | None) -> str:
    """A list by its id or name, or simply the first one."""
    for key, sub in manager.lists.items():
        if wanted in (None, key) or sub.title.casefold() == (wanted or "").casefold():
            return key
    return next(iter(manager.lists), "")


@websocket_api.websocket_command({vol.Required("type"): "priospotter/subscribe", **LIST})
@callback
def ws_subscribe(hass: HomeAssistant, connection: ActiveConnection, msg: Message) -> None:
    """Send everything, now and after each change. Survives a reload of PrioSpotter."""

    @callback
    def send() -> None:
        if (m := hass.data.get(DOMAIN)) is None or not (key := pick(m, msg.get("list"))):
            news: dict[str, Any] = {"list": None}
        else:
            news = {
                "list": key, "name": m.lists[key].title, "lists": [{"id": k, "name": s.title} for k, s in m.lists.items()],
                "important": [row(i) for i in m.important(key)], "info": [row(i) for i in m.infos(key)],
                "hidden": sum(1 for _ in m.wanted(key)) - len(m.visible(key)),
            }
        connection.send_message(websocket_api.event_message(msg["id"], news))

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(hass, SIGNAL, send)
    connection.send_result(msg["id"])
    send()


async def _answer(connection: ActiveConnection, msg: Message, action: Callable[[], Awaitable[None]]) -> None:
    """Run it and hand the reason of a refusal to the card."""
    try:
        await action()
    except HomeAssistantError as err:
        connection.send_error(msg["id"], err.translation_key or "failed", str(err))
    else:
        connection.send_result(msg["id"])


@websocket_api.websocket_command({vol.Required("type"): "priospotter/done", vol.Required("list"): str, vol.Required("uid"): str})
@websocket_api.async_response
async def ws_done(hass: HomeAssistant, connection: ActiveConnection, msg: Message) -> None:
    """Tick off."""

    async def action() -> None:
        await running(hass).async_done(msg["list"], msg["uid"])

    await _answer(connection, msg, action)


@websocket_api.websocket_command(
    {vol.Required("type"): "priospotter/snooze", vol.Required("list"): str, vol.Required("uid"): str, vol.Required("until"): cv.datetime}
)
@websocket_api.async_response
async def ws_snooze(hass: HomeAssistant, connection: ActiveConnection, msg: Message) -> None:
    """Put off."""

    async def action() -> None:
        running(hass).snooze(msg["list"], msg["uid"], later(msg["until"], None))

    await _answer(connection, msg, action)


@websocket_api.websocket_command({vol.Required("type"): "priospotter/restore", vol.Required("list"): str})
@websocket_api.async_response
async def ws_restore(hass: HomeAssistant, connection: ActiveConnection, msg: Message) -> None:
    """Show what was hidden."""

    async def action() -> None:
        running(hass).restore(msg["list"])

    await _answer(connection, msg, action)
