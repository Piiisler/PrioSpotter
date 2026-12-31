"""What is important, in which order, and what is hidden. Knows nothing of Home Assistant."""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from fnmatch import fnmatchcase
from typing import Any

LEVELS = ("alarm", "warning", "today", "info", "quiet")
ALARM, WARNING, TODAY, INFO, QUIET = range(5)
ICONS = ("🔴", "🟠", "🟡", "🔵", "⚪")
# Hidden entries are forgotten when nobody has seen them for this long.
FORGET = 7 * 86400

_META = re.compile(r"(?:^|[;\s#])(?:s|prio|level|stufe)=(\w+)", re.IGNORECASE)
_WORDS = {
    "alarm": ALARM, "critical": ALARM, "kritisch": ALARM,
    "warnung": WARNING, "warning": WARNING, "warn": WARNING,
    "heute": TODAY, "today": TODAY,
    "info": INFO, "bericht": INFO, "report": INFO,
}
_SIGNS = {"🔴": ALARM, "🚨": ALARM, "🆘": ALARM, "🟠": WARNING, "⚠": WARNING, "❗": WARNING, "🟡": TODAY}
_DEVICE = {"öffnungssensor", "kontaktsensor", "fenstersensor", "türsensor", "sensor", "kontakt", "contact", "schloss", "lock", "leuchte", "lichtquelle", "relais", "relay"}


@dataclass(frozen=True, slots=True)
class Item:
    """One line of the list."""

    uid: str
    source: str
    level: int
    title: str
    text: str = ""
    since: float = 0
    due: float | None = None
    # Without a time of day, the widget then says "tomorrow" and not "in 18 hours".
    whole: bool = False
    # Shorter than the title, for the widget of the app with its single line.
    brief: str = ""
    # What is known about it. Something new brings a hidden entry back.
    marks: frozenset[str] = frozenset()
    entity: str | None = None
    # How it is completed at its origin, if it can be.
    origin: tuple[str, ...] | None = None

    @property
    def important(self) -> bool:
        """Whether somebody should do something about it."""
        return self.level <= TODAY

    @property
    def line(self) -> str:
        """The widget of the app shows nothing but this and when it is due."""
        return f"{ICONS[self.level]} {self.brief or self.title}"


def order(items: Iterable[Item]) -> list[Item]:
    """The most important first, then what is due first, then the newest."""
    return sorted(items, key=lambda i: (i.level, i.due or float("inf"), -i.since, i.title))


def plain(title: str) -> str:
    """Drop signs in front of a title, the level has its own."""
    return re.sub(r"^[^\w(„\"'+-]+", "", title).strip() or title.strip()


def shorten(name: str) -> str:
    """The name without dividers and without words that only tell what kind of device it is."""
    words = name.replace(" | ", " ").split()
    return " ".join([x for x in words if x.casefold() not in _DEVICE] or words)


def cut(text: str, size: int) -> str:
    """Never in the middle of a word."""
    return text if len(text) <= size else f"{text[:size - 1].rsplit(' ', 1)[0]} …"


def skipped(title: str, patterns: Iterable[str]) -> bool:
    """Whether somebody does not want to see this title. A star stands for any text."""
    return any(fnmatchcase(title.casefold(), x.strip().casefold()) for x in patterns)


def read_level(title: str, description: str) -> int | None:
    """A level somebody wrote into an entry: a sign in front or "prio=alarm" in the text."""
    for word in reversed(_META.findall(description)):
        if (level := _WORDS.get(word.lower())) is not None:
            return level
    return next((v for k, v in _SIGNS.items() if title.lstrip().startswith(k)), None)


def readable(description: str) -> str:
    """The text without lines made for machines."""
    lines = [x for x in description.splitlines() if not x.startswith(("⚙", "— ")) and not re.fullmatch(r"\s*#?prio=\w+\s*", x)]
    return re.sub(r"\s+", " ", re.sub(r"[*_`#]+", "", " ".join(lines))).strip()


class Hidden:
    """What one person has ticked off or put off."""

    def __init__(self, book: dict[str, Any] | None = None) -> None:
        self.book: dict[str, dict[str, Any]] = dict(book or {})

    def hide(self, item: Item, now: float, until: float | None = None) -> None:
        """Hide it until something new happens, or until a certain moment."""
        self.book[item.uid] = {"marks": sorted(item.marks), "until": until, "seen": now}

    def hides(self, item: Item, now: float) -> bool:
        """Whether it stays away."""
        if (found := self.book.get(item.uid)) is None:
            return False
        if (found["until"] is None or now < found["until"]) and item.marks <= set(found["marks"]):
            found["seen"] = now
            return True
        del self.book[item.uid]
        return False

    def prune(self, now: float) -> None:
        """Forget what has long been gone."""
        self.book = {k: v for k, v in self.book.items() if now - v["seen"] < FORGET}


def compare(state: str, test: str, value: str) -> bool:
    """The test of an own rule. A sensor without a value only passes "missing"."""
    gone = state in ("unavailable", "unknown")
    if test == "missing" or gone:
        return test == "missing" and gone
    if test in ("above", "below"):
        try:
            number, limit = float(state), float(value.replace(",", "."))
        except ValueError:
            return False
        return number > limit if test == "above" else number < limit
    same = state.casefold() in [x.strip().casefold() for x in value.split(",")]
    return same if test == "is" else not same
