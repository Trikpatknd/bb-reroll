"""The Mod Options of Legends per version (bbseed/legends_options.py), and what the program reads about the installed
Legends without loading it: its version and the ids of its Mod Options (bbseed/profiles.py)."""
import zipfile

import pytest

from bbseed import legends_options as L
from bbseed import profiles

MAP_19 = ["LandRatio", "Water", "Snowline", "Settlements", "Factions", "StackCitadels", "AllTradeLocations"]
MAP_20 = ["WaterLevel", "Snowline", "Settlements", "Factions", "StackCitadels", "AllTradeLocations"]
RECRUIT_20 = ["FemaleGenderPercent", "GenderStatDifference", "CommanderAvatarGender"]


def keys(options):
    return [option.key for option in options]


@pytest.mark.core
def test_each_version_has_its_own_options():
    assert keys(L.map_options("19.4.22")) == MAP_19 and keys(L.recruit_options("19.4.22")) == ["GenderEquality"]
    assert keys(L.map_options("20.0.9")) == MAP_20 and keys(L.recruit_options("20.0.9")) == RECRUIT_20
    assert L.defaults(L.map_options("19.4.22")) == {
        "LandRatio": 50, "Water": 38, "Snowline": 85, "Settlements": 19, "Factions": 3, "StackCitadels": False,
        "AllTradeLocations": False}
    assert L.defaults(L.recruit_options("20.0.9")) == {
        "FemaleGenderPercent": 25, "GenderStatDifference": "Enabled", "CommanderAvatarGender": "Random"}


@pytest.mark.edge
@pytest.mark.parametrize("version, like", [
    ("19.3.41", 19), ("18.2", 19), ("v19.4.23", 19), ("20.0.0", 20), ("21.1.3", 20), (None, 20), ("", 20), ("beta", 20)])
def test_an_unknown_version_has_the_rules_of_the_nearest_known_one(version, like):
    assert L.generation(version) == like
    assert keys(L.map_options(version)) == {19: MAP_19, 20: MAP_20}[like]


@pytest.mark.edge
def test_the_registered_settings_decide_when_they_are_known():
    """A Legends newer than the table can drop an option: a search must not send an id the game does not have."""
    have = {"WaterLevel", "Settlements", "GenderStatDifference", "SomethingNew"}
    assert keys(L.map_options("20.0.9", have)) == ["WaterLevel", "Settlements"]
    assert keys(L.recruit_options("20.0.9", have)) == ["GenderStatDifference"]
    assert keys(L.map_options("19.4.22", have)) == ["WaterLevel", "Settlements"]
    assert keys(L.map_options("20.0.9", set())) == MAP_20, "nothing was read: the version decides"



# ------------------------------------------------------------------ the installed Legends
def legends_zip(folder, name, version=None, settings=None):
    with zipfile.ZipFile(folder / name, "w") as z:
        z.writestr("mod_legends/readme.txt", "x")
        if version:
            z.writestr("scripts/!mods_preload/register_legends.nut",
                       '::Legends <- {\n\tID = "mod_legends",\n\tVersion = "%s",\n\tName = "Legends Mod"\n};\n' % version)
        if settings is not None:
            z.writestr("mod_legends/register/modsettings.nut", settings)


SETTINGS = """
local map = ::Legends.Mod.ModSettings.addPage("Campaign Options");
addNCSetting(map, ::MSU.Class.RangeSetting("WaterLevel", 50, 45, 65, 1, "Water", "See http://a.b/c for \\"Water\\""));
//addNCSetting(map, ::MSU.Class.BooleanSetting("RecruitScaling", true, "Recruit Scaling", "Gone"));
/* addNCSetting(map, ::MSU.Class.BooleanSetting("BleedKiller", true, "Effects", "Gone")); */
	addNCSetting(map, ::MSU.Class.EnumSetting( "GenderStatDifference", "Enabled", ["Enabled"], "x", "y"));
"""


@pytest.fixture
def data(tmp_path):
    (tmp_path / "data_001.dat").write_bytes(b"")
    return tmp_path


@pytest.mark.core
def test_the_version_and_the_options_come_from_the_scripts(data):
    legends_zip(data, "mod_legends.zip", "20.0.9", SETTINGS)
    found = profiles.installed_summary(data)
    assert found["legends"] is True and found["legends_version"] == "20.0.9"
    assert found["legends_settings"] == {"WaterLevel", "GenderStatDifference"}


@pytest.mark.edge
def test_the_last_zip_wins_as_in_the_game(data):
    legends_zip(data, "mod_legends-19.4.22.zip", "19.4.22", '::MSU.Class.RangeSetting("LandRatio", 50)')
    legends_zip(data, "mod_legends-20.0.9.zip", "20.0.9", SETTINGS)
    found = profiles.installed_summary(data)
    assert found["legends_version"] == "20.0.9" and "LandRatio" not in found["legends_settings"]


@pytest.mark.dirty
def test_without_readable_scripts_the_file_name_gives_the_version(data):
    legends_zip(data, "mod_legends-assets-19.4.3.zip")
    legends_zip(data, "mod_legends-19.4.22.zip")
    (data / "mod_legends-21.0.0.zip").write_bytes(b"PK\x03\x04 not a zip")
    found = profiles.installed_summary(data)
    assert found["legends_version"] == "19.4.22" and found["legends_settings"] is None


@pytest.mark.edge
def test_a_game_without_legends_has_no_version(data):
    with zipfile.ZipFile(data / "mod_msu-1.9.0.zip", "w") as z:
        z.writestr("msu/x.nut", "x")
    found = profiles.installed_summary(data)
    assert (found["legends"], found["legends_version"], found["legends_settings"]) == (False, None, None)


@pytest.mark.core
def test_the_examples_in_the_help_are_right_for_each_legends(capsys):
    import contextlib
    import re

    from bbseed import search
    with contextlib.suppress(SystemExit):
        search.main(["--help"])
    examples = re.findall(r"mod_legends:(\w+)=(\w+)", capsys.readouterr().out)
    assert examples
    for version in ("19.4.22", "20.0.9"):
        options = {option.key: option for option in L.map_options(version) + L.recruit_options(version)}
        for key, value in examples:
            assert key in options, "Legends %s has no option %s" % (version, key)
            option, value = options[key], search._value(value)
            assert (option.low <= value <= option.high if option.kind == L.NUMBER else
                    value in option.choices if option.kind == L.CHOICE else isinstance(value, bool)), (key, value)


# ------------------------------------------------------------------ against the game
@pytest.mark.dirty
@pytest.mark.parametrize("key, wrong, values", [
    ("GenderEquality", "enabled", "Disabled, Enabled, Enabled (Cosmetic)"),
    ("Settlements", 28, "19 to 27"),
    ("Settlements", 18, "19 to 27"),
    ("Settlements", "many", "19 to 27"),
    ("StackCitadels", "yes", "true, false"),
])
def test_an_option_takes_only_the_values_that_the_game_offers(legends_lab, key, wrong, values):
    """MSU takes each value, and the game then does something else without a word: other brothers or another map."""
    from bbseed.lab import LabError
    before = legends_lab.get_mod_setting("mod_legends", key)
    with pytest.raises(LabError) as error:
        legends_lab.set_mod_setting("mod_legends", key, wrong)
    assert str(error.value).startswith("mod setting mod_legends:%s = %r: its values are: %s. " % (key, wrong, values))
    assert legends_lab.get_mod_setting("mod_legends", key) == before


@pytest.mark.core
def test_an_option_takes_each_value_that_the_game_offers(legends_lab):
    from bbseed.sq.runtime import tostring
    before = {key: legends_lab.get_mod_setting("mod_legends", key) for key in ("GenderEquality", "Settlements", "StackCitadels")}
    try:
        for key, values in (("GenderEquality", ("Disabled", "Enabled (Cosmetic)")), ("Settlements", (19, 27)),
                            ("StackCitadels", (True, False))):
            for value in values:
                legends_lab.set_mod_setting("mod_legends", key, value)
                found = legends_lab.get_mod_setting("mod_legends", key)
                assert (tostring(found) if isinstance(value, str) else found) == value
    finally:
        for key, value in before.items():
            legends_lab.set_mod_setting("mod_legends", key, value)


_SETTING = """
local s = ::Legends.Mod.ModSettings.getSetting(vargv[0]);
return [s.Type, s.getName(), s.BaseValue, "Min" in s ? s.Min : null, "Max" in s ? s.Max : null, "Step" in s ? s.Step : null,
    "Array" in s ? s.Array : null, "NewCampaign" in s.getData()];
"""
TYPES = {"Range": L.NUMBER, "Enum": L.CHOICE, "Boolean": L.YES_NO}


def same_as_the_game(lab, version):
    from bbseed.lab import big_stack
    from bbseed.sq.runtime import tostring
    eng = lab.lab.eng
    ask = eng.vm.compile(_SETTING, "test_setting")
    for option in L.map_options(version) + L.recruit_options(version):
        kind, name, base, low, high, step, choices, new_campaign = big_stack(
            lambda: ask.invoke(eng.root, (option.key,)))
        got = (TYPES[tostring(kind)], tostring(name), base if option.kind != L.CHOICE else tostring(base))
        assert got == (option.kind, option.label, option.default), option.key
        assert new_campaign is True, option.key
        if option.kind == L.NUMBER:
            assert (low, high, step) == (option.low, option.high, option.step), option.key
        if option.kind == L.CHOICE:
            assert tuple(tostring(c) for c in choices) == option.choices, option.key


@pytest.mark.core
@pytest.mark.slow
def test_the_table_is_legends_19s_own(legends_lab):
    same_as_the_game(legends_lab, "19.4.22")
    info = legends_lab.info()
    assert info["map_options"] == L.defaults(L.map_options("19.4.22"))
    assert info["recruit_options"] == {"GenderEquality": "Enabled"} and "battle_sisters" not in info


@pytest.mark.core
@pytest.mark.slow
def test_the_table_is_legends_20s_own(legends20_lab):
    same_as_the_game(legends20_lab, "20.0.9")
    info = legends20_lab.info()
    assert info["map_options"] == L.defaults(L.map_options("20.0.9"))
    assert info["recruit_options"] == L.defaults(L.recruit_options("20.0.9"))


@pytest.mark.core
@pytest.mark.slow
def test_the_ids_read_from_the_file_are_the_registered_ones(legends20_lab, legends20_folder):
    found = profiles.installed_summary(legends20_folder)
    assert found["legends_version"] == legends20_lab.info()["legends_version"]
    have = "return ::Legends.Mod.ModSettings.hasSetting(vargv[0]);"
    from bbseed.lab import big_stack
    eng = legends20_lab.lab.eng
    ask = eng.vm.compile(have, "test_has_setting")
    for option in L.MAP_OPTIONS + L.RECRUIT_OPTIONS:
        assert big_stack(lambda: ask.invoke(eng.root, (option.key,))) is (option.key in found["legends_settings"]), option.key
