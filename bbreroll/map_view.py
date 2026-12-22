"""The GUI's Map view without tkinter: the fields of the conditions and their texts, the checks that turn what the
player typed into map conditions and Map Options, the values the settings file keeps, and the small rules the window
needs (when the view is closed, when the game version is not the verified one, when the odds estimate may show, how big
the picture is).
Unit-tested (tests/test_map_view.py).

Fields (all text, as the player typed them):
    conditions: {"ports", "ports_south", "ports_north", "north_band", and one per town type (map_conditions.TOWN_TYPES)}
                "0" = no condition; the band is a percent (1..99, default 33)
    options:    the Map Options of the installed Legends (bbreroll/mod_options.py, bbseed/legends_options.py)
The conditions go to the search as criteria["map"]; the options go to it as mod_settings (mod_options.mod_settings) and
into map_conditions.problems(). They matter only when a map condition is set: they never change the brothers, so a
search without map conditions sends none. The one exception is Deserters: its brothers are made on the map, so a
Deserters search always sends them.
The base game (setup "Vanilla", every DLC, no mod) has the conditions only: its tuple of Map Options is ().
"""
from bbreroll import mod_options
from bbreroll.map_conditions import TOWN_TYPES
from bbseed import legends_options, mapdraw
from bbseed.mapgen import (DEFAULT_NORTH_BAND, FIRST_CAMPAIGN, NOT_VERIFIED, VERIFIED_GAME,  # noqa: F401
                           VERIFIED_LEGENDS, verified_setup)

# One map with the default Map Options: mean 23.9 s with Legends, 21.9 s with the base game (Python 3.15, 8 workers,
# 80 seeds, 2026-11-02). A low Land Mass Ratio with a high Water value makes the generator reject far more land / sea attempts: one
# seed's map took 149 attempts and 352 s at Land Mass Ratio 45 with Water 42 (final review M1). There is no attempt
# cap; the texts say so. Legends 20.0.9 needs the same time as 19.4.22 (side by side on 2026-12-22, 300 and 80 maps:
# 30.0 s and 29.2 s with 17 workers); with Water 65, its maximum, 20 maps took 86 s on average and up to 230 s.
MAP_SECONDS = 25
MIN_MAPS = 30               # maps built before the "about 1 in N" estimate shows
# Deserters: one whole map run on through the start (onSpawnPlayer) per seed: mean 24.4 s with Legends, 21.9 s with
# the base game (Python 3.15, 8 workers, 80 seeds, 2026-11-02).
DESERTERS_SECONDS = 25
MIN_TESTED = 100            # seeds tested before it shows (as for the brothers alone)

# ------------------------------------------------------------------ the fields
CONDITION_LABELS = {"ports": "Ports", "ports_south": "Southern ports", "ports_north": "Northern ports",
                    "north_band": "North band (%)"}
TOWN_LABELS = dict(TOWN_TYPES)
COUNT_KEYS = ("ports", "ports_south", "ports_north")

# The tooltips of the fields. "ports_south" counts the ports that are city states (mapgen.counts).
CONDITION_TIPS = {"ports": "The minimum number of ports on the map. A port lets you travel by ship.",
                  "ports_south": "The minimum number of city states that have a port. City states are in the south.",
                  "ports_north": "The minimum number of ports in the north band. City states do not count here.",
                  "north_band": "The top part of the map, in percent. A northern port is a port in this part."}


def town_tip(label):
    """The tooltip of a town field: 'The minimum number of strongholds on the map.'"""
    return "The minimum number of %s on the map." % label.lower()


# ------------------------------------------------------------------ texts (simplified writing rules)
WAIT = "Each map takes about %d seconds with the default Map Options." % MAP_SECONDS
WAIT_BASE = "Each map takes about %d seconds." % MAP_SECONDS      # the base game has no Map Options
CHECK_BUILDING = "Building the map."      # no event comes until it is built
# for each generation of Legends (legends_options.generation): the Map Options that make a map slow, and their page
SLOW_OPTIONS = {19: "A low Land Mass Ratio with a high Water value can make one map take many minutes.",
                20: "A high Water value can make one map take several minutes."}
OPTIONS_PAGE = {19: "Map Options", 20: "Campaign Options"}
HELP = ("Set the minimum number of ports and towns. A port lets you travel by ship. North band: the top part of the "
        "map, in percent. Each map takes about %d seconds with the default Map Options. Set brother conditions too, "
        "if you can. %s\n"
        "The map depends on the Map Options of the game. The program reads them from your saved Mod Options "
        "(Legends Mod, page %s). The Map Options do not change the brothers.")
HELP_BASE = ("Set the minimum number of ports and towns. A port lets you travel by ship. North band: the top part of "
             "the map, in percent. Each map takes about %d seconds. Set brother conditions too, if you can.\n"
             "The base game has no Map Options. Its map depends on the DLCs, so map conditions need all DLCs. "
             "The map does not change the brothers." % MAP_SECONDS)
OPTIONS_TITLE = ("Map Options. The program reads them from your saved Mod Options. You can change them, "
                 "for example to the Mod Options of a friend.")
READ_BUTTON = "Read my Mod Options"
OPTIONS_DIFFER = ("These Map Options are not the same as your saved Mod Options. Click Read my Mod Options to use the "
                  "saved values.")
NO_SAVED_OPTIONS = "The program cannot read your saved Mod Options. It uses the values in the fields."
NEEDS_SETUP = "Map conditions need Legends, or the base game with all DLCs and no mods."
NEEDS_ALL_DLC = "Map conditions for the base game need all DLCs. Some DLCs are not installed."
TURNED_OFF = ("Map conditions are off. They did not work with this game setup. "
              "Change a Map Option to turn them on again.")
TURNED_OFF_BASE = ("Map conditions are off. They did not work with this game setup. "
                   "Start the program again to turn them on.")
MAP_FATAL_ADVICE = ("Map conditions are off. Change a Map Option in the Map view to turn them on again. "
                    "Roster searches still work.")
MAP_FATAL_ADVICE_BASE = ("Map conditions are off. Start the program again to turn them on. "
                         "Roster searches still work.")
DESERTERS_INFO_BASE = ("Deserters make their brothers on the map. Each seed needs its whole map. "
                       "A map takes about %d seconds for each worker." % DESERTERS_SECONDS)
DESERTERS_INFO = DESERTERS_INFO_BASE + " Use the same Map Options in the game."      # Legends has Map Options
DESERTERS_NEEDS_MAPS = "Deserters need the world map. "
# The setup kinds the GUI passes (not the menu names): Legends, the base game ("Vanilla"), Modded (mods, no Legends).
SETUP_KINDS = ("Legends", "Vanilla", "Modded")


def help_text(setup, legends=None):
    """The Map view's help: Legends' names the Map Options (legends = its version); the base game's names the DLCs its
    map depends on."""
    if setup != "Legends":
        return HELP_BASE
    generation = legends_options.generation(legends)
    return HELP % (MAP_SECONDS, SLOW_OPTIONS[generation], OPTIONS_PAGE[generation])


def wait_text(setup):
    """How long a map takes, as the texts say it: with Legends' default Map Options, or the base game's text."""
    return WAIT if setup == "Legends" else WAIT_BASE


def deserters_speed(workers):
    """How many Deserters seeds a search tests each minute, about, with this many workers (one map per seed)."""
    return max(1, workers) * 60 / DESERTERS_SECONDS


def deserters_info(setup):
    """The Deserters line of the origin info: the base game has no Map Options to use again in the game."""
    return DESERTERS_INFO if setup == "Legends" else DESERTERS_INFO_BASE


def first_campaign_line(origin_is_deserters, legends):
    """The line under a Deserters result on Legends (the maps are built as in the first campaign after the game
    starts): the text of the seed post. "" for other origins and for the base game (legends False)."""
    return FIRST_CAMPAIGN if origin_is_deserters and legends is not False else ""


def deserters_note(workers, setup="Legends"):
    """The note before a Deserters search: every seed needs its map, how fast that is with this many workers, and
    when the estimate of the odds shows (the maps are the seeds: MIN_MAPS of them)."""
    workers = max(1, workers)
    return ("%s With %d worker%s, the search tests about %s seeds each minute. The estimate of the odds shows after "
            "%d seeds." % (deserters_info(setup), workers, "" if workers == 1 else "s",
                           format(round(deserters_speed(workers), 1), "g"), MIN_MAPS))


def deserters_wait_note(odds, workers):
    """The note while the first maps of a Deserters search are built, "" once there are MIN_MAPS of them."""
    seeds = odds.get("tested", 0)
    if seeds >= MIN_MAPS:
        return ""
    return ("Each seed needs its whole map. A map takes about %d seconds for each worker. "
            "The estimate of the odds shows after %d seeds. Seeds tested: %d." % (DESERTERS_SECONDS, MIN_MAPS, seeds))


def default_conditions():
    """Every condition field with no condition (the band with its default)."""
    out = {key: "0" for key in CONDITION_LABELS}
    out["north_band"] = str(DEFAULT_NORTH_BAND)
    out.update({key: "0" for key in TOWN_LABELS})
    return out


# ------------------------------------------------------------------ what the player typed
def build(conditions, option_texts, options):
    """(map criteria, values of the Map Options, errors) from the fields. options: the Map Options of the installed
    Legends, () for the base game (it has none: {} and no errors for them).

    No map condition set (and no error): (None, None, []) - the search then has no map and sends no Map Options.
    Otherwise criteria are in the shape bbseed.search.normalize_map takes as it is: every count a number, the band
    a number from 1 to 99 (blank = the default), "towns" with the town types above 0. The Map Options are checked
    against the game's ranges only now, because without a map condition they are not used.
    Errors (texts for the player, in the order of the fields): then criteria and options are None."""
    counts, bad = {}, {}
    for key in list(COUNT_KEYS) + list(TOWN_LABELS):
        text = str(conditions.get(key) if conditions.get(key) is not None else "").strip()
        n = 0 if text == "" else mod_options.whole(text)
        if n is None:
            bad[key] = "%s must be a whole number of 0 or more." % (CONDITION_LABELS.get(key) or TOWN_LABELS[key])
        else:
            counts[key] = n
    band_text = str(conditions.get("north_band") if conditions.get("north_band") is not None else "").strip()
    band = DEFAULT_NORTH_BAND if band_text == "" else mod_options.whole(band_text)
    band_ok = band is not None and 1 <= band <= 99
    if not bad and not any(counts.values()):
        return None, None, []
    errors = [bad[key] for key in COUNT_KEYS if key in bad]
    if not band_ok:
        errors.append("%s must be a whole number from 1 to 99." % CONDITION_LABELS["north_band"])
    errors += [bad[key] for key in TOWN_LABELS if key in bad]
    parsed, option_errors = mod_options.values(option_texts, options)
    errors += option_errors
    if errors:
        return None, None, errors
    criteria = {key: counts[key] for key in COUNT_KEYS}
    criteria["north_band"] = band
    criteria["towns"] = {key: counts[key] for key in TOWN_LABELS if counts[key]}
    return criteria, parsed, []


def conditions_from_spec(map_criteria):
    """The conditions as field texts from the "map" of a self-test spec, in the shape the search takes
    ({"ports": 3, "towns": {"city_state": 2}}). What the spec leaves out has its default."""
    conditions = default_conditions()
    for key, value in (map_criteria or {}).items():
        if key == "towns":
            for town, n in value.items():
                conditions[town] = str(n)
        else:
            conditions[key] = str(value)
    return conditions


# ------------------------------------------------------------------ the settings file
def from_settings(data):
    """The conditions from a settings file ("map": the texts as typed); what is missing or damaged has its default (a
    file from before the Map view has none)."""
    saved = data.get("map")
    saved = saved if isinstance(saved, dict) else {}
    return {key: str(saved[key]) if isinstance(saved.get(key), (str, int)) and not isinstance(saved[key], bool) else default
            for key, default in default_conditions().items()}


# ------------------------------------------------------------------ the game version and the view's state
def verified(game_version, legends_version, mods=None, dlc_complete=True):
    """Were maps of this game, this Legends version and this mod set checked against the real game? mods: the mod
    zips (file names, or the workers' info["mods"]): any mod beyond Legends, MSU and Modern Hooks makes the maps
    "not verified" (a mod can hook the map generator). None: only the versions count. Vanilla (legends_version None)
    needs dlc_complete and no mod at all."""
    return verified_setup(game_version, legends_version, mods, dlc_complete)


def result_verified(info):
    """Were the maps of the setup a result was made on checked against the game? `info` = the result's report info
    (gui `_report_info`: "version" = the Legends version or "Vanilla <game>", "legends", "game_version", "mods",
    "dlc_complete"). Anything missing counts as not verified: the map window then draws no start marker."""
    info = info or {}
    legends = info.get("version") if info.get("legends") else None
    if info.get("legends") and not legends:
        return False
    return verified(info.get("game_version"), legends, info.get("mods") or [], bool(info.get("dlc_complete")))


def start_line(summary, info):
    """The note under a map window's legend when the picture shows the company's start (a verified setup and a start
    tile in the summary): "" otherwise. With Legends it says the start is for the first campaign after the game
    starts (the search builds every map at black-market counter 0, and the start comes after the roads)."""
    if not (summary or {}).get("start") or not result_verified(info):
        return ""
    return FIRST_CAMPAIGN if (info or {}).get("legends") else ""


def view_state(setup, off, dlc_complete):
    """(do map conditions count?, the line that says why not - or None), for a SETUP_KINDS setup. Legends: always
    (the DLCs do not matter). The base game ("Vanilla"): only with every DLC (dlc_complete). Modded and any other
    setup: never. `off` means a fatal map event in this session. On Legends a changed Map Option ends it; on the base
    game a restart of the program ends it. A change of the setup or the game folder ends it on both."""
    if setup == "Legends":
        return (False, TURNED_OFF) if off else (True, None)
    if setup == "Vanilla":
        if not dlc_complete:
            return False, NEEDS_ALL_DLC
        return (False, TURNED_OFF_BASE) if off else (True, None)
    return False, NEEDS_SETUP


def fields_open(setup, dlc_complete=True):
    """May the player type in the fields? On Legends always, also while map conditions are off: the player must be
    able to change a Map Option, which turns them on again (the extreme Land Mass Ratio and Water values can make
    a map that the game never finishes). On the base game the fields are the conditions only (it has no Map
    Options), open with every DLC. Modded has no map to set."""
    if setup == "Legends":
        return True
    if setup == "Vanilla":
        return bool(dlc_complete)
    return False


# ------------------------------------------------------------------ the odds estimate while maps are built
def estimate_ready(odds, map_run, map_first):
    """May "about 1 in N seeds" show? Without map conditions after 100 tested seeds (as always). With them after
    MIN_MAPS maps (a map costs 25 s, so 100 would take about five minutes on 8 workers); when brother conditions
    come first the seeds are cheap and the 100 are needed too (the brothers' own rates must be sound)."""
    tested, maps = odds.get("tested", 0), odds.get("maps", 0)
    if not map_run:
        return tested >= MIN_TESTED
    return maps >= MIN_MAPS and (map_first or tested >= MIN_TESTED)


def brother_estimate(odds, map_run, map_first):
    """The estimate for a run with brother AND map conditions until MIN_MAPS maps are built: how often a seed's
    brothers meet their conditions (the rate of the roster sift, which a roster-only search shows after 100 seeds),
    with the number of maps built so far. "" in any other case: the full estimate (estimate_ready) or the wait note
    speaks. Rare brother conditions need hours for 30 maps; this keeps their rate in view meanwhile."""
    if not map_run or map_first:
        return ""
    chance, maps = odds.get("chance_brothers"), odds.get("maps", 0)
    if not chance or maps >= MIN_MAPS or odds.get("tested", 0) < MIN_TESTED:
        return ""
    return ("Approximately 1 in %s seeds meets the brother conditions (from %s seeds). Maps built: %d. "
            "The estimate with the maps shows after %d maps." % (format(round(1 / chance), ","),
                                                                 format(odds["tested"], ","), maps, MIN_MAPS))


def rate_text(rate):
    """Seeds per second for the watch line: one decimal below 10 (a search that builds maps tests 0.1 seeds a second:
    "0/s" looked stuck), whole numbers from 10."""
    return "%.1f" % rate if rate < 10 else "%.0f" % rate


def wait_note(odds, setup="Legends"):
    """The note while the first maps are built, "" once there are MIN_MAPS. setup: the Map view's setup kind (the
    base game's text has no Map Options)."""
    maps = odds.get("maps", 0)
    if maps >= MIN_MAPS:
        return ""
    return "%s The estimate shows after %d maps. Maps built: %d." % (wait_text(setup), MIN_MAPS, maps)


# ------------------------------------------------------------------ the picture
MIN_SCALE = 0.3
_RESERVE = 284              # title bar, the two text lines, the picture buttons and the taskbar


def canvas_scale(summary, screen_height):
    """The scale (1.0 = mapdraw's own size, 7 x 8 pixels a tile) of the map window's picture: as big as fits a
    screen of that height, at most 1.0 and at least MIN_SCALE. On a 1440-pixel screen the Legends map (140 x 170
    tiles) is about 1156 pixels high."""
    _w, height = mapdraw.picture_size(summary, 1)
    return min(1.0, max(MIN_SCALE, (screen_height - _RESERVE) / height))


# ------------------------------------------------------------------ the Trade routes box (bbseed/trade.py)
# Ticked: every result's map window and its copied / saved picture show the 3 best trade loops for the start of the
# game. Saved in the settings file as "trade_routes"; off unless the player ticks it.
TRADE_ROUTES_LABEL = "Trade routes"
TRADE_ROUTES_TITLE = "Show on the map"
TRADE_ROUTES_TIP = ("Shows the 3 best trade loops for the start of the game: buy goods where a village makes them, "
                    "sell them where they pay most.")
TRADE_ROUTES_WAIT = "Finding the trade routes..."


def trade_routes_setting(data):
    """The box's saved state: True only for a saved true; no key or anything else is off."""
    return data.get("trade_routes") is True
