"""PrioSpotter shows what matters right now, in one list."""

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from . import api, services
from .const import CARD_URL, DOMAIN, SIGNAL
from .manager import Manager, PrioSpotterConfigEntry

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [Platform.SENSOR, Platform.TODO]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Offer the dashboard card, its interface and the actions."""
    api.async_setup(hass)
    services.async_setup(hass)
    card = Path(__file__).parent / "www" / "priospotter-card.js"
    await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, str(card), False)])
    version = (await async_get_integration(hass, DOMAIN)).version
    add_extra_js_url(hass, f"{CARD_URL}?v={version}")
    return True


async def async_setup_entry(hass: HomeAssistant, entry: PrioSpotterConfigEntry) -> bool:
    """Start to watch."""
    manager = entry.runtime_data = hass.data[DOMAIN] = Manager(hass, entry)
    await manager.async_start()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    async_dispatcher_send(hass, SIGNAL)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: PrioSpotterConfigEntry) -> bool:
    """Stop to watch."""
    if unloaded := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        hass.data.pop(DOMAIN, None)
        await entry.runtime_data.async_stop()
        async_dispatcher_send(hass, SIGNAL)
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: PrioSpotterConfigEntry) -> None:
    """Delete the memory, too."""
    await Manager(hass, entry).async_remove()


async def _async_reload(hass: HomeAssistant, entry: PrioSpotterConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
