"""Which mods a seed was found with: the mod zips in the game's data folder, named and
versioned the way the mods register themselves with Modern Hooks. Also which DLC files the game
has: Vanilla maps need all of them."""
import pytest

from bbseed import gamedata, mapgen, profiles
from bbseed.lab import installed_mods

# what ::Hooks.getMods() reported for Legends 19.4.22 + MSU 1.9.0 + Modern Hooks 0.6.0 (2026-10-15)
REGISTERED = [
    ("dlc_wildmen", "DLC: Warriors of the North", "1.0.0"),
    ("mod_legends_load_order_fix", "Legends Mod - Load order fix", "19.4.22"),
    ("mod_legends", "Legends Mod", "19.4.22"),
    ("mod_modern_hooks", "Modern Hooks", "0.6.0"),
    ("mod_Jimmys_Tooltips_legends", "ModJimmysTooltips", "1.0.5"),
    ("mod_msu", "Modding Standards & Utilities (MSU)", "1.9.0"),
    ("vanilla", "Vanilla", "1.5.2-3"),
    ("mod_legends_assets", "Legends assets", "19.4.3"),
    ("mod_hooks", "modding script hooks", "21.1"),
]
ZIPS = ["mod_legends-19.4.22.zip", "mod_legends-assets-19.4.3.zip",
        "mod_modern_hooks-685-0-6-0-1748620177.zip", "mod_msu 479 1.9.0 2026-06-23T04-27Z eVJjKbX9c.zip"]


@pytest.mark.core
def test_every_zip_gets_the_name_and_version_its_mod_registers():
    assert installed_mods(REGISTERED, ZIPS) == [
        {"file": "mod_legends-19.4.22.zip", "id": "mod_legends", "name": "Legends Mod", "version": "19.4.22"},
        {"file": "mod_legends-assets-19.4.3.zip", "id": "mod_legends_assets", "name": "Legends assets",
         "version": "19.4.3"},
        {"file": "mod_modern_hooks-685-0-6-0-1748620177.zip", "id": "mod_modern_hooks", "name": "Modern Hooks",
         "version": "0.6.0"},
        {"file": "mod_msu 479 1.9.0 2026-06-23T04-27Z eVJjKbX9c.zip", "id": "mod_msu",
         "name": "Modding Standards & Utilities (MSU)", "version": "1.9.0"},
    ]


@pytest.mark.edge
def test_a_zip_no_registration_matches_is_listed_by_its_file_name():
    out = installed_mods(REGISTERED, ["mod_some_textures.zip"])
    assert out == [{"file": "mod_some_textures.zip", "id": None, "name": "mod_some_textures", "version": None}]


# ------------------------------------------------------------------ the DLC files
def _data_folder(folder, names):
    folder.mkdir(exist_ok=True)
    for name in names:
        (folder / name).write_bytes(b"")
    return folder


@pytest.mark.core
def test_all_dlc_needs_every_file(tmp_path):
    data = _data_folder(tmp_path, ["data_001.dat"] + sorted(set(gamedata.DLC_FILES.values())))
    assert gamedata.installed_dlc(data) == set(gamedata.DLC_FILES)
    assert gamedata.all_dlc(data) is True
    (data / gamedata.DLC_FILES["Wildmen"]).unlink()
    assert gamedata.installed_dlc(data) == set(gamedata.DLC_FILES) - {"Wildmen"}
    assert gamedata.all_dlc(data) is False


@pytest.mark.dirty
def test_no_install_has_no_dlc(monkeypatch):
    monkeypatch.setattr(gamedata, "game_data_dir", lambda: None)
    assert gamedata.installed_dlc() == set()
    assert gamedata.all_dlc() is False


@pytest.mark.core
def test_the_summary_says_whether_every_dlc_is_there(tmp_path):
    some = _data_folder(tmp_path / "some", ["data_001.dat", "data_003.dat"])
    every = _data_folder(tmp_path / "every", ["data_001.dat"] + sorted(set(gamedata.DLC_FILES.values())))
    assert profiles.installed_summary(some)["dlc_complete"] is False
    assert profiles.installed_summary(every)["dlc_complete"] is True


@pytest.mark.dirty
def test_verified_setup_vanilla_is_off_until_verified(monkeypatch):
    monkeypatch.setattr(mapgen, "VANILLA_MAPS_VERIFIED", False)
    assert mapgen.verified_setup("1.5.2.3", None, [], True) is False
    monkeypatch.setattr(mapgen, "VANILLA_MAPS_VERIFIED", True)
    assert mapgen.verified_setup("1.5.2.3", None, [], True) is True
    assert mapgen.verified_setup("1.5.2.3", None, [], False) is False
    assert mapgen.verified_setup("1.5.2.3", None, ["mod_msu 479 1.9.0 2026-06-23T04-27Z eVJjKbX9c.zip"], True) is False
    assert mapgen.verified_setup("1.5.3.0", None, [], True) is False


@pytest.mark.core
def test_vanilla_maps_are_verified_in_the_module():
    """Gate A3 (bb_seedlab MODLOG "CHECKPOINT V", 2026-10-24): 40 Vanilla maps and rosters matched the game."""
    assert mapgen.VANILLA_MAPS_VERIFIED is True


@pytest.mark.edge
def test_verified_setup_legends_is_as_before_and_ignores_the_dlc():
    assert mapgen.verified_setup("1.5.2.3", "19.4.22", [], False) is True
    assert mapgen.verified_setup("1.5.3.0", "19.4.22", [], True) is False


# ------------------------------------------------------------------ exact mod versions (Deserters gate)
def _legends_mods(**versions):
    base = {"mod_legends": "19.4.22", "mod_legends_assets": "19.4.3", "mod_modern_hooks": "0.6.0", "mod_msu": "1.9.0"}
    base.update(versions)
    return [{"file": "%s.zip" % mod_id, "id": mod_id, "name": mod_id, "version": version}
            for mod_id, version in base.items()]


@pytest.mark.dirty
def test_exact_verified_setup_needs_the_checked_mod_versions():
    assert mapgen.verified_setup("1.5.2.3", "19.4.22", _legends_mods(), True, exact=True) is True
    for wrong in ({"mod_msu": "1.8.0"}, {"mod_msu": None}, {"mod_modern_hooks": "0.5.0"},
                  {"mod_legends_assets": "19.4.2"}):
        mods = _legends_mods(**wrong)
        assert mapgen.verified_setup("1.5.2.3", "19.4.22", mods, True, exact=True) is False, wrong
        assert mapgen.verified_setup("1.5.2.3", "19.4.22", mods, True) is True, "the default check is loose"
    assert mapgen.wrong_mod_versions(_legends_mods(mod_msu="1.8.0")) == ["mod_msu 1.8.0"]
    assert mapgen.wrong_mod_versions(_legends_mods()) == []


@pytest.mark.core
def test_legends_19_4_23_with_its_assets_is_a_verified_setup():
    mods = _legends_mods(mod_legends="19.4.23", mod_legends_assets="19.4.23")
    assert mapgen.verified_setup("1.5.2.3", "19.4.23", mods, True, exact=True) is True
    assert mapgen.verified_setup("1.5.2.3", "19.4.22", _legends_mods(mod_legends_assets="19.4.23"), True, exact=True) is True
    assert mapgen.verified_setup("1.5.2.3", "19.4.24", mods, True) is False, "a version nobody checked"


@pytest.mark.core
def test_legends_20_0_9_is_a_verified_setup():
    """The running game started 88 campaigns of Legends 20.0.9: the lab gives the same for each of them (bb_seedlab MODLOG
    "LEGENDS 20 IN THE GAME")."""
    mods = _legends_mods(mod_legends="20.0.9", mod_legends_assets="20.0.9", mod_modern_hooks="0.7.0")
    assert mapgen.wrong_mod_versions(mods) == []
    assert mapgen.verified_setup("1.5.2.3", "20.0.9", mods, True, exact=True) is True
    assert mapgen.verified_setup("1.5.2.3", "20.0.10", mods, True) is False, "a version nobody checked"
    assert mapgen.verified_setup("1.5.2.3", "20.0.9", mods + ["mod_other.zip"], True) is False


@pytest.mark.core
def test_modern_hooks_0_7_0_counts_as_checked():
    """0.7.0 changes an error text and the scripts of the user interface: the lab made the same 340 rosters and 12 maps with
    it (bb_seedlab MODLOG "LEGENDS 20"). A player who updates Modern Hooks keeps Deserters."""
    mods = _legends_mods(mod_modern_hooks="0.7.0")
    assert mapgen.wrong_mod_versions(mods) == []
    assert mapgen.verified_setup("1.5.2.3", "19.4.22", mods, True, exact=True) is True
    assert mapgen.wrong_mod_versions(_legends_mods(mod_modern_hooks="0.8.0")) == ["mod_modern_hooks 0.8.0"]


@pytest.mark.core
def test_the_deserters_text_names_every_checked_version():
    assert mapgen.DESERTERS_UNVERIFIED == (
        "Deserters need the world map. BB Reroll checked the maps for only two setups. One is Legends 19.4.22, 19.4.23 or "
        "20.0.9 with its mods: Legends assets 19.4.3, 19.4.23 or 20.0.9, MSU 1.9.0 and Modern Hooks 0.6.0 or 0.7.0. The "
        "other is the base game with all DLCs and no mods. Both use game version 1.5.2.3. This game setup is not one of them.")


@pytest.mark.dirty
def test_exact_verified_setup_needs_every_checked_mod_and_skips_zip_names():
    without_hooks = [m for m in _legends_mods() if m["id"] != "mod_modern_hooks"]
    assert mapgen.verified_setup("1.5.2.3", "19.4.22", without_hooks, True, exact=True) is False
    assert mapgen.wrong_mod_versions(without_hooks) == ["mod_modern_hooks missing"]
    # zip names carry no registered version: the GUI's check before a search stays loose
    names = ["mod_legends-19.4.22.zip", "mod_legends-assets-19.4.3.zip", "mod_msu 479 1.8.0 x.zip"]
    assert mapgen.wrong_mod_versions(names) == []
    assert mapgen.verified_setup("1.5.2.3", "19.4.22", names, True, exact=True) is True
    # Vanilla: no mod at all, whatever exact says
    assert mapgen.verified_setup("1.5.2.3", None, [], True, exact=True) is True
    assert mapgen.verified_setup("1.5.2.3", None, _legends_mods(), True, exact=True) is False
