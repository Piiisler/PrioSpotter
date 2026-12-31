"""Shared base of all entities: one device per person."""

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity

from .const import DOMAIN, SIGNAL
from .manager import Manager


class PrioSpotterEntity(Entity):
    """Entity that refreshes whenever the manager has news."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, manager: Manager, list_id: str, key: str) -> None:
        self.manager, self.list_id = manager, list_id
        self._attr_translation_key = key
        self._attr_unique_id = f"{list_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, list_id)}, name=manager.lists[list_id].title, entry_type=DeviceEntryType.SERVICE
        )

    async def async_added_to_hass(self) -> None:
        """Subscribe to news."""
        await super().async_added_to_hass()
        self.async_on_remove(async_dispatcher_connect(self.hass, SIGNAL, self.async_write_ha_state))
