"""Constants for PrioSpotter."""

from datetime import timedelta

DOMAIN = "priospotter"
CARD_URL = "/priospotter/priospotter-card.js"
SIGNAL = f"{DOMAIN}_news"

# Where the entries come from.
TASKS, NOTICES, REPAIRS, UPDATES = "tasks", "notices", "repairs", "updates"
OPENINGS, LIGHTS, CALENDARS, PARCELS, RULES = "openings", "lights", "calendars", "parcels", "rules"
SOURCES = (TASKS, NOTICES, REPAIRS, UPDATES, OPENINGS, LIGHTS, CALENDARS, PARCELS, RULES)

# Settings of the house.
CONF_TASKS = "task_lists"
CONF_SYSTEM = "system"
CONF_AHEAD = "days_ahead"
CONF_SKIP = "skip"
CONF_CALENDARS = "calendars"
CONF_EVE = "calendars_eve"
CONF_PARCELS = "parcel_sensors"
CONF_OPENINGS = "opening_entities"
CONF_LIGHTS = "light_entities"
CONF_WEATHER = "weather_entity"
CONF_TEMP = "temperature_entity"
CONF_COLD = "cold_below"
CONF_MINUTES = "open_minutes"

# A list belongs to one person, a rule to the house.
LIST, RULE = "list", "rule"
CONF_SOURCES = "sources"
CONF_NOTIFY = "notify"
CONF_WATCH = "watch"
CONF_ENTITY = "entity_id"
CONF_TEST = "test"
CONF_VALUE = "value"
CONF_FOR = "for_minutes"
CONF_LEVEL = "level"
IS, IS_NOT, ABOVE, BELOW, MISSING = "is", "is_not", "above", "below", "missing"
TESTS = (IS, IS_NOT, ABOVE, BELOW, MISSING)

DAYS_AHEAD = 7

TICK = timedelta(minutes=1)
FETCH = timedelta(minutes=5)
CALM_SECONDS = 1
SAVE_SECONDS = 30

# iOS allows about 40 to 70 reloads a day, so only important news is quick.
PUSH_IMPORTANT = 120
PUSH_INFO = 3600
PUSH_PER_DAY = 40
