import pytest

from custom_components.priospotter.engine import Hidden, Item, compare, cut, order, plain, read_level, readable, shorten


def item(uid="a", level=3, **k):
    return Item(uid, "tasks", level, k.pop("title", uid), **k)


def test_order():
    rows = [item("i", 3, since=5), item("later", 2, due=20), item("a", 0), item("soon", 2, due=10), item("new", 3, since=9), item("u", 4)]
    assert [x.uid for x in order(rows)] == ["a", "soon", "later", "new", "i", "u"]


@pytest.mark.parametrize(("title", "text", "level"), [
    ("🔴 Wasser", "", 0), ("⚠️ Akku", "", 1), ("Milch", "", None), ("X", "Text\n⚙ id=a;s=alarm;k=b", 0), ("X", "prio=warnung", 1),
    ("X", "⚙ id=laden;s=info;k=energie", 3), ("X", "Preis=alarm im Haus", None), ("X", "s=unsinn", None),
])
def test_level(title, text, level):
    assert read_level(title, text) == level


def test_words():
    assert plain("⚡ Laden gestartet") == "Laden gestartet" and plain("„Zitat“") == "„Zitat“" and plain("🎉") == "🎉" and plain("3 Eier") == "3 Eier"
    assert readable("**Tür** offen\nseit 5 Uhr\n⚙ id=x;s=info") == "Tür offen seit 5 Uhr" and readable("prio=alarm\nHallo") == "Hallo"


def test_short():
    assert shorten("Sensor") == "Sensor" and shorten("Bad | Öffnungssensor | Fenster") == "Bad Fenster"
    assert cut("kurz", 10) == "kurz" and cut("ein langer Satz", 10) == "ein …" and readable("Offen\n\n— 31.12. · Warnung") == "Offen"


def test_hidden_until_something_new():
    h = Hidden(); dry = item(marks=frozenset({"open:1"}))
    h.hide(dry, 0)
    assert h.hides(dry, 10**6)
    assert not h.hides(item(marks=frozenset({"open:1", "rain"})), 10**6)
    assert not h.hides(dry, 10**6), "once it is back it stays"


def test_less_is_nothing_new():
    h = Hidden(); h.hide(item(marks=frozenset({"1", "2"})), 0)
    assert h.hides(item(marks=frozenset({"1"})), 1)


def test_snooze_ends():
    h = Hidden(); h.hide(item(), 0, 100)
    assert h.hides(item(), 99) and not h.hides(item(), 100)


def test_forgets():
    h = Hidden(); h.hide(item(), 0); h.hides(item(), 86400); h.prune(7 * 86400)
    assert h.book
    h.prune(8 * 86400)
    assert not h.book


@pytest.mark.parametrize(("state", "test", "value", "met"), [
    ("19.5", "below", "20", True), ("19.5", "below", "19,5", False), ("21", "above", "20", True), ("abc", "above", "20", False),
    ("On", "is", "on, open", True), ("off", "is_not", "on", True), ("unavailable", "is_not", "on", False), ("unavailable", "missing", "", True),
    ("unknown", "missing", "", True), ("5", "missing", "", False), ("unknown", "below", "5", False), ("nan", "above", "1", False),
])
def test_compare(state, test, value, met):
    assert compare(state, test, value) is met
