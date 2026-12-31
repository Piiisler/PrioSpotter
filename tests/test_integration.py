from datetime import timedelta

import pytest
from homeassistant.components import persistent_notification
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service

from .conftest import key, lines, load

W, SKY = "binary_sensor.fenster", "weather.haus"
HOUSE = {"opening_entities": [W, "lock.tuer", "cover.tor"], "light_entities": ["light.a", "light.b"], "weather_entity": SKY, "cold_below": 12, "open_minutes": 30}


async def later(hass, freezer, **delta):
    freezer.tick(timedelta(**delta))
    async_fire_time_changed(hass, dt_util.utcnow())
    await hass.async_block_till_done(wait_background_tasks=True)


async def answers(hass, domain, action, box):
    """A source that answers from the box and remembers changes."""
    assert await async_setup_component(hass, domain, {})

    async def reply(call):
        return {x: box.get(x, {}) for x in call.data["entity_id"]}
    hass.services.async_register(domain, action, reply, supports_response=SupportsResponse.ONLY)


@pytest.fixture
def house(hass):
    hass.states.async_set(W, "off", {"device_class": "window", "friendly_name": "Bad | Fenster"})
    hass.states.async_set("lock.tuer", "locked", {"friendly_name": "Haustür"})
    hass.states.async_set("cover.tor", "closed", {"device_class": "garage", "friendly_name": "Garagentor"})
    hass.states.async_set("light.a", "off", {"friendly_name": "Decke"}); hass.states.async_set("light.b", "off", {"friendly_name": "Couch"})
    hass.states.async_set(SKY, "sunny", {"temperature": 20})


async def test_window_only_when_it_matters(hass, freezer, house):
    entry = await load(hass, HOUSE)
    hass.states.async_set(W, "on", {"device_class": "window", "friendly_name": "Bad | Fenster"})
    await later(hass, freezer, hours=3)
    assert lines(entry) == []
    hass.states.async_set("person.anna", "not_home"); await later(hass, freezer, seconds=5)
    assert lines(entry) == ["🟠 Bad Fenster offen · niemand da"]
    hass.states.async_set("person.anna", "home"); hass.states.async_set(SKY, "pouring", {"temperature": 20}); await later(hass, freezer, seconds=5)
    assert lines(entry) == ["🟠 Bad Fenster offen · Es regnet"]
    hass.states.async_set(SKY, "sunny", {"temperature": 4}); await later(hass, freezer, seconds=5)
    assert lines(entry) == ["🟡 Bad Fenster offen · 4 °C"] and entry.runtime_data.items[0].text == "Seit 11:00 offen, draußen 4 °C"
    hass.states.async_set(W, "off", {"device_class": "window"}); await later(hass, freezer, seconds=5)
    assert lines(entry) == []


async def test_cold_needs_time(hass, freezer, house):
    entry = await load(hass, HOUSE)
    hass.states.async_set(SKY, "sunny", {"temperature": 4}); hass.states.async_set(W, "on", {"device_class": "window"})
    await later(hass, freezer, minutes=29)
    assert lines(entry) == []
    await later(hass, freezer, minutes=2)
    assert len(lines(entry)) == 1


async def test_rain_and_storm_ahead(hass, freezer, house):
    hour = lambda h, **k: {"datetime": (dt_util.now() + timedelta(hours=h)).isoformat(), "condition": "cloudy", **k}  # noqa: E731
    box = {SKY: {"forecast": [hour(-2, condition="pouring"), hour(1), hour(2, precipitation=0.5), hour(5, wind_gust_speed=90)]}}
    await answers(hass, "weather", "get_forecasts", box)
    entry = await load(hass, HOUSE)
    hass.states.async_set(W, "on", {"device_class": "window", "friendly_name": "F"}); await later(hass, freezer, seconds=5)
    assert lines(entry) == ["🟠 F offen · Regen ab 13:00"]
    box[SKY] = {"forecast": [hour(1, wind_gust_speed=90)]}; await later(hass, freezer, minutes=6)
    assert lines(entry) == ["🟠 F offen · Sturm"]


async def test_ticked_window_comes_back_with_rain_or_when_reopened(hass, freezer, house):
    entry = await load(hass, HOUSE); m = entry.runtime_data; attrs = {"device_class": "window", "friendly_name": "F"}
    hass.states.async_set("person.anna", "not_home"); hass.states.async_set(W, "on", attrs); await later(hass, freezer, seconds=5)
    await m.async_done(key(entry), f"openings:{W}")
    assert lines(entry) == []
    # A sensor that falls silent or a restart is no news.
    hass.states.async_set(W, "unavailable", attrs); await later(hass, freezer, seconds=5)
    hass.states.async_set(W, "on", attrs); await later(hass, freezer, seconds=5)
    assert await hass.config_entries.async_reload(entry.entry_id); await hass.async_block_till_done(wait_background_tasks=True)
    assert lines(entry) == []
    hass.states.async_set(SKY, "rainy", {"temperature": 20}); await later(hass, freezer, seconds=5)
    assert lines(entry) == ["🟠 F offen · Es regnet"] and entry.runtime_data.items[0].text == "Niemand zu Hause · Es regnet"
    await entry.runtime_data.async_done(key(entry), f"openings:{W}")
    assert lines(entry) == []
    hass.states.async_set(W, "off", attrs); await later(hass, freezer, seconds=5); hass.states.async_set(W, "on", attrs); await later(hass, freezer, seconds=5)
    assert len(lines(entry)) == 1


async def test_gate_lock_and_lights_when_away(hass, freezer, house):
    entry = await load(hass, HOUSE)
    hass.states.async_set("lock.tuer", "unlocked", {"friendly_name": "Haustür"}); hass.states.async_set("cover.tor", "open", {"device_class": "garage", "friendly_name": "Garagentor"})
    hass.states.async_set("light.a", "on", {"friendly_name": "Decke"}); hass.states.async_set(SKY, "pouring", {"temperature": 1}); await later(hass, freezer, hours=1)
    assert lines(entry) == []
    hass.states.async_set("person.anna", "not_home"); await later(hass, freezer, seconds=5)
    assert lines(entry) == ["🟠 Garagentor offen · niemand da", "🟠 Haustür nicht abgeschlossen · niemand da", "🟡 Licht an: Decke"]
    hass.states.async_set("light.b", "on", {"friendly_name": "Couch"}); await later(hass, freezer, seconds=5)
    assert lines(entry)[2] == "🟡 2 Lichter an" and entry.runtime_data.items[2].text == "Couch, Decke"


async def test_nobody_home_must_be_certain(hass, freezer, house):
    entry = await load(hass, HOUSE); m = entry.runtime_data
    hass.states.async_set("person.anna", "not_home"); assert m.away
    hass.states.async_set("person.kind", "unknown", {"device_trackers": []}); assert m.away
    hass.states.async_set("person.ben", "unknown", {"device_trackers": ["device_tracker.ben"]}); assert not m.away
    hass.states.async_set("person.ben", "Büro", {"device_trackers": ["device_tracker.ben"]}); assert m.away
    for x in ("anna", "ben", "kind"):
        hass.states.async_remove(f"person.{x}")
    assert not m.away


async def test_tasks(hass, freezer):
    hass.states.async_set("todo.haus", "4", {"supported_features": 4})
    box = {"todo.haus": {"items": [
        {"uid": "1", "summary": "Milch kaufen"}, {"uid": "2", "summary": "Steuer", "due": "2031-01-20"}, {"uid": "3", "summary": "Alt", "due": "2031-01-18"},
        {"uid": "4", "summary": "🚨 Wasser im Keller", "description": "Sofort schauen\n⚙ id=x;s=alarm"}, {"uid": "5", "summary": "Anruf", "due": "2031-01-20T15:30:00+01:00"},
    ]}}
    await answers(hass, "todo", "get_items", box); calls = async_mock_service(hass, "todo", "update_item")
    entry = await load(hass, {"task_lists": ["todo.haus"]})
    assert lines(entry) == ["🔴 Wasser im Keller", "🟡 Alt", "🟡 Steuer", "🟡 Anruf", "🔵 Milch kaufen"]
    m = entry.runtime_data
    assert [i.text for i in m.items] == ["Sofort schauen", "Überfällig seit 18.01.", "Heute fällig", "Heute fällig bis 15:30", ""]
    await m.async_done(key(entry), "tasks:todo.haus:1")
    assert calls[0].data == {"item": "1", "status": "completed", "entity_id": ["todo.haus"]} and len(lines(entry)) == 4
    # A list that is gone for a moment does not empty ours.
    hass.states.async_set("todo.haus", "unavailable"); await later(hass, freezer, minutes=6)
    assert len(lines(entry)) == 4


async def test_tasks_ahead_and_left_out(hass):
    hass.states.async_set("todo.haus", "5", {"supported_features": 4})
    rows = [("1", "In einer Woche", "2031-01-27"), ("2", "In acht Tagen", "2031-01-28"), ("3", "🔴 Wichtig genug", "2031-05-01"), ("4", "⚠️ 🪟 Fenster offen", None), ("5", "Dachfenster offen", None), ("6", "Backup fertig", None)]
    await answers(hass, "todo", "get_items", {"todo.haus": {"items": [{"uid": u, "summary": t, **({"due": d} if d else {})} for u, t, d in rows]}})
    entry = await load(hass, {"task_lists": ["todo.haus"], "skip": ["fenster offen", "Backup*"]})
    assert lines(entry) == ["🔴 Wichtig genug", "🔵 In einer Woche", "🔵 Dachfenster offen"]
    assert entry.runtime_data.items[1].text == "Fällig am 27.01."


async def test_names_are_short(hass, freezer):
    names = {"binary_sensor.k": "Wohnbereich | Küche | Öffnungssensor | Fenster", "lock.t": "Eingang | Schloss | Wohnungstür"}
    for x, n in names.items():
        hass.states.async_set(x, "on" if x[0] == "b" else "unlocked", {"device_class": "window", "friendly_name": n})
    hass.states.async_set("sensor.p", "2", {"friendly_name": "Haus | Pakete | Amazon Eingehende Pakete"}); hass.states.async_set("person.anna", "not_home")
    entry = await load(hass, {"opening_entities": list(names), "parcel_sensors": ["sensor.p"]})
    assert [i.title for i in entry.runtime_data.items] == ["Eingang Wohnungstür nicht abgeschlossen", "Wohnbereich Küche Fenster offen", "Amazon Eingehende Pakete: 2"]


async def test_read_only_list_is_hidden_instead(hass):
    hass.states.async_set("todo.haus", "1", {"supported_features": 0}); calls = async_mock_service(hass, "todo", "update_item")
    await answers(hass, "todo", "get_items", {"todo.haus": {"items": [{"uid": "1", "summary": "Milch"}]}})
    entry = await load(hass, {"task_lists": ["todo.haus"]})
    await entry.runtime_data.async_done(key(entry), "tasks:todo.haus:1")
    assert not calls and lines(entry) == []


async def test_home_assistant_itself(hass, freezer):
    persistent_notification.async_create(hass, "Text **hier**", "Titel", "n1"); persistent_notification.async_create(hass, "Falsch", "Konfiguration", "invalid_config")
    ir.async_create_issue(hass, "demo", "kaputt", is_fixable=False, severity=ir.IssueSeverity.ERROR, translation_key="kaputt")
    ir.async_create_issue(hass, "demo", "egal", is_fixable=False, severity=ir.IssueSeverity.WARNING, translation_key="egal")
    for n in "ab":
        hass.states.async_set(f"update.{n}", "on", {"title": n.upper(), "latest_version": "2"})
    entry = await load(hass, {"system": ["notices", "repairs", "updates"]}); m = entry.runtime_data
    assert sorted(lines(entry)[:2]) == ["🟠 Konfiguration", "🟠 Reparatur: demo"] and sorted(lines(entry)[2:4]) == ["🔵 Reparatur: demo", "🔵 Titel"]
    assert lines(entry)[4:] == ["⚪ 2 Updates offen"] and m.items[-1].text == "A, B"
    await m.async_done(key(entry), "notices:n1"); await later(hass, freezer, seconds=5)
    assert "n1" not in m.notices and len(lines(entry)) == 4
    await m.async_done(key(entry), "updates")
    assert len(lines(entry)) == 3
    hass.states.async_set("update.a", "off"); await later(hass, freezer, seconds=5)
    assert len(lines(entry)) == 3, "one less is no news"
    hass.states.async_set("update.b", "on", {"title": "B", "latest_version": "3"}); await later(hass, freezer, seconds=5)
    assert lines(entry)[-1] == "⚪ 1 Update offen"
    # Ticking off a repair never ignores it in Home Assistant.
    await m.async_done(key(entry), "repairs:demo:kaputt")
    assert ir.async_get(hass).async_get_issue("demo", "kaputt").dismissed_version is None and "🟠 Reparatur: demo" not in lines(entry)
    ir.async_ignore_issue(hass, "demo", "egal", True); await later(hass, freezer, seconds=5)
    assert "🔵 Reparatur: demo" not in lines(entry)


async def test_calendars(hass, freezer):
    for x in ("calendar.a", "calendar.muell"):
        hass.states.async_set(x, "off")
    d = "2031-01-"
    box = {
        "calendar.a": {"events": [
            {"start": d + "20T12:00:00+01:00", "end": d + "20T13:00:00+01:00", "summary": "Zahnarzt", "location": "Musterweg"},
            {"start": d + "20T18:00:00+01:00", "end": d + "20T19:00:00+01:00", "summary": "Sport"}, {"start": d + "20T08:00:00+01:00", "end": d + "20T09:00:00+01:00", "summary": "Vorbei"},
            {"start": d + "20", "end": d + "21", "summary": "Geburtstag"}, {"start": d + "21T09:00:00+01:00", "end": d + "21T10:00:00+01:00", "summary": "Büro"},
        ]},
        "calendar.muell": {"events": [{"start": d + "21", "end": d + "22", "summary": "Biomüll"}]},
    }
    await answers(hass, "calendar", "get_events", box)
    entry = await load(hass, {"calendars": ["calendar.a"], "calendars_eve": ["calendar.muell"]})
    assert lines(entry) == ["🟡 12:00 Zahnarzt", "🔵 Geburtstag", "🔵 18:00 Sport", "🔵 Biomüll", "🔵 09:00 Büro"]
    assert [i.title for i in entry.runtime_data.items] == ["12:00 Zahnarzt", "Heute: Geburtstag", "18:00 Sport", "Morgen: Biomüll", "Morgen 09:00 Büro"]
    box2 = await hass.services.async_call("todo", "get_items", {"entity_id": "todo.anna_info"}, blocking=True, return_response=True) if hass.services.has_service("todo", "get_items") else None
    assert [x["due"] for x in box2["todo.anna_info"]["items"]] == ["2031-01-20", "2031-01-20", "2031-01-21", "2031-01-21"], "the widget turns a date into today and tomorrow"
    await later(hass, freezer, hours=7)
    assert lines(entry) == ["🟡 18:00 Sport", "🟡 Biomüll", "🔵 Geburtstag", "🔵 09:00 Büro"]


async def test_parcels_and_rules(hass, freezer):
    hass.states.async_set("sensor.pakete", "2", {"friendly_name": "Pakete"}); hass.states.async_set("sensor.tank", "25", {"friendly_name": "Tank", "unit_of_measurement": "%"})
    entry = await load(hass, {"parcel_sensors": ["sensor.pakete", "sensor.gibtsnicht"]}, rules=[("Gas bestellen", {"entity_id": "sensor.tank", "value": "20"}), ("Tank bei {state}", {"entity_id": "sensor.tank", "value": "10", "for_minutes": 60, "level": "alarm"})])
    assert lines(entry) == ["🔵 Pakete: 2"]
    hass.states.async_set("sensor.tank", "9", {"friendly_name": "Tank", "unit_of_measurement": "%"}); await later(hass, freezer, seconds=5)
    assert lines(entry) == ["🟠 Gas bestellen", "🔵 Pakete: 2"] and entry.runtime_data.items[0].text == "Tank: 9 %"
    hass.states.async_set("sensor.tank", "unavailable"); await later(hass, freezer, minutes=30)
    assert lines(entry) == ["🔵 Pakete: 2"]
    hass.states.async_set("sensor.tank", "9", {"unit_of_measurement": "%"}); await later(hass, freezer, minutes=31)
    assert lines(entry)[0] == "🔴 Tank bei 9 %"
    await entry.runtime_data.async_done(key(entry), "parcels:sensor.pakete")
    hass.states.async_set("sensor.pakete", "1"); await later(hass, freezer, seconds=5)
    assert len(lines(entry)) == 2
    hass.states.async_set("sensor.pakete", "3"); await later(hass, freezer, seconds=5)
    assert len(lines(entry)) == 3


async def test_two_people(hass, freezer, house):
    entry = await load(hass, HOUSE, lists=({}, {"sources": ["parcels"]}))
    hass.states.async_set("person.anna", "not_home"); hass.states.async_set(W, "on", {"device_class": "window"}); await later(hass, freezer, seconds=5)
    assert len(lines(entry, 0)) == 1 and lines(entry, 1) == []
    with pytest.raises(ServiceValidationError):
        await entry.runtime_data.async_done(key(entry, 1), f"openings:{W}")


async def test_entities_and_actions(hass, freezer, house):
    entry = await load(hass, HOUSE); reg = er.async_get(hass)
    ids = {x.translation_key: x.entity_id for x in er.async_entries_for_config_entry(reg, entry.entry_id)}
    assert ids == {"important": "todo.anna_wichtig", "info": "todo.anna_info", "overview": "sensor.anna_uberblick", "top": "sensor.anna_wichtigster_eintrag", "count": "sensor.anna_anzahl_wichtig"}
    assert hass.states.get(ids["overview"]).state == "Alles ruhig" and hass.states.get(ids["top"]).state == "Alles ruhig"
    hass.states.async_set("person.anna", "not_home"); hass.states.async_set(W, "on", {"device_class": "window", "friendly_name": "F"}); hass.states.async_set("light.a", "on"); await later(hass, freezer, seconds=5)
    assert hass.states.get(ids["important"]).state == "2" and hass.states.get(ids["count"]).state == "2" and hass.states.get(ids["overview"]).state == "2 wichtig"
    assert hass.states.get(ids["overview"]).attributes["important"][0] == {"level": "warning", "title": "F offen", "text": "Niemand zu Hause"}
    call = lambda d, s, **x: hass.services.async_call(d, s, x, blocking=True)  # noqa: E731
    await call("priospotter", "snooze", list=ids["important"], uid=f"openings:{W}", hours=2)
    assert hass.states.get(ids["count"]).state == "1"
    await later(hass, freezer, hours=2, minutes=1)
    assert hass.states.get(ids["count"]).state == "2"
    # This is what the widget of the app does.
    await call("todo", "update_item", entity_id=ids["important"], item=f"openings:{W}", status="completed")
    assert hass.states.get(ids["important"]).state == "1"
    await call("priospotter", "done", list=ids["info"], uid="lights")
    assert hass.states.get(ids["overview"]).state == "Alles ruhig"
    for bad in ({"list": "todo.fremd", "uid": "x"}, {"list": ids["info"], "uid": "x"}):
        with pytest.raises(ServiceValidationError):
            await call("priospotter", "done", **bad)
    with pytest.raises(ServiceValidationError):
        await call("priospotter", "snooze", list=ids["info"], uid="lights", until="2031-01-01 00:00:00")


async def test_phone_is_asked_rarely(hass, freezer, house):
    calls = async_mock_service(hass, "notify", "mobile_app_x"); hass.states.async_set("sensor.pakete", "0")
    entry = await load(hass, {**HOUSE, "parcel_sensors": ["sensor.pakete"]}, lists=({"notify": "mobile_app_x", "watch": True},))
    await later(hass, freezer, seconds=1)
    assert [c.data["message"] for c in calls] == ["update_widgets", "update_complications"]
    hass.states.async_set("sensor.pakete", "1"); await later(hass, freezer, seconds=5); await later(hass, freezer, minutes=30)
    assert len(calls) == 2, "infos wait for an hour"
    hass.states.async_set("person.anna", "not_home"); hass.states.async_set("light.a", "on"); await later(hass, freezer, seconds=5); await later(hass, freezer, seconds=1)
    assert len(calls) == 4, "important things do not"
    for n in range(300):
        hass.states.async_set("light.a", "off" if n % 2 else "on"); await later(hass, freezer, minutes=3)
    assert len(calls) <= 80
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_diagnostics_tell_no_names(hass, freezer, house):
    from custom_components.priospotter.diagnostics import async_get_config_entry_diagnostics
    entry = await load(hass, HOUSE, rules=[("Geheim", {"entity_id": "sensor.geheim", "value": "1"})])
    hass.states.async_set("person.anna", "not_home"); hass.states.async_set("light.a", "on"); await later(hass, freezer, seconds=5)
    data = await async_get_config_entry_diagnostics(hass, entry)
    assert data["entries"] == {"lights/today": 1} and not [x for x in ("fenster", "eheim", "Anna", "light.", "weather.") if x in str(data)]


async def test_remove(hass, hass_storage):
    entry = await load(hass)
    assert await hass.config_entries.async_remove(entry.entry_id)
    assert not [k for k in hass_storage if k.startswith("priospotter")]
