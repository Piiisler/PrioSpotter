"""The few sentences PrioSpotter writes itself."""

TEXTS = {
    "de": {
        "open": "{name} offen", "unlocked": "{name} nicht abgeschlossen",
        "away": "Niemand zu Hause", "away_brief": "niemand da", "raining": "Es regnet", "rain": "Regen ab {time}", "storm": "Sturm", "cold": "Seit {time} offen, draußen {temp} °C",
        "light": "Licht an: {names}", "lights": "{n} Lichter an",
        "update": "1 Update offen", "updates": "{n} Updates offen",
        "repair": "Reparatur: {domain}",
        "day": "Heute: {title}", "today": "{time} {title}", "tomorrow": "Morgen {time} {title}", "tomorrow_day": "Morgen: {title}",
        "overdue": "Überfällig seit {date}", "due": "Heute fällig", "due_on": "Fällig am {date}", "due_time": "Heute fällig bis {time}",
        "calm": "Alles ruhig", "important": "{n} wichtig", "info": "{n} Info", "infos": "{n} Infos",
    },
    "en": {
        "open": "{name} is open", "unlocked": "{name} is not locked",
        "away": "Nobody at home", "away_brief": "nobody in", "raining": "It is raining", "rain": "Rain from {time}", "storm": "Storm", "cold": "Open since {time}, {temp} °C outside",
        "light": "Light on: {names}", "lights": "{n} lights on",
        "update": "1 update available", "updates": "{n} updates available",
        "repair": "Repair: {domain}",
        "day": "Today: {title}", "today": "{time} {title}", "tomorrow": "Tomorrow {time} {title}", "tomorrow_day": "Tomorrow: {title}",
        "overdue": "Overdue since {date}", "due": "Due today", "due_on": "Due on {date}", "due_time": "Due today by {time}",
        "calm": "All quiet", "important": "{n} important", "info": "{n} info", "infos": "{n} infos",
    },
}


def text(language: str, key: str, **values: object) -> str:
    """One sentence in the language of the system."""
    return TEXTS.get(language[:2], TEXTS["en"])[key].format(**values)
