import logging
from unittest.mock import patch

import pytest
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry, mock_component

from custom_components.priospotter.const import DOMAIN


class _Errors(logging.Handler):
    """Home Assistant swallows exceptions in listeners. Tests must not."""

    def __init__(self):
        super().__init__(logging.ERROR)
        self.found = []

    def emit(self, record):
        self.found.append(self.format(record))


@pytest.fixture(autouse=True)
def _no_hidden_errors():
    handler = _Errors(); logging.getLogger().addHandler(handler)
    yield
    logging.getLogger().removeHandler(handler)
    assert not handler.found, handler.found[0]


@pytest.fixture(autouse=True)
async def _custom(enable_custom_integrations, hass, freezer):
    mock_component(hass, "frontend")
    hass.config.language = "de"
    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to("2031-01-20 11:00:00+01:00")
    assert await async_setup_component(hass, "homeassistant", {})
    hass.states.async_set("person.anna", "home")
    with patch("custom_components.priospotter.add_extra_js_url"):
        yield


async def load(hass, data=None, lists=({},), rules=()):
    subs = [{"subentry_type": "list", "title": n, "unique_id": None, "data": d} for n, d in zip(("Anna", "Ben"), lists, strict=False)]
    subs += [{"subentry_type": "rule", "title": t, "unique_id": None, "data": {"test": "below", "for_minutes": 0, "level": "warning", **d}} for t, d in rules]
    entry = MockConfigEntry(domain=DOMAIN, title="PrioSpotter", data=data or {}, subentries_data=subs)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    return entry


def lines(entry, n=0):
    m = entry.runtime_data
    return [i.line for i in m.visible(list(m.lists)[n])]


def key(entry, n=0):
    return list(entry.runtime_data.lists)[n]
