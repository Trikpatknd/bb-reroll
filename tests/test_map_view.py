"""bbreroll/map_view.py: the Map view's fields turned into map conditions, the texts, the saved values and the small
rules the window needs. The Map Options as fields: tests/test_mod_options.py. tkinter-free, no game needed."""
import json

import pytest

from bbreroll import map_conditions as MC
from bbreroll import map_view as V
from bbreroll import mod_options
from bbseed import legends_options, mapdraw
from bbseed.search import normalize_map

L19, L20 = legends_options.map_options("19.4.22"), legends_options.map_options("20.0.9")


def texts(**changes):
    out = V.default_conditions()
    out.update({k: str(v) for k, v in changes.items()})
    return out


def build(conditions, options=L19, **changes):
    """V.build with the Map Options of a Legends at their defaults, but for the changed texts."""
    texts_of_options = {**mod_options.default_texts(options), **{key: str(v) for key, v in changes.items()}}
    return V.build(conditions, texts_of_options, options)


# ------------------------------------------------------------------ the fields
@pytest.mark.core
def test_the_fields_start_with_no_condition():
    c = V.default_conditions()
    assert set(c) == {"ports", "ports_south", "ports_north", "north_band", "city_state", "military", "size1", "size2",
                      "size3"}
    assert c["north_band"] == "33" and all(v == "0" for k, v in c.items() if k != "north_band")


@pytest.mark.core
def test_the_labels_are_the_games():
    assert V.CONDITION_LABELS == {"ports": "Ports", "ports_south": "Southern ports", "ports_north": "Northern ports",
                                  "north_band": "North band (%)"}
    assert V.TOWN_LABELS == MC.TOWN_TYPES
    assert list(V.TOWN_LABELS.values()) == ["City states", "Strongholds", "Villages", "Towns", "Cities"]


# ------------------------------------------------------------------ build
@pytest.mark.edge
def test_no_condition_is_no_map_and_no_map_options():
    assert build(V.default_conditions()) == (None, None, [])
    # a band alone is no condition; Map Options that do not parse matter only with a condition
    assert build(texts(north_band=50), Water="x") == (None, None, [])
    assert build(texts(north_band="abc")) == (None, None, [])


@pytest.mark.core
def test_conditions_become_the_criteria_the_search_takes():
    conditions = texts(ports=6, ports_south=1, ports_north=2, north_band=40, city_state=2, size2=3)
    criteria, options, errors = build(conditions)
    assert errors == []
    assert criteria == {"ports": 6, "ports_south": 1, "ports_north": 2, "north_band": 40,
                        "towns": {"city_state": 2, "size2": 3}}
    assert options == {"LandRatio": 50, "Water": 38, "Snowline": 85, "Settlements": 19, "Factions": 3,
                       "StackCitadels": False, "AllTradeLocations": False}
    assert normalize_map(criteria) == criteria          # the search takes them as they are
    assert build(conditions, L20) == (criteria, legends_options.defaults(L20), [])


@pytest.mark.edge
def test_the_band_is_always_a_number_even_for_a_run_without_northern_ports():
    criteria, _o, _e = build(texts(ports=1, north_band=""))
    assert criteria["north_band"] == 33 and isinstance(criteria["north_band"], int)


@pytest.mark.edge
def test_blank_fields_are_zero_and_spaces_are_ignored():
    criteria, _o, errors = build(texts(ports=" 4 ", ports_south="", size1=" "))
    assert errors == [] and criteria["ports"] == 4 and criteria["ports_south"] == 0 and criteria["towns"] == {}


@pytest.mark.dirty
@pytest.mark.parametrize("bad", ["abc", "-1", "2.5", "1e3"])
def test_a_condition_that_is_not_a_whole_number_is_an_error(bad):
    criteria, options, errors = build(texts(ports=bad, size3=2))
    assert criteria is None and options is None
    assert errors == ["Ports must be a whole number of 0 or more."]


@pytest.mark.dirty
def test_every_bad_field_is_named_once():
    _c, options, errors = build(texts(ports_south="x", city_state="y", north_band="0"), Water=43, StackCitadels="maybe")
    assert options is None
    assert errors == ["Southern ports must be a whole number of 0 or more.",
                      "North band (%) must be a whole number from 1 to 99.",
                      "City states must be a whole number of 0 or more.",
                      "Water must be a whole number from 28 to 42.",
                      "Decked Out Citadels must be Yes or No."]
    assert build(texts(ports=1), L20, Water=38, WaterLevel=44)[2] == ["Water must be a whole number from 45 to 65."]


@pytest.mark.dirty
@pytest.mark.parametrize("band", ["0", "100", "abc", "33.5"])
def test_the_band_must_be_1_to_99(band):
    # a map condition is set, so the band is read (the post names it)
    _c, _o, errors = build(texts(ports=1, north_band=band))
    assert errors == ["North band (%) must be a whole number from 1 to 99."]


@pytest.mark.edge
def test_vanilla_has_no_map_options():
    """The base game has no Map Options: none are read or checked."""
    criteria, options, errors = build(texts(ports=3), (), Settlements="abc", StackCitadels="maybe")
    assert criteria == {"ports": 3, "ports_south": 0, "ports_north": 0, "north_band": 33, "towns": {}}
    assert options == {} and errors == []
    criteria, options, errors = build(texts(ports="x"), (), Settlements="abc")
    assert (criteria, options) == (None, None) and errors == ["Ports must be a whole number of 0 or more."]
    assert build(V.default_conditions(), (), Settlements="abc") == (None, None, [])


@pytest.mark.edge
def test_the_settlements_option_changes_what_is_impossible():
    # Strongholds: at most 6 on a map with Settlements 19, at most 9 with 27 (map_conditions.limits)
    criteria, options19, _e = build(texts(military=8))
    assert MC.problems(criteria, options19, legends="19.4.22") == [
        "Strongholds: a map has a maximum of 6 with these Map Options. Your condition is 8."]
    criteria, options27, _e = build(texts(military=8), Settlements=27)
    assert MC.problems(criteria, options27, legends="19.4.22") == []


@pytest.mark.core
def test_a_self_test_spec_fills_the_fields():
    # "map" is a criteria dict (as the search takes it)
    conditions = V.conditions_from_spec({"ports": 3, "north_band": 50, "towns": {"city_state": 2, "size1": 4}})
    assert conditions == texts(ports=3, north_band=50, city_state=2, size1=4)
    assert V.conditions_from_spec(None) == V.default_conditions()
    # and the fields build the same conditions back
    criteria, _o, errors = build(conditions)
    assert errors == [] and criteria == {"ports": 3, "ports_south": 0, "ports_north": 0, "north_band": 50,
                                         "towns": {"city_state": 2, "size1": 4}}


# ------------------------------------------------------------------ the saved values
@pytest.mark.core
def test_the_saved_conditions_round_trip_through_json():
    conditions = texts(ports=5, north_band=50, size1=2)
    assert V.from_settings(json.loads(json.dumps({"map": conditions}))) == conditions


@pytest.mark.dirty
def test_a_damaged_settings_file_gives_the_defaults_for_the_damaged_values():
    saved = {"map": {"ports": 5, "north_band": None, "city_state": [1], "bogus": "7", "size1": True}}
    assert V.from_settings(saved) == texts(ports=5)     # a number is kept (as text); the rest is the default
    assert V.from_settings({"map": "x"}) == V.default_conditions() == V.from_settings({})


# ------------------------------------------------------------------ the saved Mod Options
@pytest.mark.core
def test_the_saved_option_texts_are_the_texts_of_the_brief():
    assert V.OPTIONS_TITLE == ("Map Options. The program reads them from your saved Mod Options. You can change them, "
                               "for example to the Mod Options of a friend.")
    assert V.READ_BUTTON == "Read my Mod Options"
    assert V.OPTIONS_DIFFER == ("These Map Options are not the same as your saved Mod Options. Click Read my Mod "
                                "Options to use the saved values.")
    assert V.NO_SAVED_OPTIONS == "The program cannot read your saved Mod Options. It uses the values in the fields."


@pytest.mark.core
def test_the_help_text_says_the_program_reads_the_saved_mod_options():
    """The options stand on another page of Legends 20."""
    text = "The program reads them from your saved Mod Options (Legends Mod, page %s)."
    assert text % "Map Options" in V.help_text("Legends", "19.4.22")
    assert text % "Campaign Options" in V.help_text("Legends", "20.0.9")
    assert text % "Campaign Options" in V.help_text("Legends", "21.0.0"), "an unknown version is like the newest one"


# ------------------------------------------------------------------ the game version
@pytest.mark.core
def test_only_the_game_and_legends_the_maps_were_checked_against_are_verified():
    assert V.verified("1.5.2.3", "19.4.22")
    assert not V.verified("1.5.2.3", "19.5.0")
    assert not V.verified("1.5.3.0", "19.4.22")
    assert not V.verified(None, "19.4.22") and not V.verified("1.5.2.3", None, None, False)


@pytest.mark.edge
def test_the_base_game_maps_need_every_dlc_and_no_mod():
    """Vanilla maps (no Legends) are verified on game 1.5.2.3 with all DLCs and no mod (CHECKPOINT V)."""
    assert V.verified("1.5.2.3", None)
    assert V.verified("1.5.2.3", None, []) and V.verified("1.5.2.3", None, None, True)
    assert not V.verified("1.5.2.3", None, None, False), "Vanilla needs every DLC"
    assert not V.verified("1.5.2.3", None, [], False)
    assert not V.verified("1.5.2.3", None, VERIFIED_ZIPS), "the Legends zips make it a Legends setup"
    assert not V.verified("1.5.3.0", None) and not V.verified(None, None)


VERIFIED_ZIPS = ["mod_legends-19.4.22.zip", "mod_legends-assets-19.4.3.zip",
                 "mod_modern_hooks-685-0-6-0-1748620177.zip", "mod_msu 479 1.9.0 2026-06-23T04-27Z eVJjKbX9c.zip"]


@pytest.mark.edge
def test_any_mod_beyond_legends_msu_and_modern_hooks_makes_the_maps_not_verified():
    """Final review I1 (b): HARMLESS_STUBS reviews the engine stand-ins for Legends + MSU + Modern Hooks only; another
    mod may hook the map generator. The mods come as file names (the installed game) or as the workers' info["mods"]."""
    assert V.verified("1.5.2.3", "19.4.22", VERIFIED_ZIPS)
    assert V.verified("1.5.2.3", "19.4.22", ["mod_legends-19.4.22.zip"]), "extra mods count, missing ones do not"
    assert V.verified("1.5.2.3", "19.4.22", [])
    assert V.verified("1.5.2.3", "19.4.22", None), "mods not asked: only the versions count"
    assert not V.verified("1.5.2.3", "19.4.22", VERIFIED_ZIPS + ["mod_jimmys_tooltips-1.0.5.zip"])
    assert not V.verified("1.5.2.3", "19.4.22", VERIFIED_ZIPS + ["mod_legends_load_order_fix.zip"])
    assert not V.verified("1.5.2.3", "19.4.22", ["mod_legends-19.4.22.zip", "mod_msu_extras-1.0.zip"])
    assert not V.verified("1.5.3.0", "19.4.22", VERIFIED_ZIPS), "the versions still count"
    info_mods = [{"file": z, "id": i, "name": "x", "version": "1"} for z, i in zip(
        VERIFIED_ZIPS, ("mod_legends", "mod_legends_assets", "mod_modern_hooks", "mod_msu"))]
    assert V.verified("1.5.2.3", "19.4.22", info_mods)
    assert not V.verified("1.5.2.3", "19.4.22", info_mods + [{"file": "mod_other.zip", "id": None, "name": "mod_other",
                                                            "version": None}])
    assert not V.verified("1.5.2.3", "19.4.22", [{"id": "mod_other"}])


@pytest.mark.core
def test_the_view_state_says_why_the_fields_are_closed():
    assert V.view_state("Legends", False, True) == (True, None)
    usable, line = V.view_state("Legends", True, True)
    assert not usable and line == ("Map conditions are off. They did not work with this game setup. "
                                   "Change a Map Option to turn them on again.")
    assert V.view_state("Legends", True, False)[0] is False
    assert V.view_state("Legends", False, False) == (True, None), "Legends does not look at the DLCs"
    assert V.view_state("Modded", False, True) == (False, V.NEEDS_SETUP)
    assert V.view_state("Modded", True, True) == (False, V.NEEDS_SETUP), "whatever the DLCs and the switch"


@pytest.mark.edge
def test_view_state_vanilla_needs_all_dlc():
    """Review Focus 4: Vanilla maps need every DLC; without them the view is closed and says why."""
    assert V.view_state("Vanilla", False, False) == (False, V.NEEDS_ALL_DLC)
    assert V.view_state("Vanilla", True, False) == (False, V.NEEDS_ALL_DLC), "the DLCs come first"
    assert V.view_state("Vanilla", False, True) == (True, None)
    assert V.view_state("Vanilla", True, True) == (False, V.TURNED_OFF_BASE)
    assert V.view_state("Something else", False, True) == (False, V.NEEDS_SETUP)
    assert V.SETUP_KINDS == ("Legends", "Vanilla", "Modded")
    assert V.NEEDS_SETUP == "Map conditions need Legends, or the base game with all DLCs and no mods."
    assert V.NEEDS_ALL_DLC == "Map conditions for the base game need all DLCs. Some DLCs are not installed."
    assert V.TURNED_OFF_BASE == ("Map conditions are off. They did not work with this game setup. "
                                 "Start the program again to turn them on.")
    assert V.MAP_FATAL_ADVICE_BASE == ("Map conditions are off. Start the program again to turn them on. "
                                       "Roster searches still work.")


@pytest.mark.core
def test_the_fields_stay_open_while_the_conditions_are_off_so_a_map_option_can_be_changed():
    assert V.fields_open("Legends") and V.fields_open("Legends", dlc_complete=False)
    assert V.fields_open("Vanilla") and V.fields_open("Vanilla", dlc_complete=True)
    assert not V.fields_open("Vanilla", dlc_complete=False)
    assert not V.fields_open("Modded")


# ------------------------------------------------------------------ texts
@pytest.mark.core
def test_the_help_text_names_the_map_time_and_the_map_options():
    start = ("Set the minimum number of ports and towns. A port lets you travel by ship. North band: the top part of "
             "the map, in percent. Each map takes about 25 seconds with the default Map Options. Set brother "
             "conditions too, if you can. ")
    assert V.help_text("Legends", "19.4.22").startswith(
        start + "A low Land Mass Ratio with a high Water value can make one map take many minutes.")
    assert V.help_text("Legends", "20.0.9").startswith(start)
    assert "Land Mass Ratio" not in V.help_text("Legends", "20.0.9"), "Legends 20 does not have it"
    # 20 maps of 20.0.9 with Water 65 (the maximum): mean 86 s, longest 230 s; with 45 or 50 as fast as the default
    assert "A high Water value can make one map take several minutes." in V.help_text("Legends", "20.0.9")
    assert V.NOT_VERIFIED == "Map results are not verified for this setup."


@pytest.mark.core
def test_the_time_of_a_map_is_the_time_with_the_default_map_options():
    """Final review M1: 25 s is with Legends' defaults; a low Land Mass Ratio with a high Water value took 352 s for
    one map. Text only: there is no attempt cap. Legends 20 needs the same time (survey of 2026-12-22)."""
    assert V.WAIT == "Each map takes about 25 seconds with the default Map Options."


@pytest.mark.core
def test_the_help_text_of_legends_has_no_base_game_sentence():
    for version in ("19.4.22", "20.0.9"):
        assert V.help_text("Legends", version).endswith("The Map Options do not change the brothers.")
        assert "base game" not in V.help_text("Legends", version)


@pytest.mark.core
def test_the_base_game_texts_name_no_map_options_and_need_the_dlcs():
    """Final review F3: the base game has no Map Options and no Land Mass Ratio; its map depends on the DLCs."""
    assert V.HELP_BASE == ("Set the minimum number of ports and towns. A port lets you travel by ship. North band: "
                           "the top part of the map, in percent. Each map takes about 25 seconds. Set brother "
                           "conditions too, if you can.\n"
                           "The base game has no Map Options. Its map depends on the DLCs, so map conditions need "
                           "all DLCs. The map does not change the brothers.")
    assert V.WAIT_BASE == "Each map takes about 25 seconds."
    assert V.help_text("Vanilla") == V.help_text("Modded") == V.HELP_BASE
    assert V.wait_text("Legends") == V.WAIT and V.wait_text("Vanilla") == V.WAIT_BASE
    assert "Land Mass" not in V.HELP_BASE + V.WAIT_BASE and "default Map Options" not in V.HELP_BASE + V.WAIT_BASE
    assert V.wait_note({"maps": 0}, "Vanilla") == ("Each map takes about 25 seconds. "
                                                   "The estimate shows after 30 maps. Maps built: 0.")
    assert V.wait_note({"maps": 0}) == V.wait_note({"maps": 0}, "Legends")


@pytest.mark.core
def test_the_tooltips_say_minimum_and_have_no_noun_stack():
    """Final review 163: "minimum number", not "least number"; "Southern ports" counts the ports that are city states."""
    assert set(V.CONDITION_TIPS) == set(V.CONDITION_LABELS)
    assert V.CONDITION_TIPS["ports_south"] == ("The minimum number of city states that have a port. "
                                               "City states are in the south.")
    assert V.CONDITION_TIPS["ports"].startswith("The minimum number of ports on the map.")
    assert V.CONDITION_TIPS["ports_north"].startswith("The minimum number of ports in the north band.")
    assert V.town_tip("Strongholds") == "The minimum number of strongholds on the map."
    assert [V.town_tip(label) for label in V.TOWN_LABELS.values()][0] == "The minimum number of city states on the map."
    for text in list(V.CONDITION_TIPS.values()) + [V.town_tip(label) for label in V.TOWN_LABELS.values()]:
        assert "least" not in text and "n't" not in text and "'s " not in text, text
        assert all(len(sentence.split()) <= 25 for sentence in text.split(". ")), text


@pytest.mark.core
def test_the_texts_follow_the_simplified_writing_rules():
    for text in (V.help_text("Legends", "19.4.22"), V.help_text("Legends", "20.0.9"), V.HELP_BASE, V.WAIT_BASE,
                 V.NOT_VERIFIED, V.NEEDS_SETUP, V.NEEDS_ALL_DLC, V.TURNED_OFF,
                 V.TURNED_OFF_BASE, V.MAP_FATAL_ADVICE, V.MAP_FATAL_ADVICE_BASE, V.WAIT, V.OPTIONS_TITLE,
                 V.READ_BUTTON, V.OPTIONS_DIFFER, V.NO_SAVED_OPTIONS,
                 V.brother_estimate({"chance_brothers": 0.001, "tested": 500, "maps": 3}, True, False)):
        assert "n't" not in text and "'s " not in text and "criteria" not in text.lower(), text
        assert all(len(sentence.split()) <= 25 for sentence in text.replace("\n", " ").split(". ")), text


# ------------------------------------------------------------------ the estimate while maps are built
@pytest.mark.core
def test_the_estimate_waits_for_maps_not_for_seeds_when_maps_are_all_there_is():
    odds = {"tested": 40, "maps": 5}
    assert not V.estimate_ready(odds, map_run=True, map_first=True)
    assert V.estimate_ready({"tested": V.MIN_MAPS, "maps": V.MIN_MAPS}, map_run=True, map_first=True)
    # with brother conditions the seeds are cheap: 100 of them AND the maps
    assert not V.estimate_ready({"tested": 99, "maps": V.MIN_MAPS}, map_run=True, map_first=False)
    assert not V.estimate_ready({"tested": 5000, "maps": V.MIN_MAPS - 1}, map_run=True, map_first=False)
    assert V.estimate_ready({"tested": 100, "maps": V.MIN_MAPS}, map_run=True, map_first=False)
    # a run without map conditions: as before, 100 seeds
    assert not V.estimate_ready({"tested": 99}, map_run=False, map_first=False)
    assert V.estimate_ready({"tested": 100}, map_run=False, map_first=False)


@pytest.mark.core
def test_the_note_while_the_first_maps_are_built():
    assert V.wait_note({"maps": 0}) == ("Each map takes about 25 seconds with the default Map Options. "
                                        "The estimate shows after 30 maps. Maps built: 0.")
    assert V.wait_note({"maps": 12}).endswith("Maps built: 12.")
    assert V.wait_note({"maps": V.MIN_MAPS}) == ""
    assert V.WAIT.startswith("Each map takes about 25 seconds")


@pytest.mark.edge
def test_brother_and_map_conditions_show_the_brothers_rate_until_the_maps_estimate_is_ready():
    """Final review M7: rare brother conditions (1 in 5,000) need hours for 30 maps; the brothers' rate shows
    meanwhile, with the number of maps built. It needs the same 100 seeds as a search for brothers alone."""
    odds = {"chance_brothers": 0.0002, "tested": 12000, "maps": 3, "chance": 0.00004}
    assert V.brother_estimate(odds, map_run=True, map_first=False) == (
        "Approximately 1 in 5,000 seeds meets the brother conditions (from 12,000 seeds). Maps built: 3. "
        "The estimate with the maps shows after 30 maps.")
    assert V.brother_estimate(dict(odds, maps=0), True, False).count("Maps built: 0.") == 1
    assert V.brother_estimate(dict(odds, chance_brothers=0.5, tested=100), True, False).startswith(
        "Approximately 1 in 2 seeds meets")
    assert V.brother_estimate(dict(odds, tested=99), True, False) == "", "100 seeds first, as for the brothers alone"
    assert V.brother_estimate(dict(odds, maps=V.MIN_MAPS), True, False) == "", "the full estimate speaks from here"
    assert V.brother_estimate(odds, map_run=True, map_first=True) == "", "map conditions alone: no brothers"
    assert V.brother_estimate(odds, map_run=False, map_first=False) == "", "no map conditions: the usual estimate"
    assert V.brother_estimate(dict(odds, chance_brothers=0.0), True, False) == "", "never met: the notices speak"
    assert V.brother_estimate(dict(odds, chance_brothers=None), True, False) == ""
    assert V.brother_estimate({}, True, False) == ""


@pytest.mark.core
def test_the_watch_line_shows_a_decimal_below_ten_seeds_a_second():
    """Final review M2: a search with maps tests about 0.14 seeds a second, which "0/s" showed as stuck."""
    assert [V.rate_text(r) for r in (0.0, 0.14, 0.96, 3.0, 9.94)] == ["0.0", "0.1", "1.0", "3.0", "9.9"]
    assert [V.rate_text(r) for r in (10, 12.4, 12.6, 250.0)] == ["10", "12", "13", "250"]


# ------------------------------------------------------------------ the picture
def summary(w=140, h=170):
    return {"size": [w, h], "layout": "even-q-up", "terrain": "L" * (w * h), "towns": []}


@pytest.mark.core
def test_the_picture_fits_a_screen_1440_pixels_high():
    s = summary()
    scale = V.canvas_scale(s, 1440)
    width, height = mapdraw.picture_size(s, scale)
    assert 0.8 < scale < 1.0
    assert height + 240 <= 1440, "room for the title bar, the legend and the taskbar"
    # a smaller screen: a smaller picture; a very big one: not bigger than the cells' own size
    assert V.canvas_scale(s, 1080) < scale
    assert V.canvas_scale(s, 4000) == 1.0
    assert V.canvas_scale(s, 300) == V.MIN_SCALE
    assert V.canvas_scale(summary(10, 10), 1440) == 1.0


# ------------------------------------------------------------------ Deserters (stage 2 C2 Task 4)
@pytest.mark.core
def test_the_deserters_note_names_the_map_the_speed_and_the_estimate():
    note = V.deserters_note(8)
    assert "Each seed needs its whole map" in note and "about 25 seconds for each worker" in note
    assert "With 8 workers, the search tests about 19.2 seeds each minute." in note
    assert "The estimate of the odds shows after 30 seeds." in note
    assert "With 1 worker, the search tests about 2.4 seeds each minute." in V.deserters_note(1)
    assert "With 1 worker," in V.deserters_note(0), "no worker count counts as one"
    assert V.deserters_speed(18) == pytest.approx(43.2) and V.deserters_speed(0) == V.deserters_speed(1)
    assert note.isascii() and all(len(s.split()) <= 25 for s in note.split(". "))


@pytest.mark.core
def test_the_deserters_wait_note_counts_the_seeds_until_the_estimate_shows():
    odds = {"tested": 4, "maps": 4}
    text = V.deserters_wait_note(odds, 8)
    assert "Seeds tested: 4." in text and "shows after 30 seeds" in text and "25 seconds" in text
    assert V.deserters_wait_note({"tested": V.MIN_MAPS}, 8) == ""
    # a Deserters run is a map run that builds a map for every seed: the usual estimate rules
    assert not V.estimate_ready({"tested": 29, "maps": 29}, map_run=True, map_first=True)
    assert V.estimate_ready({"tested": 30, "maps": 30}, map_run=True, map_first=True)
    assert V.brother_estimate({"tested": 500, "maps": 5, "chance_brothers": 0.01}, map_run=True, map_first=True) == ""


# ------------------------------------------------------------------ the start marker on the map (stage 2 C1)
LEGENDS_RESULT = {"version": "19.4.22", "legends": True, "game_version": "1.5.2.3", "dlc_complete": None,
                  "mods": [{"file": "mod_legends-19.4.22.zip", "id": "mod_legends", "version": "19.4.22"},
                           {"file": "mod_msu 479 1.9.0.zip", "id": "mod_msu", "version": "1.9.0"}]}
VANILLA_RESULT = {"version": "Vanilla 1.5.2.3", "legends": False, "game_version": "1.5.2.3", "dlc_complete": True,
                  "mods": []}


@pytest.mark.edge
def test_a_result_is_verified_by_the_setup_it_was_made_on():
    assert V.result_verified(LEGENDS_RESULT) and V.result_verified(VANILLA_RESULT)
    assert not V.result_verified(dict(VANILLA_RESULT, dlc_complete=False))
    assert not V.result_verified(dict(VANILLA_RESULT, dlc_complete=None))
    assert not V.result_verified(dict(LEGENDS_RESULT, game_version="1.5.2.4"))
    assert not V.result_verified(dict(LEGENDS_RESULT, version="19.5.0"))
    assert not V.result_verified(dict(LEGENDS_RESULT, mods=LEGENDS_RESULT["mods"] + [{"file": "mod_other-1.0.zip"}]))
    assert not V.result_verified(dict(LEGENDS_RESULT, version=None))
    assert not V.result_verified({}) and not V.result_verified(None), "nothing known: not verified"
    assert not V.result_verified({"version": None, "build_name": None, "battle_sisters": None, "origin": None,
                                  "map_options": {}})


@pytest.mark.edge
def test_the_start_note_is_the_first_campaign_line_on_legends_only_and_only_with_a_start():
    shown = {"start": [3, 4]}
    assert V.start_line(shown, LEGENDS_RESULT) == V.FIRST_CAMPAIGN == "Start this seed as your first campaign after you start the game."
    assert V.start_line(shown, VANILLA_RESULT) == "", "the base game has no black-market counter"
    assert V.start_line({"start": None}, LEGENDS_RESULT) == "" and V.start_line({}, LEGENDS_RESULT) == ""
    assert V.start_line(shown, dict(LEGENDS_RESULT, game_version="1.5.2.4")) == "", "no marker, no note"


# ------------------------------------------------------------------ the Trade routes box
@pytest.mark.core
def test_trade_routes_setting_default_off():
    assert V.trade_routes_setting({}) is False, "no key in the settings file: off"
    assert V.trade_routes_setting({"trade_routes": True}) is True
    assert V.trade_routes_setting({"trade_routes": False}) is False


@pytest.mark.dirty
def test_trade_routes_setting_ignores_a_damaged_value():
    for value in ("yes", 1, None, [True]):
        assert V.trade_routes_setting({"trade_routes": value}) is False


@pytest.mark.core
def test_trade_routes_texts():
    assert V.TRADE_ROUTES_LABEL == "Trade routes"
    assert V.TRADE_ROUTES_TIP == ("Shows the 3 best trade loops for the start of the game: buy goods where a village "
                                  "makes them, sell them where they pay most.")
