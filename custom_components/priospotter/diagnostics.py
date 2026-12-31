"""Data that helps to find a mistake, without names and without what the entries say."""

from collections import Counter
from typing import Any

from homeassistant.core import HomeAssistant

from .engine import LEVELS
from .manager import PrioSpotterConfigEntry


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: PrioSpotterConfigEntry) -> dict[str, Any]:
    """Only numbers: entries often tell where and with whom somebody lives."""
    m = entry.runtime_data
    count = {k: len(v) if isinstance(v, list) else bool(v) if k.endswith("_entity") else v for k, v in entry.data.items()}
    return {
        "settings": count,
        "lists": [
            {"sources": s.data.get("sources"), "phone": bool(s.data.get("notify")), "watch": s.data.get("watch"), "important": len(m.important(k)), "info": len(m.infos(k)), "hidden": len(m.hidden[k].book)}
            for k, s in m.lists.items()
        ],
        "rules": [{k: s.data.get(k) for k in ("test", "for_minutes", "level")} for s in entry.subentries.values() if s.subentry_type == "rule"],
        "entries": dict(Counter(f"{i.source}/{LEVELS[i.level]}" for i in m.items)),
        "away": m.away,
        "weather": sorted(m.weather),
        "outside": m.outside,
    }
