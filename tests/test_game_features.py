"""Features read from the installed game (Legends 19.4.22 + MSU 1.9.0 + Modern Hooks 0.6.0 on
Battle Brothers 1.5.2.3). The read-only tests share the session's labs (conftest.py), the survey tests one lab per
setup of their own for this module: booting one takes ~15 s. Skipped when that game / those mods are not installed."""
import pytest

from bbseed import profiles

FOUND = profiles.installed_summary()
HAVE_GAME = FOUND is not None and FOUND["game_version"] == "1.5.2.3"
HAVE_LEGENDS = HAVE_GAME and any("mod_legends-19.4.22" in m for m in FOUND["mods"]) and any("1.9.0" in m for m in FOUND["mods"])

legends_only = pytest.mark.skipif(not HAVE_LEGENDS, reason="Battle Brothers 1.5.2.3 with Legends 19.4.22 + MSU 1.9.0 is not installed")
game_only = pytest.mark.skipif(not HAVE_GAME, reason="Battle Brothers 1.5.2.3 is not installed")


def _in_lab(lab, fn):
    from bbseed.lab import big_stack
    return big_stack(lambda: fn(lab))


@pytest.fixture
def legends(legends_lab):
    """The session's shared Legends lab (conftest.py), the Lab itself: these tests only read it."""
    return legends_lab.lab


@pytest.fixture
def vanilla(vanilla_lab):
    """The session's shared Vanilla lab (conftest.py), the Lab itself: these tests only read it."""
    return vanilla_lab.lab


# The survey tests wrap the player class for good (talents.TalentWatch: every later roster would also fill its logs), so
# they get labs of their own for this module and leave the shared ones as they were.
@pytest.fixture(scope="module")
def survey_legends():
    from bbseed.lab import Lab, big_stack
    return big_stack(lambda: Lab("legends"))


@pytest.fixture(scope="module")
def survey_vanilla():
    from bbseed.lab import Lab, big_stack
    return big_stack(lambda: Lab("vanilla"))


@pytest.mark.core
@legends_only
def test_info_lists_the_installed_mod_zips_with_their_versions(legends):
    mods = _in_lab(legends, lambda lab: lab.info()["mods"])
    assert [(m["name"], m["version"]) for m in mods] == [
        ("Legends Mod", "19.4.22"), ("Legends assets", "19.4.3"),
        ("Modern Hooks", "0.6.0"), ("Modding Standards & Utilities (MSU)", "1.9.0")]


@pytest.mark.edge
@game_only
def test_the_unmodded_game_has_no_mods(vanilla):
    assert _in_lab(vanilla, lambda lab: lab.info()["mods"]) == []
    assert _in_lab(vanilla, lambda lab: lab.info()["dlc_complete"]) is True, "this install has every DLC"


@pytest.mark.core
@game_only
def test_this_install_has_all_dlc():
    from bbseed import gamedata
    assert gamedata.installed_dlc() == set(gamedata.DLC_FILES)
    assert gamedata.all_dlc() is True
    assert FOUND["dlc_complete"] is True


@pytest.mark.dirty
@game_only
def test_a_script_error_in_a_new_world_names_the_seed_and_leaves_the_lab_usable(vanilla, monkeypatch):
    from bbseed.lab import LabError
    from bbseed.sq.runtime import SqError

    def broken():
        raise SqError("the index 'getStash' does not exist")
    monkeypatch.setattr(vanilla.world, "build_state", broken)
    with pytest.raises(LabError, match="seed '1', origin 'early_access_scenario': the index 'getStash' does not exist"):
        _in_lab(vanilla, lambda lab: lab.roster("1", "early_access_scenario"))
    with pytest.raises(LabError, match="seed '1', Deserters with n=3: the index 'getStash' does not exist"):
        _in_lab(vanilla, lambda lab: lab.deserters_start("1", 3))
    monkeypatch.undo()
    used = _in_lab(vanilla, lambda lab: lab.roster("1", "early_access_scenario", fresh=False))
    assert used == _in_lab(vanilla, lambda lab: lab.roster("1", "early_access_scenario")), "no half-built world was used"


# ---------------------------------------------------------------- perk trees
@pytest.mark.core
@legends_only
def test_a_confirmed_roster_lists_each_recruits_perk_groups(legends):
    from bbseed.lab import describe, without_perks
    with_perks, plain = _in_lab(legends, lambda lab: (lab.roster_with_perks("1234567890", "trader_scenario"),
                                                      lab.roster("1234567890", "trader_scenario")))
    assert without_perks(with_perks) == plain, "reading the perk trees changes nothing in the roll"
    merchant = dict(with_perks[0]["perk_groups"])
    assert merchant["Profession"] == ["Caravaneering", "Barter"]
    assert "Light Armor" in merchant["Defense"] and len(merchant["Weapon"]) >= 4
    assert "Profession perk groups: Caravaneering, Barter" in describe(with_perks[0])


@pytest.mark.edge
@game_only
def test_the_unmodded_game_has_no_perk_groups(vanilla):
    roster = _in_lab(vanilla, lambda lab: lab.roster_with_perks("1234567890", "early_access_scenario"))
    assert all("perk_groups" not in b for b in roster)


# ---------------------------------------------------------------- stat rolls
def _rolls_unchanged_and_in_range(make_lab, origins):
    from bbseed.lab import Lab, big_stack

    def run():
        plain, watched = make_lab(), make_lab().watch_rolls()
        out = []
        for origin in origins:
            for seed in ("1234567890", "4000007919"):
                a = plain.roster(seed, origin, fresh=True)
                b = watched.roster(seed, origin, fresh=True)
                out.append((a, b))
        return out
    for plain, watched in big_stack(run):
        assert plain == [{k: v for k, v in bro.items() if k != "rolls"} for bro in watched], \
            "watching the rolls must not change the roll"
        for bro in watched:
            for stat, r in bro["rolls"].items():
                assert r["lo"] <= r["value"] <= r["hi"], (bro["background"], stat, r)


@pytest.mark.core
@pytest.mark.slow
@legends_only
def test_legends_rolls_are_recorded_inside_their_ranges_without_changing_rosters():
    from bbseed.lab import Lab
    _rolls_unchanged_and_in_range(lambda: Lab("legends"), ["trader_scenario", "militia_scenario",
                                                            "legends_rangers_scenario", "legend_risen_legion_scenario"])


@pytest.mark.core
@pytest.mark.slow
@game_only
def test_vanilla_rolls_are_recorded_inside_their_ranges_without_changing_rosters():
    from bbseed.lab import Lab
    _rolls_unchanged_and_in_range(lambda: Lab("vanilla"), ["early_access_scenario", "militia_scenario"])


# ---------------------------------------------------------------- which stars an origin can have
def _survey(lab, origin):
    from bbseed.talents import TalentWatch, survey

    def run(lab):
        watch = getattr(lab, "_test_watch", None) or TalentWatch(lab)
        lab._test_watch = watch
        return survey(watch, origin)
    return _in_lab(lab, run)


@pytest.mark.edge
@legends_only
def test_berserker_always_has_stars_in_four_stats(survey_legends):
    (slot,) = _survey(survey_legends, "legends_berserker_scenario")["slots"]
    assert slot["most"] == slot["least"] == 4 and slot["picks"] == 2
    assert slot["fixed"] == {"hp": 3, "msk": 3}
    assert all(top == 3 for top in slot["max"].values())


@pytest.mark.edge
@legends_only
def test_scaling_beggar_can_never_have_four_starred_stats_nor_hp_or_resolve_stars(survey_legends):
    # the user's case of 2026-10-15: 100,000 seeds searched for 4 starred stats, none found
    (slot,) = _survey(survey_legends, "legends_scaling_beggar_scenario")["slots"]
    assert slot["most"] == 3 and slot["fixed"] == {}
    assert slot["max"]["hp"] == 0 and slot["max"]["res"] == 0
    assert slot["rolled"] == ["fat", "init", "msk", "rsk", "mdf", "rdf"]


@pytest.mark.edge
@legends_only
@pytest.mark.slow
def test_inquisition_fixes_stars_after_the_roll(survey_legends):
    slots = _survey(survey_legends, "legends_inquisition_scenario")["slots"]
    assert [s["fixed"] for s in slots] == [{"hp": 3, "res": 3, "msk": 2}, {"res": 3, "rsk": 3},
                                           {"res": 3, "msk": 2, "mdf": 3}]
    assert slots[0]["most"] == 3 and slots[0]["rolled"] == []          # nothing rolled survives
    assert slots[1]["most"] == 3 and slots[1]["picks"] == 1            # one forced pick on top


@pytest.mark.edge
@legends_only
@pytest.mark.slow
def test_ranger_brother_two_gets_stars_from_his_background_and_the_origin(survey_legends):
    # the druid background fixes FAT 2 and rolls two more; then the origin writes MSK 2 and HP 2
    slots = _survey(survey_legends, "legends_rangers_scenario")["slots"]
    assert slots[1]["fixed"] == {"hp": 2, "fat": 2, "msk": 2}
    assert slots[1]["picks"] == 2 and slots[1]["most"] == 5


@pytest.mark.core
@legends_only
@pytest.mark.slow
def test_legends_a_new_company_has_fixed_stars_too(survey_legends):
    # the hand-written table had these as rolled; the game gives every seed the same stars
    slots = _survey(survey_legends, "early_access_scenario")["slots"]
    assert [s["fixed"] for s in slots] == [{"hp": 2, "fat": 1, "res": 1}, {"res": 1, "msk": 2, "mdf": 1},
                                           {"init": 1, "rsk": 2, "rdf": 1}]
    assert all(s["picks"] == 0 for s in slots)


@pytest.mark.core
@game_only
def test_vanilla_a_new_company_has_the_same_stars_on_every_seed(survey_vanilla):
    slots = _survey(survey_vanilla, "early_access_scenario")["slots"]
    assert [s["fixed"] for s in slots] == [{"hp": 2, "fat": 1, "res": 1}, {"res": 1, "msk": 2, "mdf": 1},
                                           {"init": 1, "rsk": 2, "rdf": 1}]
    assert all(s["rolled"] == [] for s in slots)


# ---------------------------------------------------------------- Deserters in the catalog (stage 2 C2 Task 4)
def _deserters_survey(lab):
    s = _survey(lab, "deserters_scenario")
    assert s["sizes"] == [3] and len(s["slots"]) == 3 and s["samples"] >= 12
    for slot in s["slots"]:
        assert list(slot["choices"]) == ["background.deserter"], "every brother is a Deserter"
    # the origin fixes every star (the same on every loop length), so brother stars are no condition for it
    assert [slot["fixed"] for slot in s["slots"]] == [{"hp": 1, "fat": 1, "msk": 2}, {"res": 1, "msk": 2, "mdf": 1},
                                                      {"init": 1, "rsk": 2, "rdf": 1}]
    assert all(slot["picks"] == 0 for slot in s["slots"])
    return s


@pytest.mark.core
@pytest.mark.slow
@legends_only
def test_legends_deserters_are_surveyed_with_the_start_loop_lengths(survey_legends):
    from bbseed.talents import DESERTERS_LOOPS, TalentWatch
    s = _deserters_survey(survey_legends)

    def same(lab):
        watch = lab._test_watch
        roster, _split, _pools = watch.roll("7100000000", "deserters_scenario", 21)
        return roster, lab.deserters_roster("7100000000", 21, fresh=False)
    roster, direct = _in_lab(survey_legends, same)
    assert [b["stars"] for b in roster] == [b["stars"] for b in direct]
    assert len(DESERTERS_LOOPS) == len(set(DESERTERS_LOOPS)) and DESERTERS_LOOPS[0] == 1


@pytest.mark.core
@pytest.mark.slow
@game_only
def test_vanilla_deserters_are_surveyed_with_the_start_loop_lengths(survey_vanilla):
    _deserters_survey(survey_vanilla)
