"""Map conditions for the GUI: the labels, the most a map can have with the player's Map Options, the
conditions no seed can meet, and the seed post's map line. tkinter-free, unit-tested
(tests/test_map_conditions.py). The counting itself (`counts`, `failure`, TOWN_TYPE_KEYS) is in bbseed/mapgen.py,
because the search workers need it and bbseed never imports bbreroll; it is re-exported here.

Conditions ({"ports", "ports_south", "ports_north", "north_band", "towns": {key: n}}) are minimums; 0 or missing is
no condition. A port is the game's own settlement flag IsCoastal. Southern ports are ports that are southern towns
(the city states); northern ports are the other ports in the north band (the top `north_band` percent of the map's
rows, see mapgen.in_north_band).

limits() is the most the scripts can place, not what maps usually have. Legends 19 and 20 split the settlements
differently: `legends` is the version ("19.4.22"; None: the newest one). limits(vanilla=True) is Vanilla's: its settlement
lists have fixed Amounts (VANILLA_LISTS), and these are maxima: a list gives up after 3000 tries, so a map can have
fewer towns. No Map Option acts on them. CHECKPOINT V (bb_seedlab MODLOG, 2026-10-24) found 19-22 towns on each of 40
Vanilla maps: villages fell short on 18 of them, strongholds (6) and city states (3) were always complete.
The survey (bb_seedlab MODLOG "MAP SURVEY
(2026-10-19)"): 1,000 Legends 19.4.22 maps at the default Map Options, seeds 5000000000..5000000999; 997 finished
(3 runs raised in guaranteeAllBuildingsInSettlements). min / median / p90 / max:
  ports 0 / 4 / 5 / 7 (limit 23); southern ports 0 / 0 / 1 / 3 (limit 3)
  northern ports, band 20 %: 0 / 0 / 0 / 1; 33 %: 0 / 0 / 1 / 3; 50 %: 0 / 0 / 1 / 4
  city states 2 / 3 / 3 / 3; strongholds 6 on every map; villages 1 / 5 / 7 / 9; towns 1 / 4 / 5 / 8;
  cities 2 / 4 / 5 / 8; all towns 19 / 22 / 23 / 23
  maps with at least k ports: 1: 89.4 %, 2: 75.2 %, 3: 63.4 %, 4: 53.6 %, 5: 22.6 %, 6: 3.9 %, 7: 0.5 %
  at least 1 southern port: 39.1 % (2: 4.3 %); at least 1 northern port in the 33 % band: 22.2 % (2: 5.1 %)
No surveyed map was above its limit (also not 100 maps at Settlements 27).
"""
import math
from itertools import combinations

from bbseed import legends_options
from bbseed.mapgen import (DEFAULT_NORTH_BAND, PORT_KEYS, PORT_LABELS, TOWN_TYPE_KEYS, TOWN_TYPE_LABELS,  # noqa: F401
                           counts, failure)
from bbseed.sq.runtime import f32

TOWN_TYPES = TOWN_TYPE_LABELS

_OPTIONS = {option.key: option for option in legends_options.MAP_OPTIONS}

# Const.World.Settlements.LegendsWorldMaster of Legends 19.4.22 and 20.0.9 (mod_legends/!config/world.nut), in order:
# (town type of every town the list makes, Ratio, Sizes as (Size, Ratio, MinAmount)). The kind of each list comes
# from its Types (mod_legends/!!config/world_settlements.nut): Legends_villages_coast and Legends_villages are
# legends_village scripts (IsMilitary false), Legends_fortifications are legends_fort scripts (IsMilitary true),
# Legends_citystates is city_state (isSouthern). Game tests check this table against both games.
LEGENDS_LISTS = (
    ("civil", 0.20, ((1, 5, 1), (2, 3, 1), (3, 2, 1))),            # Legends_villages_coast
    ("civil", 0.50, ((1, 5, 1), (2, 3, 1), (3, 2, 2))),            # Legends_villages
    ("military", 0.30, ((1, 5, 1), (2, 3, 1), (3, 2, 2))),         # Legends_fortifications
    ("city_state", 0.0, ((3, 10, 3),)),                            # Legends_citystates
)

# Vanilla 1.5.2.3's Const.World.Settlements.Master (scripts/config/world_settlements.nut:799-836), in order: (town type
# key, Amount). Each list makes its Amount of towns of its type; there is no Ratio, no Sizes and no Map Option. The
# last row is pushed by the desert DLC (scripts/dlc/dlc_desert.nut:90), so Vanilla maps need every DLC (the program
# allows them only then, gamedata.all_dlc). The lists: Villages_small_coast, Villages_medium_coast, Villages_large_coast,
# Villages_small, Villages_medium, Villages_large, Fortifications_small, Fortifications_medium, Fortifications_large
# (the strongholds: *_fort scripts), CityStates. buildSettlements gives up on a list after 3000 tries in a row
# (worldmap_generator.nut:1775) and the map goes on with fewer towns, so an Amount is the most its list makes.
# A game test checks this table against the game's (tests/test_mapgen_game.py test_vanilla_lists_match_the_game).
VANILLA_LISTS = (
    ("size1", 1), ("size2", 1), ("size3", 1),                       # the coastal villages
    ("size1", 6), ("size2", 2), ("size3", 2),                       # the other villages
    ("military", 2), ("military", 2), ("military", 2),              # the strongholds, small / medium / large
    ("city_state", 3),                                              # the city states (desert DLC)
)


def _town_options(map_options):
    """({"Settlements": n, "Factions": n}, texts of the values the game does not allow): the Map Options the numbers of
    towns depend on, the default for a missing one. ValueError for a key that is not a Map Option (a programming error,
    e.g. the lab's "mod_legends:Settlements" form)."""
    opts = map_options or {}
    unknown = set(opts) - set(_OPTIONS)
    if unknown:
        raise ValueError("unknown Map Options %s (known: %s)" % (sorted(unknown), ", ".join(_OPTIONS)))
    values, bad = {}, []
    for option in (_OPTIONS["Settlements"], _OPTIONS["Factions"]):
        raw = opts.get(option.key, option.default)
        try:
            value = int(raw)
        except (TypeError, ValueError):
            value = None
        if value is not None and option.low <= value <= option.high:
            values[option.key] = value
        else:
            bad.append("%s: set a value from %d to %d. Your value is %s." % (option.label, option.low, option.high, raw))
    return values, bad


def _splits(town_options, legends):
    """Every way the scripts can split the settlements over LEGENDS_LISTS: [[number per list], ...]. A share is
    Settlements * Ratio (Squirrel floats are 32-bit, as here).

    Legends 19 (worldmap_generator.nut hook :388-436): one way, each share rounded up (:399).
    Legends 20 (:449-525): the whole part of each share, for the strongholds at least one per faction (:463). The
    settlements left over go to lists whose share has a rest, by a draw, one each at most (:473-492)."""
    settlements = town_options["Settlements"]
    shares = [f32(f32(settlements) * f32(ratio)) for _kind, ratio, _sizes in LEGENDS_LISTS]
    if legends_options.generation(legends) == 19:
        return [[math.ceil(share) for share in shares]]
    numbers = [max(town_options["Factions"], int(share)) if kind == "military" else int(share)
               for (kind, _ratio, _sizes), share in zip(LEGENDS_LISTS, shares)]
    with_rest = [i for i, share in enumerate(shares) if int(f32(f32(share - numbers[i]) * 10000)) > 0]
    left = min(max(0, settlements - sum(numbers)), len(with_rest))
    return [[n + (i in lucky) for i, n in enumerate(numbers)] for lucky in combinations(with_rest, left)]


def _placements(numbers):
    """The placement calls of buildSettlements for these numbers per list (_splits), the same in Legends 19 and 20:
    (kind, {size: MinAmount summed}, the random calls, the sizes a random call can pick) per list.

    Per list: one addSettlement per MinAmount of each size, each one num--; then `while (num > 0)` one more call per
    num, whose size is drawn: r = rand(1, 10) picks the first size whose running Ratio total reaches r (a size is never
    picked when the totals before it reach 10). addSettlement places at most one town per call (it gives up after
    3000 tries). Every list makes MinAmount towns first, so its calls are max(num, sum of MinAmount)."""
    out = []
    for (kind, _ratio, sizes), num in zip(LEGENDS_LISTS, numbers):
        mins = {}
        for size, _r, minimum in sizes:
            mins[size] = mins.get(size, 0) + minimum
        extra = max(0, num - sum(mins.values()))
        pickable, total = set(), 0
        for size, r, _m in sizes:
            if r > 0 and total < 10:
                pickable.add(size)
            total += r
        out.append((kind, mins, extra if pickable else 0, pickable))
    return out


def limits(map_options=None, vanilla=False, legends=None):
    """The most of each condition one map can have with these Map Options (None: Legends' defaults), in the shape of
    counts(): {"ports", "ports_south", "ports_north", "towns": {key: n}}. Only Settlements changes it, on Legends 20
    Factions too: the other options act on the terrain or after the towns, never on the number of placement calls.
    vanilla=True: Vanilla's limits, from VANILLA_LISTS (see above). Vanilla has no Map Option for its towns, so
    map_options is not read then.

    Per town type: the MinAmount calls of its lists plus all of their random calls (see _placements), in the split of
    the settlements that has the most of them. Ports: every list holds a type that can stand at the sea (the coastal
    fishing village and coast fort, the city state is IsFlexible), and the port flag comes from the tile's neighbours
    and the open sea (settlement.updateProperties), so the scripts give no tighter bound than the town count: ports <=
    all towns, southern ports <= city states, northern ports <= the towns that are not southern. Vanilla's bound is the
    same: every town may be a port."""
    if vanilla:
        towns = dict.fromkeys(TOWN_TYPE_KEYS, 0)
        for key, amount in VANILLA_LISTS:
            towns[key] += amount
        total = sum(amount for _key, amount in VANILLA_LISTS)
        return _with_ports(total, towns)
    town_options, bad = _town_options(map_options)
    if bad:
        raise ValueError(" ".join(bad))
    return _most([_placements(numbers) for numbers in _splits(town_options, legends)])


def _with_ports(total, towns):
    return {"ports": total, "ports_south": towns["city_state"], "ports_north": total - towns["city_state"],
            "towns": towns}


def _most(splits):
    """limits() from the _placements of every split."""
    most, most_total = dict.fromkeys(TOWN_TYPE_KEYS, 0), 0
    for placements in splits:
        towns = dict.fromkeys(TOWN_TYPE_KEYS, 0)
        total = 0             # not the sum of the size limits: a random call makes one town of ONE size
        for kind, mins, extra, pickable in placements:
            calls = sum(mins.values()) + extra
            total += calls
            if kind == "civil":
                for size, n in mins.items():
                    towns["size%d" % size] += n + (extra if size in pickable else 0)
            else:
                towns[kind] += calls
        most = {key: max(n, towns[key]) for key, n in most.items()}
        most_total = max(most_total, total)
    return _with_ports(most_total, most)


def _civil_fits(want, placements):
    """Can one map have at least want[size] villages / towns / cities (want: {1: n, 2: n, 3: n}) at the same time?
    The civil lists make their MinAmount towns of each size first; what is more must come from their random calls,
    each of which makes one town of one size. Hall's condition over every set of sizes: the towns missing in those
    sizes fit into the random calls of the lists that can pick one of them."""
    lists = [(mins, extra, pickable) for kind, mins, extra, pickable in placements if kind == "civil"]
    made = {}
    for mins, _e, _p in lists:
        for size, n in mins.items():
            made[size] = made.get(size, 0) + n
    missing = {size: max(0, n - made.get(size, 0)) for size, n in want.items()}
    sizes = [s for s, n in missing.items() if n]
    for mask in range(1, 1 << len(sizes)):
        group = {s for i, s in enumerate(sizes) if mask >> i & 1}
        room = sum(extra for _m, extra, pickable in lists if pickable & group)
        if sum(missing[s] for s in group) > room:
            return False
    return True


_TOGETHER = "%s: a map cannot have all of these together with these Map Options."


def _maximum(label, most, asked, vanilla):
    """The text of a condition above what one map can have. Vanilla has no Map Options to name."""
    if vanilla:
        return "%s: a map of the base game has a maximum of %d. Your condition is %d." % (label, most, asked)
    return "%s: a map has a maximum of %d with these Map Options. Your condition is %d." % (label, most, asked)


def problems(map_criteria, map_options=None, vanilla=False, legends=None):
    """Map conditions no seed can meet, as texts for the GUI's pre-search check; [] when the search can run.
    Legends: with these Map Options (None: Legends' defaults) on this version (as in limits). vanilla=True: the base
    game's maxima (limits(vanilla=True)); it has no Map Options, so none are read, and no joint check runs (each of its
    lists makes one town type)."""
    c = map_criteria or {}
    splits = []
    if vanilla:
        lim = limits(vanilla=True)
    else:
        town_options, bad = _town_options(map_options)
        if bad:
            return bad
        splits = [_placements(numbers) for numbers in _splits(town_options, legends)]
        lim = _most(splits)
    out = []
    want = {key: c.get(key) or 0 for key in PORT_KEYS}
    want_towns = {key: (c.get("towns") or {}).get(key) or 0 for key in TOWN_TYPE_KEYS}
    for key in PORT_KEYS:
        if want[key] > lim[key]:
            out.append(_maximum(PORT_LABELS[key], lim[key], want[key], vanilla))
    if want["ports"] and want["ports_south"] and want["ports_north"] \
            and want["ports_south"] + want["ports_north"] > want["ports"]:
        out.append("Ports: southern and northern ports are also ports. Set ports to %d or more. Your condition is %d."
                   % (want["ports_south"] + want["ports_north"], want["ports"]))
    if want["ports_north"]:
        band = c.get("north_band")
        band = DEFAULT_NORTH_BAND if band is None else band
        if not 1 <= band <= 99:
            out.append("North band: set a value from 1 to 99 for northern ports. Your value is %s." % (band,))
    over = False
    for key in TOWN_TYPE_KEYS:
        if want_towns[key] > lim["towns"][key]:
            over = True
            out.append(_maximum(TOWN_TYPES[key], lim["towns"][key], want_towns[key], vanilla))
    if vanilla or over:     # each Vanilla list makes one town type: the maxima hold together
        return out
    civil = {size: want_towns["size%d" % size] for size in (1, 2, 3)}
    fits = [placements for placements in splits if _civil_fits(civil, placements)]
    if not fits:
        out.append(_TOGETHER % "Villages, Towns and Cities")
    elif not any(_most([placements])["towns"]["military"] >= want_towns["military"] for placements in fits):
        out.append(_TOGETHER % "Strongholds, Villages, Towns and Cities")
    return out



def map_line(summary, north_band=DEFAULT_NORTH_BAND):
    """The seed post's map line, e.g. "Ports 7 (south 2, north 3) · 3 city states"."""
    c = counts(summary, north_band)
    states = c["towns"]["city_state"]
    return "Ports %d (south %d, north %d) · %d city state%s" % (
        c["ports"], c["ports_south"], c["ports_north"], states, "" if states == 1 else "s")
