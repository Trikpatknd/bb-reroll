"""bbreroll/old_settings.py: a settings file of an older BB Reroll in the names of today."""
import copy

import pytest

from bbreroll import old_settings as S

# what BB Reroll 4.5.2 wrote for a player of Legends 19
FILE_452 = {
    "v": 4, "setup": "Legends", "last_origin": "Noble", "battle_sisters": "Disabled",
    "display_overrides": {"legend_heavy": "Too heavy", "brave": "Bold"},
    "known_banned": ["fat", "legend_heavy", "legend_fear_dark", "my_mod_trait"],
    "known_required": ["legend_beastslayers", "legend_natural"],
    "criteria": {"stars_by_slot": {"*": {"msk": 2}}, "tiers_by_slot": {}, "banned": ["legend_heavy", "fat"],
                 "required": ["legend_natural"], "required_mode": "all",
                 "backgrounds_by_slot": {"3": ["background.legend_noble_2h"], "any": ["background.legend_noble_shield"]}},
}


@pytest.mark.core
def test_a_file_of_4_5_2_has_the_names_of_legends_20():
    before = copy.deepcopy(FILE_452)
    data = S.current(FILE_452)
    assert data["known_banned"] == ["fat", "legend_lumbering", "legend_nyctophobia", "my_mod_trait"]
    assert data["known_required"] == ["legend_natural_order", "legend_talented"]
    assert data["criteria"]["banned"] == ["legend_lumbering", "fat"] and data["criteria"]["required"] == ["legend_talented"]
    assert data["criteria"]["backgrounds_by_slot"] == {"3": ["background.legend_house_guard"],
                                                       "any": ["background.legend_foot_soldier"]}
    assert data["criteria"]["stars_by_slot"] == {"*": {"msk": 2}} and data["criteria"]["required_mode"] == "all"
    assert data["display_overrides"] == {"legend_lumbering": "Too heavy", "brave": "Bold"}
    assert data["recruit_options"] == {"GenderEquality": "Disabled"}, "the Battle sisters menu"
    assert data["last_origin"] == "Noble" and data["setup"] == "Legends" and data["v"] == 4
    assert FILE_452 == before, "the file's own data stays as it was"


@pytest.mark.core
def test_a_file_of_today_stays_as_it_is():
    data = S.current(FILE_452)
    assert S.current(data) == data
    newer = {"recruit_options": {"GenderEquality": "Enabled"}, "battle_sisters": "Disabled"}
    assert S.current(newer) == {"recruit_options": {"GenderEquality": "Enabled"}}
    assert S.current({}) == {}


@pytest.mark.edge
def test_no_trait_stands_twice():
    """A player who had added the new id by hand has both."""
    data = S.current({"known_banned": ["legend_lumbering", "legend_heavy", "fat", "fat"],
                      "display_overrides": {"legend_heavy": "Old", "legend_lumbering": "New"}})
    assert data["known_banned"] == ["legend_lumbering", "fat"]
    assert data["display_overrides"] == {"legend_lumbering": "New"}


@pytest.mark.dirty
def test_damaged_values_stay_for_the_window_to_ignore():
    damaged = {"known_banned": "legend_heavy", "known_required": [1, None, "legend_heavy"], "display_overrides": ["x"],
               "battle_sisters": 7, "criteria": {"banned": None, "required": {"a": 1}, "backgrounds_by_slot": {"1": "x", "2": [3]}}}
    data = S.current(damaged)
    assert data["known_banned"] == "legend_heavy" and data["known_required"] == [1, None, "legend_lumbering"]
    assert data["display_overrides"] == ["x"] and "recruit_options" not in data
    assert data["criteria"] == {"banned": None, "required": {"a": 1}, "backgrounds_by_slot": {"1": "x", "2": [3]}}
    assert S.current({"criteria": "x"}) == {"criteria": "x"}
    assert S.current({"criteria": {"backgrounds_by_slot": [1]}}) == {"criteria": {"backgrounds_by_slot": [1]}}
