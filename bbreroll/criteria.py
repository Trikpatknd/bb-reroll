"""The search criteria as the GUI holds them: default trait lists, the criteria dict the
offline search takes, and the checks made before a search starts.

Tkinter-free so it is unit-tested (tests/test_criteria.py).

A criteria dict:
    {"stars_by_slot": {"*": {stat: min}, "1": {stat: min}, ...},   # slot = roster position
     "banned": [trait ids], "required": [trait ids], "required_mode": "any" | "all",
     "tiers_by_slot": {slot: {stat: "mid" | "high"}},
     "backgrounds_by_slot": {"1": [background ids], ..., "any": [ids at least one brother has]}}
A numeric slot row replaces the "*" row for that brother (it is not merged with it).
"""
import re

from bbseed import legends_ids
from bbseed.mapgen import MAP_NOT_BUILT

STATS = ["hp", "fat", "res", "init", "msk", "rsk", "mdf", "rdf"]

# Legends-aware trait categorization. IDs are the game's `trait.X` skill IDs without the
# `trait.` prefix. The defaults reflect a typical "strong roll, no glaring flaws" preset —
# every one of them can be unticked, renamed or removed in the GUI.
DEFAULT_BANNED = [
    # Vanilla bad traits (33)
    "addict", "ailing", "asthmatic", "bleeder", "brute", "clubfooted", "clumsy",
    "cocky", "craven", "dastard", "disloyal", "drunkard", "dumb", "fainthearted",
    "fat", "fear_beasts", "fear_greenskins", "fear_undead", "fragile",
    "gluttonous", "greedy", "hesitant", "impatient", "insecure", "irrational",
    "mad", "night_blind", "paranoid", "pessimist", "short_sighted",
    "superstitious", "tiny", "weasel",
    # Legends-added bad traits (11)
    "legend_cannibalistic", "legend_deathly_spectre", "legend_double_tongued",
    "legend_nyctophobia", "legend_fear_nobles", "legend_fleshless", "legend_lumbering",
    "legend_predictable", "legend_rotting_flesh", "legend_slack",
    "legend_withering_aura",
]
DEFAULT_REQUIRED = [
    # Vanilla good traits (22)
    "athletic", "bloodthirsty", "brave", "bright", "determined", "dexterous",
    "eagle_eyes", "fearless", "huge", "iron_jaw", "iron_lungs", "loyal", "lucky",
    "optimist", "quick", "spartan", "strong", "sure_footing", "survivor", "swift",
    "teamplayer", "tough",
    # Legends-added good traits (13)
    "legend_aggressive", "legend_ambitious", "legend_arena_champion",
    "legend_arena_invictus", "legend_natural_order", "legend_charming",
    "legend_martial", "legend_talented", "legend_pragmatic", "legend_seductive",
    "legend_steady_hands", "legend_sureshot",
    "legend_unpredictable",
]


def default_criteria() -> dict:
    """What a fresh install starts with: the default lists, nothing ticked off, no stars."""
    return {"stars_by_slot": {"*": {}}, "banned": list(DEFAULT_BANNED), "required": list(DEFAULT_REQUIRED),
            "required_mode": "any"}


def is_trivial(criteria: dict) -> bool:
    """No stars, no stat rolls and no traits asked for: every seed matches."""
    any_star = any(any(v > 0 for v in s.values()) for s in criteria["stars_by_slot"].values())
    any_roll = any(any(v in ("mid", "high") for v in s.values()) for s in (criteria.get("tiers_by_slot") or {}).values())
    any_background = any((criteria.get("backgrounds_by_slot") or {}).values())
    return not (any_star or any_roll or any_background or criteria["required"] or criteria["banned"])


def to_int(text):
    """int(text), or None when it is not a whole number."""
    try:
        return int(str(text).strip())
    except ValueError:
        return None


def number_errors(values: dict, cpu_threads: int) -> list:
    """Problems with the numeric search settings ({"Max seeds": n, "Stop after matches": n,
    "Workers": n}, None = not a number), as messages for the player; empty when fine."""
    errors = ["%s must be a whole number of 1 or more." % name for name, v in values.items() if v is None or v < 1]
    if not errors and values.get("Workers", 1) > cpu_threads:
        errors.append("Workers: this computer has %d processor threads. Use %d or less." % (cpu_threads, cpu_threads))
    return errors


_STAT_NAMES = {"hp": "HP", "fat": "FAT", "res": "RES", "init": "INIT", "msk": "MSK", "rsk": "RSK", "mdf": "MDF",
               "rdf": "RDF"}


def explain_failure(reason: str, display=None, background_names=None) -> str:
    """The search's short failure reason (bbseed.search.slot_failure) as a sentence for the
    player. display(trait_id) gives a trait's name, background_names {id: name} a background's.
    Unknown forms are returned as they are."""
    display = display or id_to_display
    m = re.match(r"bro(\d+) background (\w+)$", reason)
    if m:
        from bbreroll.backgrounds import display as background
        return "Brother %s has the background %s. Your condition is a different background." % (
            m.group(1), background("background." + m.group(2), background_names))
    if reason == "no bro with a wanted background":
        return "No brother has a background from your conditions."
    m = re.match(r"bro(\d+) (\w+)\*(\d+)<(\d+)$", reason)
    if m:
        return "Brother %s has %s %s stars. The minimum is %s." % (
            m.group(1), m.group(3), _STAT_NAMES.get(m.group(2), m.group(2).upper()), m.group(4))
    m = re.match(r"bro(\d+) (\w+) roll (\w+)<(\w+)$", reason)
    if m:
        return "The %s roll of brother %s is %s. The minimum is %s." % (
            _STAT_NAMES.get(m.group(2), m.group(2).upper()), m.group(1), m.group(3), m.group(4))
    m = re.match(r"bro(\d+) banned (\w+)$", reason)
    if m:
        return "Brother %s has the banned trait %s." % (m.group(1), display(m.group(2)))
    m = re.match(r"bro(\d+) missing (\w+)$", reason)
    if m:
        return "Brother %s does not have the required trait %s." % (m.group(1), display(m.group(2)))
    m = re.match(r"bro(\d+) no_good_trait$", reason)
    if m:
        return "Brother %s has none of the required traits." % m.group(1)
    m = re.match(r"no bro(\d+) in this origin's roster$", reason)
    if m:
        return "This origin has no brother %s." % m.group(1)
    # the map conditions (mapgen.failure): "Ports: 1, needs 4", "Southern ports: ...", "Northern ports: ...", and
    # "City states / Strongholds / Villages / Towns / Cities: n, needs m"
    m = re.match(r"([A-Z][A-Za-z ]*): (\d+), needs (\d+)$", reason)
    if m:
        return "%s: the map has %s. The minimum is %s." % (m.group(1), m.group(2), m.group(3))
    if reason.startswith(MAP_NOT_BUILT):        # a checked seed whose map run failed; the reason is the engine's
        return "The map could not be built: %s" % reason[len(MAP_NOT_BUILT):][:200]
    return reason


def sanitize_trait(name: str) -> str:
    """A typed trait name as a trait ID ([a-z0-9_]): 'Iron Lungs' -> 'iron_lungs'. An ID of Legends 19 gives the one of
    today (bbseed/legends_ids.py)."""
    s = name.strip().lower()
    s = re.sub(r"[\s\-]+", "_", s)
    s = re.sub(r"[^a-z0-9_]", "", s)
    return legends_ids.trait(s.strip("_"))


def id_to_display(trait_id: str) -> str:
    """Fallback display name for a trait ID without a known name: strips `legend_` and
    title-cases the rest. 'legend_steady_hands' -> 'Steady Hands'."""
    s = trait_id
    if s.startswith("legend_"):
        s = s[len("legend_"):]
    return s.replace("_", " ").title() if s else trait_id


def roster_lines(roster) -> list:
    """One compact line per recruit for the result list."""
    out = []
    for i, bro in enumerate(roster, 1):
        stars = " ".join("%s%d" % (k, v) for k, v in bro["stars"].items() if v) or "no stars"
        out.append("%2d. %s (%s)  [%s]  %s" % (
            i, bro["name"], bro["background_name"].replace("Background: ", ""), stars,
            ", ".join(bro["trait_names"]) or "no traits"))
    return out
