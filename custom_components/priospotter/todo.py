"""Two to-do lists per person, because the widget of the app shows exactly one list."""

from datetime import date, datetime

from homeassistant.components.todo import TodoItem, TodoItemStatus, TodoListEntity, TodoListEntityFeature
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .engine import Item
from .entity import PrioSpotterEntity
from .manager import Manager, PrioSpotterConfigEntry, refuse


async def async_setup_entry(
    hass: HomeAssistant, entry: PrioSpotterConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add both lists of everybody."""
    for key in entry.runtime_data.lists:
        async_add_entities([Lines(entry.runtime_data, key, True), Lines(entry.runtime_data, key, False)], config_subentry_id=key)


def when(item: Item) -> date | datetime | None:
    """A date without a time of day stays one."""
    if not item.due:
        return None
    moment = dt_util.utc_from_timestamp(item.due)
    return dt_util.as_local(moment).date() if item.whole else moment


class Lines(PrioSpotterEntity, TodoListEntity):
    """Important things, or everything else."""

    _attr_supported_features = TodoListEntityFeature.UPDATE_TODO_ITEM

    def __init__(self, manager: Manager, list_id: str, important: bool) -> None:
        super().__init__(manager, list_id, "important" if important else "info")
        self._read = manager.important if important else manager.infos
        self._attr_todo_items = self._items()

    def _items(self) -> list[TodoItem]:
        return [
            TodoItem(i.line, i.uid, TodoItemStatus.NEEDS_ACTION, when(i), i.text or None)
            for i in self._read(self.list_id)
        ]

    @callback
    def async_write_ha_state(self) -> None:
        """Every open list in a browser gets the new lines, too."""
        self._attr_todo_items = self._items()
        super().async_write_ha_state()

    async def async_update_todo_item(self, item: TodoItem) -> None:
        """Ticking off is all there is to change."""
        if item.status != TodoItemStatus.COMPLETED:
            raise refuse("only_done")
        await self.manager.async_done(self.list_id, str(item.uid))
