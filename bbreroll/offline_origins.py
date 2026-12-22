"""What the offline search offers: the game setups found on this PC and, per setup, the
origins — with the scenario script each of the GUI's origin names stands for.
Tkinter-free (unit-tested).
"""
import os

from bbseed import legends_options
from bbseed.mapgen import DESERTERS_UNVERIFIED, VERIFIED_LEGENDS, verified_setup

# GUI origin name -> scenario script under scripts/scenarios/world/, by its newest name (bbseed/legends_ids.py)
# (the `m.Name` of each scenario, Legends 19.4.22 and 20.0.9)
SCENARIO = {
    "A New Company": "early_access_scenario",
    "Anatomist": "anatomists_scenario",
    "Band of Poachers": "rangers_scenario",
    "Beast Slayers": "beast_hunters_scenario",
    "Davkul Cultists": "cultists_scenario",
    "Deserters": "deserters_scenario",
    "Gladiators": "gladiators_scenario",
    "Lone Wolf": "lone_wolf_scenario",
    "Manhunters": "manhunters_scenario",
    "Northern Raiders": "raiders_scenario",
    "Oathtakers": "paladins_scenario",
    "Peasant Militia": "militia_scenario",
    "Southern Mercenaries": "southern_quickstart_scenario",
    "Trading Caravan": "trader_scenario",
    "Adventuring Party": "legends_party_scenario",
    "Assassin": "legends_assassin_scenario",
    "Beggar": "legends_beggar_scenario",
    "Berserker": "legends_berserker_scenario",
    "Crusader": "legends_crusader_scenario",
    "Escaped Slaves": "legends_escaped_slaves_scenario",
    "The Free Company": "legends_free_company_scenario",
    "The Inquisition": "legends_inquisition_scenario",
    "Master Necromancer": "legends_solo_necro_scenario",
    "Noble": "legends_noble_scenario",
    "Nomad Tribe": "legends_nomad_scenario",
    "Original Beggar Challenge": "legends_beggar_scenario",
    "Random Party": "legends_random_party_scenario",
    "Random Solo": "legends_random_solo_scenario",
    "Random Trio": "legends_random_3_scenario",
    "Ranger": "legends_rangers_scenario",
    "Risen Legion": "legends_risen_legion_scenario",
    "Scaling Beggar Challenge": "legends_scaling_beggar_scenario",
    "Seer": "legends_seer_scenario",
    "Sisterhood": "legends_sisterhood_scenario",
    "The Cabal": "legends_necro_scenario",
    "The Troupe": "legends_troupe_scenario",
}
# names that only one generation of Legends (legends_options.generation) has: Legends 20 has one beggar origin
ONLY_IN = {"Original Beggar Challenge": 19, "Scaling Beggar Challenge": 19, "Beggar": 20}

# (display name, brother count). None = no fixed count (Random Party rolls 4-6 bros per seed).
# Display names + counts confirmed from mod_legends/hooks/scenarios/world/*.nut
# and scripts/scenarios/world/legend*_scenario.nut (Legends 19.4.22, the same in 20.0.9).
# Skipped: tutorial / random-origin picker / developer debug, and the 4 origins Legends
# hard-disables (Build your own, Druid [Legacy], Horse Party, Mage — isValid() is false).
ORIGINS = [
    # Vanilla origins (Legends-hooked)
    ("A New Company",                3),
    ("Anatomist",                    3),
    ("Band of Poachers",             3),
    ("Beast Slayers",                3),
    ("Davkul Cultists",              5),
    ("Deserters",                    3),
    ("Gladiators",                   3),
    ("Lone Wolf",                    1),
    ("Manhunters",                   6),
    ("Northern Raiders",             4),
    ("Oathtakers",                   2),
    ("Peasant Militia",             12),
    ("Southern Mercenaries",         3),  # requires Blazing Deserts DLC
    ("Trading Caravan",              2),
    # Legends-added origins
    ("Adventuring Party",            6),
    ("Assassin",                     1),
    ("Beggar",                       1),  # Legends 20
    ("Berserker",                    1),
    ("Crusader",                     1),
    ("Escaped Slaves",               5),  # requires Blazing Deserts DLC
    ("The Free Company",             5),
    ("The Inquisition",              3),
    ("Master Necromancer",           6),
    ("Noble",                        6),
    ("Nomad Tribe",                  5),
    ("Original Beggar Challenge",    1),  # Legends 19
    ("Random Party",              None),  # 4-6 bros, rolled per seed
    ("Random Solo",                  1),
    ("Random Trio",                  3),
    ("Ranger",                       2),
    ("Risen Legion",                 8),
    ("Scaling Beggar Challenge",     1),  # Legends 19
    ("Seer",                         1),
    ("Sisterhood",                   6),
    ("The Cabal",                    4),
    ("The Troupe",                   4),
]
COUNTS = dict(ORIGINS)

# Deserters create their recruits in onSpawnPlayer, after a search that depends on the generated map: the roster is
# not a function of the seed text alone. Each seed needs its whole map, so Deserters can be searched only on a setup
# whose maps were checked against the game (mapgen.verified_setup, see searchable()). NOT_SEARCHABLE: origin name ->
# the note for a setup where it is not offered.
NOT_SEARCHABLE = {"Deserters": DESERTERS_UNVERIFIED}

# Game setup shown in the GUI -> (bbseed profile, does it have the Legends origins?).
# Filled by refresh() from the game found on this PC: nothing to extract or configure.
LEGENDS = "Legends"       # the installed game with the mods in its data folder (Legends among them)
VANILLA = "Vanilla"       # the installed game without mods
MODDED = "Modded"         # offered instead of "Legends" when the mods there do not include Legends
SETUPS = {}
DEFAULT_SETUP = None
FOUND = None        # bbseed.profiles.installed_summary(): data folder, game version, mod zips, ...

# roster sizes of the unmodded game where they differ from the Legends counts the GUI lists
VANILLA_COUNTS = {"Davkul Cultists": 4}



def refresh():
    """(Re)build SETUPS from the installed game; returns FOUND (None if no game was found)."""
    global DEFAULT_SETUP, FOUND
    from bbseed import profiles
    SETUPS.clear()
    FOUND = profiles.installed_summary()
    if FOUND is not None:
        if FOUND["legends"]:
            SETUPS[LEGENDS] = ("legends", True)
        elif FOUND["mods"]:
            SETUPS[MODDED] = ("modded", False)
        SETUPS[VANILLA] = ("vanilla", False)
    if os.environ.get("BBSEED_RESEARCH_SETUPS"):        # pinned copies the engine was developed against
        known = profiles.names()
        if "research-legends" in known:
            SETUPS["Research: Legends 19.4.22"] = ("research-legends", True)
        if "research-vanilla" in known:
            SETUPS["Research: Vanilla 1.5.2.3"] = ("research-vanilla", False)
    DEFAULT_SETUP = next(iter(SETUPS), None)
    return FOUND


def found_text(details=False):
    """Which game and mods the setups stand for: one line, or with `details` the mod files too."""
    if FOUND is None:
        return ("BB Reroll cannot find Battle Brothers on this computer. Click \"Game folder\". "
                "Then select the folder of the game.")
    mods = FOUND["mods"]
    line = "Battle Brothers %s with %s in %s" % (
        FOUND["game_version"] or "(version not known)",
        "no mods" if not mods else "1 mod file" if len(mods) == 1 else "%d mod files" % len(mods), FOUND["data"].parent)
    if details and mods:
        line += "\n\nMods (the zip files in the data folder):\n" + "\n".join("  " + m for m in mods)
    return line


def found_short():
    """The game in a few words, for the window's header."""
    if FOUND is None:
        return "Game not found"
    mods = FOUND["mods"]
    return "Battle Brothers %s · %s" % (FOUND["game_version"] or "",
                                        "no mods" if not mods else "1 mod" if len(mods) == 1 else "%d mods" % len(mods))


def reroll_mod_warning():
    """Text for the player when BB Reroll's in-game mod sits in the game's data folder, else None.
    That mod re-seeds every campaign start, so with it the game does not give the plain
    rosters the offline search finds."""
    if FOUND is None or not FOUND.get("reroll_mod"):
        return None
    return ("The in-game mod of BB Reroll 3 (%s) is in the data folder of the game. With this mod, the game "
            "gives different brothers for each seed, and the seeds from BB Reroll do not match. Remove the file. "
            "Then start Battle Brothers again." % ", ".join(FOUND["reroll_mod"]))


def legends_version(setup):
    """The Legends version of a setup ("20.0.9"), as the installed files tell it. None without Legends, and when it is
    not known."""
    profile, legends = SETUPS.get(setup, (None, False))
    if not legends:
        return None
    return (FOUND or {}).get("legends_version") if profile == "legends" else VERIFIED_LEGENDS     # else the pinned copy


def map_options(setup):
    """The Map Options (bbseed/legends_options.py) this setup has; () without Legends."""
    return _options(setup, legends_options.map_options)


def recruit_options(setup):
    """The Mod Options that change the brothers on this setup; () without Legends."""
    return _options(setup, legends_options.recruit_options)


def _options(setup, choose):
    profile, legends = SETUPS.get(setup, (None, False))
    if not legends:
        return ()
    return choose(legends_version(setup), (FOUND or {}).get("legends_settings") if profile == "legends" else None)


def is_legends_only(name):
    return SCENARIO[name].startswith(("legends_", "legend_"))


def verified_for_maps(setup):
    """Were the maps of this game setup checked against the game (mapgen.verified_setup), as the installed files say
    it? Legends: game 1.5.2.3, a version of mapgen.CHECKED_LEGENDS and no mod beyond Legends' own set. Vanilla: game 1.5.2.3
    with every DLC (the mod zips on the disk do not matter: the base game loads none). Any other setup: no."""
    profile, _legends = SETUPS.get(setup, (None, False))
    if FOUND is None or profile not in ("legends", "vanilla"):
        return False
    game = FOUND.get("game_version")
    if profile == "vanilla":
        return bool(verified_setup(game, None, [], FOUND.get("dlc_complete", False)))
    version = legends_version(setup)
    return version is not None and bool(        # None would mean the base game there
        verified_setup(game, version, FOUND.get("mods") or [], FOUND.get("dlc_complete", False)))


DESERTERS = "deserters_scenario"


def is_deserters(name):
    """Is this GUI origin name the Deserters origin?"""
    return SCENARIO.get(name) == DESERTERS


def searchable(name, setup):
    """May this origin be searched on this setup? Everything but the NOT_SEARCHABLE origins always; those (Deserters)
    only where the maps are verified."""
    return name not in NOT_SEARCHABLE or verified_for_maps(setup)


def not_offered(setup):
    """{origin name: note} of the origins this setup does not offer because its maps are not verified (empty on a
    verified setup)."""
    return {} if verified_for_maps(setup) else dict(NOT_SEARCHABLE)


def names_for(setup):
    """Origin names offered for a game setup, in the GUI's order: the known origins (of its
    Legends version), then any the setup's own mods add (see add_extras)."""
    profile, legends = SETUPS.get(setup, (None, False))
    generation = legends_options.generation(legends_version(setup))
    known = [n for n in BUILT_IN if searchable(n, setup) and (legends or not is_legends_only(n))
             and ONLY_IN.get(n, generation) == generation]
    return known + EXTRAS.get(profile, [])


def current_name(name, setup):
    """The name this setup has for a saved origin name: the origin with the same script when only the other generation
    of Legends has the name. Any other name comes back as it is."""
    names = names_for(setup)
    if name in names or name not in SCENARIO:
        return name
    return next((n for n in names if SCENARIO[n] == SCENARIO[name]), name)


# The origin names above, before origins of other mods were added to SCENARIO.
BUILT_IN = tuple(SCENARIO)
# Not origins of their own: the tutorial, and vanilla's "Random" (the menu picks one of the other
# origins with a random draw before the campaign seed is applied — the pick is not the seed's).
NOT_ORIGINS = {"tutorial_scenario", "random_scenario"}
# profile -> names of origins its mods add, beyond the known ones
EXTRAS = {}


def menu_extras(catalog):
    """[(name, script)] of the origins the game's own menu offers that the known list does not
    have — added by other mods — and that the catalog could roll. A name the list already uses
    for another origin gets the script name added."""
    if not catalog:
        return []
    known = set(SCENARIO.values()) | NOT_ORIGINS
    rolled = catalog.get("talents") or {}
    out = []
    for script, _sid, title in catalog.get("origins") or ():
        if script in known or script not in rolled or "error" in rolled[script]:
            continue
        name = title if title not in SCENARIO or SCENARIO[title] == script else "%s (%s)" % (title, script)
        out.append((name, script))
    return out


def add_extras(profile, catalog):
    """Offer the origins a setup's mods add (from its catalog); returns their names."""
    names = []
    for name, script in menu_extras(catalog):
        SCENARIO[name] = script
        names.append(name)
    EXTRAS[profile] = names
    return names


refresh()
