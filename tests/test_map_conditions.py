"""Map conditions (bbseed/mapgen.py: counts, failure; bbreroll/map_conditions.py: labels, limits, problems,
map_line) on hand-made map summaries: no game needed. In a summary, high y is north (the measured layout)."""
import pytest

from bbreroll import map_conditions as M
from bbseed import legends_options, mapgen

L19, L20 = "19.4.22", "20.0.9"           # the limits differ
ZERO_TOWNS = {"city_state": 0, "military": 0, "size1": 0, "size2": 0, "size3": 0}


def town(x, y, port=False, southern=False, military=False, size=1):
    return {"name": "Town %d %d" % (x, y), "script": "city_state" if southern else "legends_fishing_village",
            "size": size, "x": x, "y": y, "southern": southern, "military": military, "port": port, "faction": None}


def summary(size=(10, 10), towns=()):
    w, h = size
    return {"size": [w, h], "layout": "even-q-up", "terrain": "L" * (w * h), "towns": list(towns), "attempts": 1}


# the brief's map, turned so that its northern port is at the north edge (y = 9) and the southern one at the south
# edge (y = 0): high y is north
S = summary(size=(10, 10), towns=[town(1, 9, port=True), town(2, 0, port=True, southern=True, size=3), town(5, 5)])


@pytest.mark.core
def test_counts_ports_north_and_south():
    assert mapgen.counts(S, north_band=20) == {"ports": 2, "ports_south": 1, "ports_north": 1,
                                               "towns": dict(ZERO_TOWNS, city_state=1, size1=2)}


@pytest.mark.edge
def test_a_southern_port_in_the_north_band_is_a_southern_port_only():
    # Ruling C: northern ports are the ports in the band that are not southern
    s = summary(towns=[town(3, 9, port=True, southern=True, size=3)])
    assert mapgen.counts(s, north_band=50) == {"ports": 1, "ports_south": 1, "ports_north": 0,
                                               "towns": dict(ZERO_TOWNS, city_state=1)}


@pytest.mark.core
def test_town_types_split_the_towns():
    """Every town has exactly one type: southern -> city state, else military -> stronghold (any size),
    else its size (village, town, city)."""
    towns = [town(0, 0, southern=True, size=3), town(1, 0, military=True, size=1), town(2, 0, military=True, size=3),
             town(3, 0, size=1), town(4, 0, size=2), town(5, 0, size=2), town(6, 0, size=3)]
    got = mapgen.counts(summary(towns=towns), north_band=33)["towns"]
    assert got == {"city_state": 1, "military": 2, "size1": 1, "size2": 2, "size3": 1}
    assert list(got) == list(mapgen.TOWN_TYPE_KEYS)
    assert sum(got.values()) == len(towns)


def _band_rows(height, band):
    """The rows y of a `height`-row map that the north band holds, found with one port per row."""
    s = summary(size=(1, height), towns=[town(0, y, port=True) for y in range(height)])
    n = mapgen.counts(s, north_band=band)["ports_north"]
    rows = [y for y in range(height) if mapgen.in_north_band(y, height, band)]
    assert len(rows) == n
    return rows


@pytest.mark.core
@pytest.mark.parametrize("band, first", [(1, 169), (20, 136), (33, 114), (50, 85), (99, 2)])
def test_the_north_band_is_the_top_rows_rounded_down(band, first):
    """A band of P % holds the rows y with 100 * (height - y) <= P * height: the top floor(height * P / 100) rows
    (y = height - 1 is the north edge). 170 rows (Legends): 1 % = 1 row, 20 % = 34, 33 % = 56, 50 % = 85,
    99 % = 168."""
    assert _band_rows(170, band) == list(range(first, 170))


@pytest.mark.edge
def test_the_north_band_on_a_small_map():
    assert _band_rows(10, 20) == [8, 9]
    assert _band_rows(10, 25) == [8, 9]          # 2.5 rows: rounded down
    assert _band_rows(10, 5) == []               # half a row: no row
    assert _band_rows(10, 0) == [] and _band_rows(10, 100) == list(range(10))


@pytest.mark.dirty
def test_counts_rejects_a_band_outside_0_to_100():
    for band in (-1, 101):
        with pytest.raises(ValueError):
            mapgen.counts(S, north_band=band)


@pytest.mark.core
def test_failure_names_the_first_unmet_condition():
    assert mapgen.failure(S, {"ports": 3}) == "Ports: 2, needs 3"
    assert mapgen.failure(S, {"ports": 2, "ports_south": 1}) is None
    assert mapgen.failure(S, {"ports_south": 2}) == "Southern ports: 1, needs 2"
    assert mapgen.failure(S, {"ports_north": 2, "north_band": 20}) == "Northern ports: 1, needs 2"
    assert mapgen.failure(S, {"towns": {"city_state": 2}}) == "City states: 1, needs 2"
    assert mapgen.failure(S, {"towns": {"military": 1}}) == "Strongholds: 0, needs 1"
    # the order: ports, southern ports, northern ports, then the town types in TOWN_TYPE_KEYS order
    assert mapgen.failure(S, {"ports": 3, "ports_south": 2, "towns": {"size3": 9}}) == "Ports: 2, needs 3"
    assert mapgen.failure(S, {"towns": {"size3": 9, "size1": 3}}) == "Villages: 2, needs 3"


@pytest.mark.edge
def test_zero_or_missing_is_no_condition():
    assert mapgen.failure(S, {}) is None and mapgen.failure(S, None) is None
    assert mapgen.failure(S, {"ports": 0, "ports_south": 0, "ports_north": 0, "towns": {"size3": 0}}) is None


@pytest.mark.core
def test_failure_uses_the_default_north_band():
    s = summary(towns=[town(4, 6, port=True)])          # in a 50 % band (rows 5-9), not in 33 % (rows 7-9)
    assert mapgen.DEFAULT_NORTH_BAND == 33
    assert mapgen.failure(s, {"ports_north": 1}) == "Northern ports: 0, needs 1"
    assert mapgen.failure(s, {"ports_north": 1, "north_band": None}) == "Northern ports: 0, needs 1"
    assert mapgen.failure(s, {"ports_north": 1, "north_band": 50}) is None


@pytest.mark.dirty
def test_failure_reads_the_band_only_for_northern_ports():
    """Carried from Task 8's review: problems() ignores the band without a northern-port condition, so failure()
    must too (a worker would otherwise stop on a band the pre-search check let through)."""
    assert mapgen.failure(S, {"ports": 1, "north_band": 150}) is None
    assert mapgen.failure(S, {"ports": 3, "north_band": -5}) == "Ports: 2, needs 3"
    assert mapgen.failure(S, {"towns": {"city_state": 1}, "north_band": 0}) is None
    with pytest.raises(ValueError):
        mapgen.failure(S, {"ports_north": 1, "north_band": 150})


@pytest.mark.dirty
def test_failure_rejects_an_unknown_town_type():
    with pytest.raises(ValueError):
        mapgen.failure(S, {"towns": {"castle": 1}})


@pytest.mark.core
def test_town_type_labels():
    assert list(M.TOWN_TYPES) == list(mapgen.TOWN_TYPE_KEYS) == ["city_state", "military", "size1", "size2", "size3"]
    assert M.TOWN_TYPES == {"city_state": "City states", "military": "Strongholds", "size1": "Villages",
                            "size2": "Towns", "size3": "Cities"}
    assert M.counts is mapgen.counts and M.failure is mapgen.failure


@pytest.mark.core
def test_limits_at_the_default_map_options():
    defaults = legends_options.defaults(legends_options.map_options(L19))
    assert M.limits(None, legends=L19) == M.limits({}, legends=L19) == M.limits(defaults, legends=L19) == {
        "ports": 23, "ports_south": 3, "ports_north": 20,
        "towns": {"city_state": 3, "military": 6, "size1": 9, "size2": 9, "size3": 10}}


@pytest.mark.core
def test_limits_at_settlements_27():
    assert M.limits({"Settlements": 27}, legends=L19) == {
        "ports": 32, "ports_south": 3, "ports_north": 29,
        "towns": {"city_state": 3, "military": 9, "size1": 15, "size2": 15, "size3": 16}}


@pytest.mark.core
def test_the_most_towns_per_settlements_value():
    """The placement calls of Legends' buildSettlements for Settlements 19..27, as counted in map-search Task 5: the
    port limit is the town count (every list can make a port), southern + northern ports are all of them."""
    most = [M.limits({"Settlements": s}, legends=L19) for s in range(19, 28)]
    assert [m["ports"] for m in most] == [23, 23, 26, 26, 27, 28, 29, 30, 32]
    assert all(m["ports_south"] + m["ports_north"] == m["ports"] for m in most)
    # the size limits share the random calls: their sum is more than the town count
    assert all(sum(m["towns"].values()) > m["ports"] for m in most)


@pytest.mark.core
def test_only_settlements_changes_the_limits_of_legends_19():
    others = {"LandRatio": 70, "Water": 28, "Snowline": 75, "Factions": 6, "StackCitadels": True,
              "AllTradeLocations": True}
    assert M.limits(others, legends=L19) == M.limits(None, legends=L19)
    assert M.limits(dict(others, Settlements="24"), legends=L19) == M.limits({"Settlements": 24}, legends=L19)


@pytest.mark.core
def test_limits_on_legends_20():
    """Legends 20 gives each list the whole part of its share of Settlements (the strongholds at least one per faction)
    and draws who gets the rest, one each at most: 19 towns and 3 city states at the defaults, one less than Legends 19."""
    assert M.limits(None, legends=L20) == M.limits(None) == {
        "ports": 22, "ports_south": 3, "ports_north": 19,
        "towns": {"city_state": 3, "military": 6, "size1": 9, "size2": 9, "size3": 10}}
    assert M.limits({"Settlements": 27, "Factions": 6}, legends=L20) == {
        "ports": 30, "ports_south": 3, "ports_north": 27,
        "towns": {"city_state": 3, "military": 9, "size1": 14, "size2": 14, "size3": 15}}
    assert [M.limits({"Settlements": s}, legends=L20)["ports"] for s in range(19, 28)] == list(range(22, 31))


@pytest.mark.edge
def test_the_factions_take_strongholds_from_the_villages_on_legends_20():
    """19 settlements and 6 factions: 6 strongholds, so one draw less for the villages."""
    six = M.limits({"Factions": 6}, legends=L20)
    assert six["towns"] == {"city_state": 3, "military": 6, "size1": 8, "size2": 8, "size3": 9}
    assert six["ports"] == 22


@pytest.mark.edge
def test_strongholds_and_villages_share_the_settlements_on_legends_20():
    """At the defaults 6 strongholds leave 13 places for villages, towns and cities: 9 villages need 14."""
    joint = "Strongholds, Villages, Towns and Cities: a map cannot have all of these together with these Map Options."
    assert M.problems({"towns": {"military": 6, "size1": 9}}, legends=L20) == [joint]
    assert M.problems({"towns": {"military": 5, "size1": 9}}, legends=L20) == []
    assert M.problems({"towns": {"military": 6, "size1": 8}}, legends=L20) == []
    assert M.problems({"towns": {"military": 6, "size1": 9}}, legends=L19) == []
    civil = "Villages, Towns and Cities: a map cannot have all of these together with these Map Options."
    assert M.problems({"towns": {"size1": 9, "size3": 10}}, legends=L20) == [civil]


@pytest.mark.dirty
def test_limits_rejects_bad_map_options():
    for bad in ({"Settlements": 18}, {"Settlements": 28}, {"Settlements": "many"},
                {"Factions": 7}, {"mod_legends:Settlements": 24}):     # the lab's key form is not a Map Options key here
        with pytest.raises(ValueError):
            M.limits(bad)


@pytest.mark.edge
def test_vanilla_limits():
    """Vanilla's limits are its settlement lists' Amounts (VANILLA_LISTS, checked against the base game by
    test_mapgen_game.test_vanilla_lists_match_the_game): 7 villages, 3 towns, 3 cities, 6 strongholds and 3 city
    states, so 22 towns, every one of them a possible port, and the 3 city states the southern ones. No Map Option
    changes them."""
    want = {"ports": 22, "ports_south": 3, "ports_north": 19,
            "towns": {"city_state": 3, "military": 6, "size1": 7, "size2": 3, "size3": 3}}
    assert M.limits(vanilla=True) == M.limits(None, vanilla=True) == want
    assert M.limits({"Settlements": 27}, vanilla=True) == want
    assert M.limits(vanilla=False) == M.limits(None)          # the newest Legends' limits are the default


@pytest.mark.core
def test_problems():
    assert M.problems({"ports": 2, "ports_south": 2, "ports_north": 1})      # north + south > total
    assert M.problems({"ports_north": 1, "north_band": 0}) and M.problems({"ports_north": 1, "north_band": 100})
    assert M.problems({"ports": M.limits(None)["ports"] + 1})
    assert M.problems({"ports": 23}, legends=L20) and M.problems({"ports": 23}, legends=L19) == []
    assert M.problems({"ports": 3, "north_band": 33}) == []


@pytest.mark.core
def test_problem_texts():
    assert M.problems({"ports": 24}, legends=L19) == [
        "Ports: a map has a maximum of 23 with these Map Options. Your condition is 24."]
    assert M.problems({"ports": 2, "ports_south": 2, "ports_north": 1}) == [
        "Ports: southern and northern ports are also ports. Set ports to 3 or more. Your condition is 2."]
    assert M.problems({"ports_north": 1, "north_band": 0}) == [
        "North band: set a value from 1 to 99 for northern ports. Your value is 0."]
    assert M.problems({"towns": {"city_state": 4}}) == [
        "City states: a map has a maximum of 3 with these Map Options. Your condition is 4."]
    assert M.problems({}, {"Settlements": 30}) == ["Settlements: set a value from 19 to 27. Your value is 30."]
    assert M.problems({}, {"Factions": 1}) == ["Factions: set a value from 2 to 6. Your value is 1."]


@pytest.mark.edge
def test_the_limits_follow_the_map_options():
    for legends in (L19, L20):
        def problems(criteria, options=None):
            return M.problems(criteria, options, legends=legends)
        assert problems({"ports": 24}) and problems({"ports": 24}, {"Settlements": 27}) == []
        assert problems({"ports_north": 21}) and problems({"ports_north": 21}, {"Settlements": 21}) == []
        assert problems({"towns": {"military": 7}}) and problems({"towns": {"military": 7}}, {"Settlements": 21}) == []


@pytest.mark.edge
def test_no_problem_without_conditions():
    assert M.problems(None) == [] and M.problems({}) == []
    assert M.problems({"north_band": 0}) == []          # the band matters only for northern ports
    assert M.problems({"ports_north": 1}) == []         # the default band (33)
    assert M.problems({"ports": 0, "towns": {"size1": 0}}) == []


@pytest.mark.edge
def test_vanilla_problems_use_vanilla_limits():
    """Vanilla's maxima (VANILLA_LISTS): 22 towns in all, 3 city states, 6 strongholds, 7 / 3 / 3 villages / towns /
    cities. The Map Options are not read there, and no joint check runs (each list makes one town type)."""
    assert M.problems({"ports": 22}, vanilla=True) == []
    assert M.problems({"ports": 23}, vanilla=True) == [
        "Ports: a map of the base game has a maximum of 22. Your condition is 23."]
    assert M.problems({"towns": {"size1": 7}}, vanilla=True) == []
    assert M.problems({"towns": {"size1": 8}}, vanilla=True) == [
        "Villages: a map of the base game has a maximum of 7. Your condition is 8."]
    assert M.problems({"towns": {"military": 6}}, vanilla=True) == []
    assert M.problems({"towns": {"military": 7}}, vanilla=True) == [
        "Strongholds: a map of the base game has a maximum of 6. Your condition is 7."]
    assert M.problems({"towns": {"city_state": 3}}, vanilla=True) == []
    assert M.problems({"towns": {"city_state": 4}}, vanilla=True) == [
        "City states: a map of the base game has a maximum of 3. Your condition is 4."]
    assert M.problems({"towns": {"size1": 7, "size2": 3, "size3": 3}}, vanilla=True) == []
    assert M.problems({"ports": 3}, {"Settlements": 99}, vanilla=True) == [], "Vanilla has no Settlements"
    assert M.problems({"ports": 2, "ports_south": 2, "ports_north": 1}, vanilla=True) == [
        "Ports: southern and northern ports are also ports. Set ports to 3 or more. Your condition is 2."]
    assert M.problems({"ports_north": 1}, vanilla=True) == []
    assert M.problems({"ports_north": 1, "north_band": 0}, vanilla=True) == [
        "North band: set a value from 1 to 99 for northern ports. Your value is 0."]
    assert M.problems(None, vanilla=True) == [] and M.problems({}, vanilla=True) == []


@pytest.mark.edge
def test_villages_towns_and_cities_share_the_same_placements():
    """At Settlements 19 the village lists make 2 villages, 2 towns and 3 cities first, then 7 more of a random
    size: 9 villages or 10 cities can happen, but not both."""
    def problems(towns):
        return M.problems({"towns": towns}, legends=L19)
    assert problems({"size1": 9}) == [] and problems({"size3": 10}) == []
    assert problems({"size1": 4, "size2": 4, "size3": 6}) == []          # 2 + 2 + 3 more = 7
    joint = "Villages, Towns and Cities: a map cannot have all of these together with these Map Options."
    assert problems({"size1": 9, "size3": 10}) == [joint]
    assert problems({"size1": 4, "size2": 4, "size3": 7}) == [joint]     # 2 + 2 + 4 more = 8


@pytest.mark.core
def test_every_count_of_a_map_is_a_possible_condition():
    """What one map has is never an impossible condition."""
    s = summary(towns=[town(1, 9, port=True), town(2, 0, port=True, southern=True, size=3),
                       town(3, 3, military=True, size=3), town(4, 4, size=2)])
    c = mapgen.counts(s, north_band=33)
    criteria = {"ports": c["ports"], "ports_south": c["ports_south"], "ports_north": c["ports_north"],
                "north_band": 33, "towns": c["towns"]}
    assert M.problems(criteria) == []


@pytest.mark.core
def test_map_line():
    towns = ([town(i, 9, port=True) for i in range(3)] + [town(i, 0, port=True, southern=True, size=3) for i in range(2)]
             + [town(5, 5, port=True), town(6, 6, port=True), town(7, 0, southern=True, size=3), town(8, 4)])
    assert M.map_line(summary(towns=towns), north_band=33) == "Ports 7 (south 2, north 3) · 3 city states"
    one = summary(towns=[town(0, 0, port=True, southern=True, size=3)])
    assert M.map_line(one, north_band=33) == "Ports 1 (south 1, north 0) · 1 city state"
