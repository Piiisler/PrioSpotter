"""Three sensors per person for the lock screen, the watch and automations."""

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .engine import LEVELS, Item, cut
from .entity import PrioSpotterEntity
from .manager import PrioSpotterConfigEntry


async def async_setup_entry(
    hass: HomeAssistant, entry: PrioSpotterConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the sensors of everybody."""
    m = entry.runtime_data
    for key in m.lists:
        async_add_entities([Overview(m, key, "overview"), Top(m, key, "top"), Count(m, key, "count")], config_subentry_id=key)


def row(item: Item) -> dict[str, Any]:
    """What widgets and the card need of an entry."""
    return {"uid": item.uid, "level": LEVELS[item.level], "source": item.source, "title": item.title, "text": item.text, "since": item.since or None, "due": item.due, "entity": item.entity}


class Overview(PrioSpotterEntity, SensorEntity):
    """The whole situation in a few words."""

    _unrecorded_attributes = frozenset({"important", "info"})

    @property
    def native_value(self) -> str:
        """Like "2 important, 3 infos"."""
        m = self.manager
        some, rest = len(m.important(self.list_id)), len(m.infos(self.list_id))
        if not some and not rest:
            return m.text("calm")
        info = m.text("info" if rest == 1 else "infos", n=rest)
        return ", ".join([*([m.text("important", n=some)] if some else []), *([info] if rest else [])])

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """The first lines, for widgets that draw themselves."""
        m = self.manager
        return {
            half: [{k: v for k, v in row(i).items() if k in ("level", "title", "text")} | {"text": cut(i.text, 120)} for i in read(self.list_id)[:12]]
            for half, read in (("important", m.important), ("info", m.infos))
        }


class Top(PrioSpotterEntity, SensorEntity):
    """The most important entry."""

    @property
    def native_value(self) -> str:
        """Its title."""
        found = self.manager.important(self.list_id)
        return found[0].title[:255] if found else self.manager.text("calm")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Its details."""
        found = self.manager.important(self.list_id)
        return {"level": LEVELS[found[0].level], "text": found[0].text} if found else {"level": None, "text": ""}


class Count(PrioSpotterEntity, SensorEntity):
    """How many important entries there are."""

    _attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self) -> int:
        """Just the number."""
        return len(self.manager.important(self.list_id))
