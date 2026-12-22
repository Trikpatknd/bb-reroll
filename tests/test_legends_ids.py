"""The ids Legends 20 renamed (bbseed/legends_ids.py): BB Reroll works with the newest ids on every Legends version,
and an old id in a condition, a saved setting or an older game means the same thing."""
import pytest

from bbseed import legends_ids as I
from bbseed.search import normalize


@pytest.mark.core
def test_an_old_id_gives_the_newest_one():
    assert I.trait("legend_heavy") == "legend_lumbering"
    assert I.trait("legend_natural") == "legend_talented"
    assert I.trait("undead_killer") == "legend_undead_killer"
    assert I.background("background.legend_noble_shield") == "background.legend_foot_soldier"
    assert I.background("background.bladedancer") == "background.legend_bladedancer"
    assert I.scenario("legend_random_party_scenario") == "legends_random_party_scenario"


@pytest.mark.edge
def test_an_id_without_a_rename_comes_back_as_it_is():
    assert I.trait("iron_lungs") == "iron_lungs" and I.trait("legend_lumbering") == "legend_lumbering"
    assert I.trait("another_mods_trait") == "another_mods_trait"
    assert I.background("background.hedge_knight") == "background.hedge_knight"
    assert I.scenario("trader_scenario") == "trader_scenario" and I.scenario(None) is None
    assert I.background(None) is None


@pytest.mark.edge
def test_no_newest_id_is_an_old_one_too():
    for table in (I.TRAITS, I.BACKGROUNDS, I.SCENARIOS):
        assert not set(table) & set(table.values()), "one step must be enough"
        assert len(set(table.values())) == len(table), "two old ids never mean the same new one"


@pytest.mark.core
def test_the_search_reads_old_ids_in_its_conditions():
    criteria = normalize({"banned": ["legend_heavy", "trait.legend_fear_dark"], "required": ["legend_natural"],
                          "backgrounds_by_slot": {"3": "legend_noble_2h", "any": ["background.bladedancer"]}})
    assert criteria["banned"] == ["legend_lumbering", "legend_nyctophobia"]
    assert criteria["required"] == ["legend_talented"]
    assert criteria["backgrounds_by_slot"] == {"3": ["background.legend_house_guard"],
                                               "any": ["background.legend_bladedancer"]}


@pytest.mark.edge
def test_the_old_and_the_new_id_of_one_thing_are_one_condition():
    criteria = normalize({"banned": ["legend_heavy", "legend_lumbering"],
                          "backgrounds_by_slot": {"1": ["legend_guildmaster", "legend_guild_master"]}})
    assert criteria["banned"] == ["legend_lumbering"]
    assert criteria["backgrounds_by_slot"] == {"1": ["background.legend_guild_master"]}


# ---------------------------------------------------------------- on the installed Legends 19.4.22
@pytest.mark.core
def test_an_origin_answers_to_its_old_and_its_newest_name(legends_lab):
    scripts = [script for script, _id, _title in legends_lab.origins()]
    assert "legends_random_3_scenario" in scripts and "legend_random_3_scenario" not in scripts
    assert legends_lab.scenario("legends_random_3_scenario") is legends_lab.scenario("legend_random_3_scenario")
    assert legends_lab.scenario("legends_random_3_scenario").get("ClassName") == "legend_random_3_scenario"


@pytest.mark.edge
def test_a_trait_text_belongs_to_the_traits_own_id(legends_lab):
    # Legends 19.4.22 lists "Glorious Quickness" under the id cultist_fanatic; a brother with it has the id glorious
    from bbseed import traits
    from bbseed.lab import big_stack
    texts = big_stack(lambda: traits.tooltips(legends_lab.lab))
    assert [tid for tid, text in texts.items() if text["name"].startswith("Glorious")] == ["glorious"]
    assert "legend_talented" in texts and "legend_natural" not in texts


@pytest.mark.core
def test_an_older_games_roster_has_the_newest_ids(legends_lab):
    noble = legends_lab.roster("1234567890", "legends_noble_scenario")
    assert [bro["background"] for bro in noble][2:] == ["background.legend_house_guard", "background.legend_foot_soldier",
                                                        "background.servant", "background.legend_arbalester"]
    slaves = legends_lab.roster("1234567890", "legends_escaped_slaves_scenario")
    assert any("legend_united_in_chains" in bro["traits"] for bro in slaves)
    assert not any(set(bro["traits"]) & set(I.TRAITS) for bro in noble + slaves)
