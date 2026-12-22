"""bbreroll/mod_options.py: the Mod Options of Legends as fields of the window (the Map Options and the options that change
the brothers), for Legends 19 and 20. tkinter-free, no game needed."""
import json

import pytest

from bbreroll import mod_options as M
from bbseed import legends_options

MAP19, MAP20 = legends_options.map_options("19.4.22"), legends_options.map_options("20.0.9")
RECRUIT19, RECRUIT20 = legends_options.recruit_options("19.4.22"), legends_options.recruit_options("20.0.9")
DEFAULTS19 = {"LandRatio": "50", "Water": "38", "Snowline": "85", "Settlements": "19", "Factions": "3",
              "StackCitadels": "No", "AllTradeLocations": "No"}


def texts(options=MAP19, **changes):
    return {**M.default_texts(options), **{key: str(value) for key, value in changes.items()}}


# ------------------------------------------------------------------ the fields
@pytest.mark.core
def test_the_fields_start_with_the_defaults_in_the_order_of_the_games_page():
    assert M.default_texts(MAP19) == DEFAULTS19 and list(M.default_texts(MAP19)) == list(DEFAULTS19)
    assert M.default_texts(MAP20) == {"WaterLevel": "50", "Snowline": "85", "Settlements": "19", "Factions": "3",
                                      "StackCitadels": "No", "AllTradeLocations": "No"}
    assert M.default_texts(RECRUIT19) == {"GenderEquality": "Enabled"}
    assert M.default_texts(RECRUIT20) == {"FemaleGenderPercent": "25", "GenderStatDifference": "Enabled",
                                          "CommanderAvatarGender": "Random"}
    assert M.default_texts(()) == {}, "the base game has none"


@pytest.mark.core
def test_a_field_that_is_typed_names_its_range():
    assert [M.field_label(option) for option in MAP19] == [
        "Land Mass Ratio (45-70)", "Water (28-42)", "Snowline (75-95)", "Settlements (19-27)", "Factions (2-6)",
        "Decked Out Citadels", "All trade buildings available"]
    assert M.field_label(MAP20[0]) == "Water (45-65)"
    assert [M.field_label(option) for option in RECRUIT19 + RECRUIT20] == [
        "Battle Sisters", "Player Female Character %", "Gender Stat Difference", "Commander Avatar Gender"]


@pytest.mark.core
def test_an_option_with_few_values_is_a_menu():
    """Numbers are typed; the percent of women is a menu, because the slider of the game has steps of 5."""
    assert [M.menu_texts(option) for option in MAP20] == [None] * 4 + [["Yes", "No"]] * 2
    assert M.menu_texts(RECRUIT19[0]) == ["Disabled", "Enabled", "Enabled (Cosmetic)"]
    percent, stats, commander = [M.menu_texts(option) for option in RECRUIT20]
    assert percent == [str(n) for n in range(0, 101, 5)]
    assert stats == ["Enabled", "Disabled (Cosmetic)"] and commander == ["Random", "Male", "Female"]


# ------------------------------------------------------------------ the values for the search
@pytest.mark.core
def test_the_texts_become_numbers_booleans_and_texts():
    assert M.values(texts(LandRatio=" 61 ", StackCitadels="Yes"), MAP19) == (
        {"LandRatio": 61, "Water": 38, "Snowline": 85, "Settlements": 19, "Factions": 3, "StackCitadels": True,
         "AllTradeLocations": False}, [])
    assert M.values(texts(RECRUIT20, FemaleGenderPercent=0, CommanderAvatarGender="Male"), RECRUIT20) == (
        {"FemaleGenderPercent": 0, "GenderStatDifference": "Enabled", "CommanderAvatarGender": "Male"}, [])
    assert M.values(M.default_texts(MAP20), MAP20) == (legends_options.defaults(MAP20), [])


@pytest.mark.edge
def test_the_edges_of_the_ranges_are_allowed():
    for changes in (dict(LandRatio=45, Water=28, Snowline=75, Settlements=19, Factions=2),
                    dict(LandRatio=70, Water=42, Snowline=95, Settlements=27, Factions=6)):
        values, errors = M.values(texts(**changes), MAP19)
        assert errors == [] and {key: values[key] for key in changes} == changes
    assert M.values(texts(MAP20, WaterLevel=45), MAP20)[1] == [] == M.values(texts(MAP20, WaterLevel=65), MAP20)[1]


@pytest.mark.dirty
def test_a_value_outside_the_range_of_the_game_is_an_error():
    values, errors = M.values(texts(LandRatio=44, Water=43, Snowline="x", Settlements=28, Factions=""), MAP19)
    assert values is None
    assert errors == ["Land Mass Ratio must be a whole number from 45 to 70.",
                      "Water must be a whole number from 28 to 42.",
                      "Snowline must be a whole number from 75 to 95.",
                      "Settlements must be a whole number from 19 to 27.",
                      "Factions must be a whole number from 2 to 6."]
    assert M.values(texts(MAP20, WaterLevel=38), MAP20) == (None, ["Water must be a whole number from 45 to 65."])


@pytest.mark.dirty
def test_a_text_that_the_menu_does_not_have_is_an_error():
    assert M.values(texts(StackCitadels="maybe"), MAP19) == (None, ["Decked Out Citadels must be Yes or No."])
    assert M.values({"GenderEquality": "On"}, RECRUIT19) == (
        None, ["Battle Sisters must be Disabled, Enabled or Enabled (Cosmetic)."])
    assert M.values({}, RECRUIT20[1:2]) == (None, ["Gender Stat Difference must be Enabled or Disabled (Cosmetic)."])


@pytest.mark.edge
def test_the_base_game_has_no_options():
    assert M.values({"Settlements": "abc"}, ()) == ({}, []) and M.mod_settings({}) == {}


@pytest.mark.core
def test_the_search_gets_exactly_the_options_of_the_installed_legends():
    assert sorted(M.mod_settings(M.values(M.default_texts(MAP19), MAP19)[0])) == sorted(
        "mod_legends:" + key for key in DEFAULTS19)
    assert M.mod_settings({"WaterLevel": 55, "StackCitadels": True}) == {"mod_legends:WaterLevel": 55,
                                                                        "mod_legends:StackCitadels": True}
    # texts of options that this Legends does not have are not read: sending one would stop the search
    both = {**texts(MAP19), **texts(MAP20)}
    assert set(M.values(both, MAP20)[0]) == {option.key for option in MAP20}


# ------------------------------------------------------------------ the saved Mod Options (msu_settings.read_options)
@pytest.mark.core
def test_the_saved_mod_options_as_texts_in_the_games_order():
    read = {"AllTradeLocations": True, "StackCitadels": False, "Factions": 6, "Settlements": 27, "Snowline": 80,
            "Water": 33.5, "LandRatio": 61}
    out = M.saved_texts(read, MAP19)
    assert out == {"LandRatio": "61", "Water": "33.5", "Snowline": "80", "Settlements": "27", "Factions": "6",
                   "StackCitadels": "No", "AllTradeLocations": "Yes"} and list(out) == list(DEFAULTS19)
    assert M.saved_texts({"FemaleGenderPercent": 0, "CommanderAvatarGender": "Female"}, RECRUIT20) == {
        "FemaleGenderPercent": "0", "GenderStatDifference": "Enabled", "CommanderAvatarGender": "Female"}


@pytest.mark.edge
def test_an_option_the_file_does_not_have_has_its_default():
    assert M.saved_texts({"Settlements": 24}, MAP19) == texts(Settlements=24)
    assert M.saved_texts({}, MAP20) == M.default_texts(MAP20)


@pytest.mark.dirty
def test_no_saved_mod_options():
    assert M.saved_texts(None, MAP19) is None


# ------------------------------------------------------------------ the settings file
@pytest.mark.core
def test_the_texts_round_trip_through_the_settings_file():
    kept = {**texts(Settlements=24, StackCitadels="Yes"), **texts(RECRUIT20, FemaleGenderPercent=5)}
    data = json.loads(json.dumps({"map_options": kept}))
    for options in (MAP19, RECRUIT20):
        assert M.from_settings(data, "map_options", options) == {option.key: kept[option.key] for option in options}


@pytest.mark.dirty
def test_a_damaged_value_in_the_settings_file_has_its_default():
    data = {"map_options": {"Settlements": 22, "Water": {"a": 1}, "StackCitadels": "Maybe", "Snowline": True,
                            "Factions": "x7"},
            "recruit_options": {"GenderEquality": "On", "FemaleGenderPercent": None}}
    assert M.from_settings(data, "map_options", MAP19) == texts(Settlements=22, Factions="x7"), \
        "a number is kept as text, and so is what the player typed"
    assert M.from_settings(data, "recruit_options", RECRUIT19 + RECRUIT20) == M.default_texts(RECRUIT19 + RECRUIT20)
    for broken in ({}, {"map_options": 3}, {"map_options": None}, {"map_options": ["Water"]}):
        assert M.from_settings(broken, "map_options", MAP19) == DEFAULTS19


# ------------------------------------------------------------------ may start-up fill the fields?
@pytest.mark.core
def test_the_first_start_takes_the_saved_mod_options():
    assert M.may_fill(None, texts(), M.saved_texts({"Settlements": 24}, MAP19), MAP19)


@pytest.mark.core
def test_untouched_fields_follow_the_saved_mod_options():
    read = texts(Settlements=24)
    assert M.may_fill(read, read, texts(Settlements=25), MAP19)
    percent = texts(RECRUIT20, FemaleGenderPercent=40)
    assert M.may_fill(percent, percent, texts(RECRUIT20, FemaleGenderPercent=10), RECRUIT20)


@pytest.mark.core
def test_typed_values_stay():
    """The player's typed values stay when they differ from the values the program last read."""
    read = texts(Settlements=24)
    assert not M.may_fill(read, texts(Settlements=26), texts(Settlements=24), MAP19)
    # also values equal to the defaults: the last read decides
    assert not M.may_fill(read, texts(), texts(Settlements=24), MAP19)
    # and with no last read a value that is not the default was typed
    assert not M.may_fill(None, texts(Settlements=26), texts(Settlements=24), MAP19)


@pytest.mark.core
def test_an_update_from_legends_19_to_20_keeps_what_the_player_typed():
    """The last read has no Water of Legends 20: that field counts as untouched while it has its default."""
    read, saved = texts(Settlements=24), texts(MAP20, WaterLevel=55)
    assert M.may_fill(read, texts(MAP20, Settlements=24), saved, MAP20)
    assert not M.may_fill(read, texts(MAP20, Settlements=26), saved, MAP20)


@pytest.mark.edge
def test_a_typed_value_of_the_other_legends_does_not_count():
    """The fields of Legends 19 are not shown on Legends 20: what the player typed there must not keep the others."""
    current = {**texts(LandRatio=60), **texts(MAP20)}
    assert M.may_fill(texts(), current, texts(MAP20, WaterLevel=55), MAP20)


# ------------------------------------------------------------------ fields that are not as in the game
@pytest.mark.core
def test_the_line_names_each_saved_value_that_the_fields_do_not_have():
    saved = texts(RECRUIT20, FemaleGenderPercent=50, CommanderAvatarGender="Male")
    assert M.differ_line(texts(RECRUIT20), saved, RECRUIT20) == (
        "Your saved Mod Options are different: Player Female Character %: 50, Commander Avatar Gender: Male. "
        "Use the same values here. If not, the game gives different brothers.")
    assert M.differ_line(saved, saved, RECRUIT20) == ""


@pytest.mark.edge
def test_no_line_without_saved_values_and_without_options():
    assert M.differ_line(texts(RECRUIT20), None, RECRUIT20) == "", "nothing was read"
    assert M.differ_line({}, {}, ()) == "", "the base game has no Mod Options"


@pytest.mark.dirty
def test_nothing_to_fill_from():
    assert not M.may_fill(None, texts(), None, MAP19) and not M.may_fill(texts(), texts(), None, MAP19)
