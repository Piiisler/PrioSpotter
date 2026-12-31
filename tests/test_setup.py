import json
from pathlib import Path

import pytest
from homeassistant import config_entries
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.priospotter.const import DOMAIN

from .conftest import key, load


async def test_wizard(hass):
    async_mock_service(hass, "notify", "mobile_app_x"); async_mock_service(hass, "notify", "other")
    hass.states.async_set("todo.haus", "0"); hass.states.async_set("binary_sensor.f", "off", {"device_class": "window"})
    hass.states.async_set("binary_sensor.alle", "off", {"device_class": "window", "entity_id": ["binary_sensor.f"]}); hass.states.async_set("light.a", "off"); hass.states.async_set("weather.haus", "sunny")
    flow = hass.config_entries.flow
    r = await flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    hint = lambda r: {str(k): k.description["suggested_value"] for k in r["data_schema"].schema if k.description and "suggested_value" in k.description}  # noqa: E731
    assert r["step_id"] == "user" and hint(r) == {"task_lists": ["todo.haus"], "system": ["notices", "repairs", "updates"]}
    r = await flow.async_configure(r["flow_id"], hint(r))
    assert r["step_id"] == "house" and hint(r) == {"opening_entities": ["binary_sensor.f"], "light_entities": ["light.a"], "weather_entity": "weather.haus"}
    r = await flow.async_configure(r["flow_id"], {**hint(r), "cold_below": 10, "open_minutes": 20})
    assert r["step_id"] == "person"
    r = await flow.async_configure(r["flow_id"], {"name": "Anna", "sources": ["tasks", "openings"], "notify": "mobile_app_x"})
    await hass.async_block_till_done(wait_background_tasks=True)
    entry = r["result"]
    assert r["type"] == "create_entry" and entry.data["open_minutes"] == 20 and "calendars" not in entry.data
    assert [(s.title, dict(s.data)) for s in entry.subentries.values()] == [("Anna", {"sources": ["tasks", "openings"], "notify": "mobile_app_x"})]
    r = await flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert r["type"] == "abort"


async def test_cogwheel_empties_fields(hass):
    entry = await load(hass, {"task_lists": ["todo.haus"], "calendars": ["calendar.a"], "cold_below": 8, "open_minutes": 30})
    options = hass.config_entries.options
    r = await options.async_init(entry.entry_id); r = await options.async_configure(r["flow_id"], {"next_step_id": "watch"})
    r = await options.async_configure(r["flow_id"], {"task_lists": ["todo.haus"]}); await hass.async_block_till_done(wait_background_tasks=True)
    assert r["type"] == "create_entry" and dict(entry.data) == {"task_lists": ["todo.haus"], "days_ahead": 7, "cold_below": 8, "open_minutes": 30}


async def test_more_lists_and_rules(hass):
    entry = await load(hass); subs = hass.config_entries.subentries
    r = await subs.async_init((entry.entry_id, "list"), context={"source": "user"})
    r = await subs.async_configure(r["flow_id"], {"name": "Ben", "sources": ["parcels"]}); await hass.async_block_till_done(wait_background_tasks=True)
    assert r["type"] == "create_entry" and hass.states.get("todo.ben_wichtig") and hass.states.get("todo.anna_wichtig")
    r = await subs.async_init((entry.entry_id, "rule"), context={"source": "user"}); rule = {"name": "Tank", "entity_id": "sensor.t", "test": "below", "for_minutes": 0, "level": "warning"}
    r = await subs.async_configure(r["flow_id"], rule); assert r["errors"] == {"value": "value_needed"}
    r = await subs.async_configure(r["flow_id"], {**rule, "value": "viel"}); assert r["errors"] == {"value": "number_needed"}
    r = await subs.async_configure(r["flow_id"], {**rule, "value": "20,5"}); assert r["type"] == "create_entry"
    await hass.async_block_till_done(wait_background_tasks=True)
    r = await subs.async_init((entry.entry_id, "list"), context={"source": "reconfigure", "subentry_id": key(entry)})
    r = await subs.async_configure(r["flow_id"], {"name": "Anna B", "sources": ["tasks"]}); await hass.async_block_till_done(wait_background_tasks=True)
    assert r["reason"] == "reconfigure_successful" and entry.subentries[key(entry)].title == "Anna B"


async def test_card_interface(hass, hass_ws_client):
    hass.states.async_set("light.a", "on", {"friendly_name": "Decke"}); hass.states.async_set("person.anna", "not_home")
    entry = await load(hass, {"light_entities": ["light.a"]}, lists=({}, {})); ws = await hass_ws_client(hass)

    async def ask(n, **msg):
        await ws.send_json({"id": n, **msg}); return await ws.receive_json()

    assert (await ask(1, type="priospotter/subscribe", list="ben"))["success"]
    news = (await ws.receive_json())["event"]
    assert news["name"] == "Ben" and news["important"][0]["title"] == "Licht an: Decke" and news["hidden"] == 0 and len(news["lists"]) == 2
    await ws.send_json({"id": 2, "type": "priospotter/snooze", "list": key(entry, 1), "uid": "lights", "until": "2031-01-20T18:00:00"})
    got = [await ws.receive_json(), await ws.receive_json()]
    assert next(x["event"] for x in got if x["type"] == "event")["hidden"] == 1
    await ws.send_json({"id": 3, "type": "priospotter/restore", "list": key(entry, 1)}); got = [await ws.receive_json(), await ws.receive_json()]
    assert next(x["event"] for x in got if x["type"] == "event")["hidden"] == 0
    assert (await ask(4, type="priospotter/done", list=key(entry, 1), uid="weg"))["error"]["code"] == "gone"
    # The card stays connected while the settings change.
    await hass.config_entries.async_unload(entry.entry_id)
    assert (await ws.receive_json())["event"] == {"list": None}


def _keys(x, path=""):
    return {p for k, v in x.items() for p in (_keys(v, f"{path}.{k}") if isinstance(v, dict) else {f"{path}.{k}"})}


def test_both_languages_are_complete():
    from custom_components.priospotter.texts import TEXTS
    folder = Path(__file__).parent.parent / "custom_components/priospotter/translations"
    de, en = (json.loads((folder / f"{x}.json").read_text()) for x in ("de", "en"))
    assert _keys(de) == _keys(en) and set(TEXTS["de"]) == set(TEXTS["en"])
    blank = lambda x: not [k for k, v in x.items() if (not blank(v) if isinstance(v, dict) else not v)]  # noqa: E731
    assert blank(de) and blank(en)


@pytest.mark.parametrize("lang", ["de", "en", "fr"])
def test_texts(lang):
    from custom_components.priospotter.texts import text
    assert text(lang, "updates", n=3).startswith("3 ")
