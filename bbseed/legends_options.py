"""The Mod Options of Legends that decide what a seed gives, for each Legends version the program supports.

Legends 20 changed them: one "Water" option in place of "Land Mass Ratio" and "Water", and three options for women in
place of "Battle Sisters". An option is known by the id that Legends registers it under
(mod_legends/register/modsettings.nut). Never set an id the installed Legends does not have: ::getModSetting raises an
error for it, and the search stops. So a list of options is always asked for the installed Legends: by the ids that its
file registers (profiles.installed_summary()["legends_settings"]), or by its version when they are not known.

Options that never change a seed are not here: "NPC Female Character %" (EnemyFemaleGenderPercent) only moves the draws
after the map, "(Debug) Show Entire Map" shows the map, "Skip Camp Tutorial" is about the camp.

A number is an int here, a yes / no option a bool, a choice the text of the game. tests/test_legends_options.py compares
the table with the settings of both games.
"""
import re
from typing import NamedTuple

NUMBER, CHOICE, YES_NO = "number", "choice", "yes_no"
OLDEST, NEWEST = 19, 20


class Option(NamedTuple):
    key: str                # the id of the setting
    label: str              # its name in the game
    kind: str               # NUMBER, CHOICE or YES_NO
    default: object
    low: int = None         # NUMBER: the slider of the game goes from low to high in steps
    high: int = None
    step: int = None
    choices: tuple = ()     # CHOICE: the texts; the game takes the first one for a saved text it does not know
    since: int = OLDEST     # the first and the last generation (see generation()) with this option
    until: int = NEWEST


# in the order of the page in the game (Legends 19: "Map Options", Legends 20: "Campaign Options")
MAP_OPTIONS = (
    Option("LandRatio", "Land Mass Ratio", NUMBER, 50, 45, 70, 1, until=19),
    Option("Water", "Water", NUMBER, 38, 28, 42, 1, until=19),
    Option("WaterLevel", "Water", NUMBER, 50, 45, 65, 1, since=20),
    Option("Snowline", "Snowline", NUMBER, 85, 75, 95, 1),
    Option("Settlements", "Settlements", NUMBER, 19, 19, 27, 1),
    Option("Factions", "Factions", NUMBER, 3, 2, 6, 1),
    Option("StackCitadels", "Decked Out Citadels", YES_NO, False),
    Option("AllTradeLocations", "All trade buildings available", YES_NO, False),
)
# they change the brothers (and with them the start tile, never the towns)
RECRUIT_OPTIONS = (
    Option("GenderEquality", "Battle Sisters", CHOICE, "Enabled",
           choices=("Disabled", "Enabled", "Enabled (Cosmetic)"), until=19),
    Option("FemaleGenderPercent", "Player Female Character %", NUMBER, 25, 0, 100, 5, since=20),
    Option("GenderStatDifference", "Gender Stat Difference", CHOICE, "Enabled",
           choices=("Enabled", "Disabled (Cosmetic)"), since=20),
    Option("CommanderAvatarGender", "Commander Avatar Gender", CHOICE, "Random",
           choices=("Random", "Male", "Female"), since=20),
)


def generation(version=None):
    """19 or 20: the generation whose rules a Legends version ("19.4.22") follows. A version nobody knows yet counts as
    the newest one, and so does no version."""
    found = re.match(r"\s*v?(\d+)", str(version or ""))
    return max(OLDEST, min(NEWEST, int(found.group(1)))) if found else NEWEST


def map_options(version=None, settings=None):
    """The Map Options of a Legends. settings: the ids it registers, when they are known; else its version decides."""
    return _of(MAP_OPTIONS, version, settings)


def recruit_options(version=None, settings=None):
    """The options that change the brothers, as map_options()."""
    return _of(RECRUIT_OPTIONS, version, settings)


def _of(options, version, settings):
    if settings:
        return tuple(option for option in options if option.key in settings)
    wanted = generation(version)
    return tuple(option for option in options if option.since <= wanted <= option.until)


def defaults(options):
    """{key: the default of Legends}."""
    return {option.key: option.default for option in options}
