"""Legends 20 on the game's real scripts: rosters, roll ranges, stars and one map. The game folder is the one of the
fixture `legends20_folder` (conftest.py); skipped without Legends 20 there. These rosters and maps were NOT compared with
the running game yet: the tests hold what must be true of any right answer (the same seed gives the same brothers, a rolled
stat lies in its range, the map's own start gives the brothers that a roster gives)."""
import pytest

from conftest import boot_in

pytestmark = pytest.mark.xdist_group("labs20")
NOT_ORIGINS = {"tutorial_scenario", "random_scenario", "deserters_scenario"}      # Deserters needs a map
STAT_ROLL_ORIGINS = ("trader_scenario", "militia_scenario", "legends_rangers_scenario", "legends_risen_legion_scenario")


@pytest.fixture(scope="module")
def watched_lab(legends20_folder):
    """A second Legends 20 lab, which records the stat rolls and the stars (both wrap game classes for good)."""
    from bbseed.lab import big_stack
    from bbseed.talents import TalentWatch
    lab = boot_in(legends20_folder)
    lab.watch_rolls()
    lab.stars = big_stack(lambda: TalentWatch(lab.lab))
    return lab


def _gender(lab, percent, difference):
    lab.set_mod_setting("mod_legends", "FemaleGenderPercent", percent)
    lab.set_mod_setting("mod_legends", "GenderStatDifference", difference)


@pytest.mark.core
@pytest.mark.slow
def test_every_origin_gives_the_same_brothers_on_a_new_and_on_a_used_world(legends20_lab):
    from bbreroll import offline_origins as O
    from bbseed import legends_ids
    counts = {legends_ids.scenario(script): O.COUNTS[name] for name, script in O.SCENARIO.items()}
    scripts = [script for script, _id, _title in legends20_lab.origins() if script not in NOT_ORIGINS]
    assert len(scripts) == 33
    for script in scripts:
        used = legends20_lab.roster("1234567890", script, fresh=False)
        assert used == legends20_lab.roster("1234567890", script), script
        wanted = counts.get(script)
        assert 4 <= len(used) <= 6 if wanted is None else len(used) == wanted, script
    assert used != legends20_lab.roster("1234567891", script, fresh=False), "another seed gives other brothers"


@pytest.mark.dirty
@pytest.mark.slow
def test_a_mod_option_of_the_other_legends_says_what_to_do(legends20_lab):
    """The player can update Legends while BB Reroll is open: its window then still has the options of the old version."""
    from bbseed.lab import LabError
    with pytest.raises(LabError, match="mod_legends:GenderEquality.*If you changed the mods, start BB Reroll again"):
        legends20_lab.set_mod_setting("mod_legends", "GenderEquality", "Enabled")


@pytest.mark.edge
def test_the_noble_origin_needs_no_function_that_legends_will_remove(legends20_lab):
    """The lab puts the tabards on the Noble origin's brothers itself (they add resolve). Legends 20 says that the
    function it took for that, Const.World.Common.pickLegendArmor, will be removed."""
    from bbseed.sq import runtime as R
    common = R.get(R.get(R.get(legends20_lab.lab.eng.root, "Const"), "World"), "Common")
    brothers = legends20_lab.roster("1234567890", "legends_noble_scenario", fresh=False)
    old = common.d["pickLegendArmor"]
    common.d["pickLegendArmor"] = None
    try:
        assert legends20_lab.roster("1234567890", "legends_noble_scenario", fresh=False) == brothers
    finally:
        common.d["pickLegendArmor"] = old


@pytest.mark.core
@pytest.mark.slow
def test_recording_the_rolls_and_the_stars_changes_no_brother(legends20_lab, watched_lab):
    _gender(watched_lab, 25, "Enabled")
    for origin in STAT_ROLL_ORIGINS:
        watched = watched_lab.roster("4000007919", origin)
        assert [{k: v for k, v in bro.items() if k != "rolls"} for bro in watched] == \
            legends20_lab.roster("4000007919", origin), origin


@pytest.mark.core
@pytest.mark.slow
@pytest.mark.parametrize("difference", ["Enabled", "Disabled (Cosmetic)"])
def test_the_stat_rolls_of_women_lie_in_their_ranges(watched_lab, difference):
    _gender(watched_lab, 100, difference)
    hitpoints = []
    for origin in STAT_ROLL_ORIGINS:
        for bro in watched_lab.roster("1234567890", origin, fresh=False):
            for stat, r in bro["rolls"].items():
                assert r["lo"] <= r["value"] <= r["hi"], (origin, bro["background"], stat, r)
            hitpoints.append(bro["rolls"]["hp"]["lo"])
    _gender(watched_lab, 0, difference)
    men = [bro["rolls"]["hp"]["lo"] for origin in STAT_ROLL_ORIGINS
           for bro in watched_lab.roster("1234567890", origin, fresh=False)]
    # Legends 20: women have 10 hitpoints less and 10 fatigue more, unless the option says that it is cosmetic
    assert (min(hitpoints) < min(men)) == (difference == "Enabled")


@pytest.mark.core
def test_a_trait_text_is_found_by_the_id_that_a_brother_has(legends20_lab):
    from bbseed import traits
    from bbseed.lab import big_stack
    texts = big_stack(lambda: traits.tooltips(legends20_lab.lab))
    gladiators = legends20_lab.roster("1234567890", "gladiators_scenario", fresh=False)
    assert "glorious" in {t for bro in gladiators for t in bro["traits"]}
    for bro in gladiators:          # every recruit has the training trait, so the stand-in recruit takes no second one: no text
        assert set(bro["traits"]) - {"legend_intensive_training"} <= set(texts), bro["traits"]
    assert [tid for tid, text in texts.items() if text["name"].startswith("Glorious")] == ["glorious"]


def _roll_stars(lab, seed, origin):
    """(roster, [(rolled, fixed, can_roll)], [background choices]) per brother, see talents.TalentWatch.roll."""
    from bbseed.lab import big_stack
    return big_stack(lambda: lab.stars.roll(seed, origin))


@pytest.mark.core
@pytest.mark.slow
def test_the_stars_and_backgrounds_an_origin_can_give(watched_lab):
    _gender(watched_lab, 25, "Enabled")
    company, _split, _choices = _roll_stars(watched_lab, "1234567890", "early_access_scenario")
    assert [{stat: n for stat, n in bro["stars"].items() if n} for bro in company] == [
        {"hp": 2, "fat": 1, "res": 1}, {"res": 1, "msk": 2, "mdf": 1}, {"init": 1, "rsk": 2, "rdf": 1}]
    trio, split, choices = _roll_stars(watched_lab, "1234567890", "legends_random_3_scenario")
    for bro, (rolled, fixed, can_roll), pool in zip(trio, split, choices, strict=True):
        assert bro["background"] in pool and "background.legend_adventurous_noble_ranged" in pool
        assert "background.legend_donkey" not in pool, "Legends 20 took the donkey out of the lists"
        assert set(rolled) <= can_roll and {**rolled, **fixed} == {stat: n for stat, n in bro["stars"].items() if n}
    assert any(rolled for rolled, _fixed, _can_roll in split)
    assert watched_lab.stars.names["background.hedge_knight"] == "Hedge Knight"


@pytest.mark.edge
@pytest.mark.slow
def test_the_risen_legion_has_no_stars_and_a_forced_roll_keeps_the_rules_for_skeletons(watched_lab):
    from bbseed import talents
    from bbseed.lab import big_stack
    _gender(watched_lab, 25, "Enabled")
    for seed in ("1234567890", "4000007919"):
        legion, _split, _choices = _roll_stars(watched_lab, seed, "legends_risen_legion_scenario")
        assert len(legion) == 8 and not any(any(bro["stars"].values()) for bro in legion), \
            "Legends 20 made its legion backgrounds Untalented"

    force = "foreach (bro in ::World.getPlayerRoster().getAll()) bro.fillTalentValues(3, true);"
    probe = watched_lab.eng.vm.compile(force + talents._TAKE, "force_talents")
    _roster, taken = watched_lab.roster("1234567890", "legends_risen_legion_scenario", fresh=False, probe=probe)
    index = watched_lab.attr_index
    for calls, _pick in taken:
        last = list(calls[-1])
        stars = {stat: last[1][i] for stat, i in index.items()}
        _rolled, _fixed, can_roll = big_stack(lambda: talents.analyse([last], stars, index))
        assert can_roll == {"init", "msk", "rsk", "mdf", "rdf"}


@pytest.mark.core
@pytest.mark.slow
def test_a_whole_campaign_start_gives_the_brothers_that_a_roster_gives(legends20_lab):
    from bbseed.mapgen import unexplained_stubs
    # Noble: its onSpawnPlayer gives every recruit a tabard, which roster() repeats without a map
    out = legends20_lab.world_map("1234567890", "legends_noble_scenario", stop_at="spawn", trade=True)
    assert out["roster"] == legends20_lab.roster("1234567890", "legends_noble_scenario")
    assert unexplained_stubs(out["stub_uses"]) == {}
    assert out["map"]["start"] and len(out["map"]["towns"]) >= 19 and "trade_error" not in out
