"""The ids that Legends 20.0 renamed: traits, backgrounds and origin scripts.

Everything above the lab (conditions, trait lists, the catalog, saved settings) uses the newest ids, so one condition
works on every Legends version. The lab translates what an older Legends reports (Lab._bro, Lab.origins, TalentWatch),
and an old id in a condition or in a saved setting is translated when it is read. An id that has no new name comes back
as it is, also one of another mod.

Found by comparing the scripts of Legends 19.4.23 and 20.0.9: each pair has the same name, texts and excluded traits, or
stands in the same places (the Noble origin's third brother: legend_noble_2h, now legend_house_guard).
"""

# trait ids without "trait."
TRAITS = {
    "legend_beastslayers": "legend_natural_order",
    "legend_brothers_in_chains": "legend_united_in_chains",
    "legend_fear_dark": "legend_nyctophobia",
    "legend_gift_of_people": "legend_charming",
    "legend_heavy": "legend_lumbering",
    "legend_inquisition_disciple": "legend_disciple_of_the_inquisition",
    "legend_intensive_training_trait": "legend_intensive_training",
    "legend_lw_relationship": "legend_lone_wolf_relationship",
    "legend_natural": "legend_talented",
    "legend_rotten_flesh": "legend_rotting_flesh",
    "noble_killer": "legend_noble_killer",
    "undead_killer": "legend_undead_killer",
}

BACKGROUNDS = {
    "background.bladedancer": "background.legend_bladedancer",
    "background.legend_commander_witch": "background.legend_seer",
    "background.legend_crusader": "background.legend_commander_crusader",
    "background.legend_guildmaster": "background.legend_guild_master",
    "background.legend_lonewolf": "background.legend_lone_wolf",
    "background.legend_noble_2h": "background.legend_house_guard",
    "background.legend_noble_ranged": "background.legend_arbalester",
    "background.legend_noble_shield": "background.legend_foot_soldier",
    "background.legend_peddler_commander": "background.legend_commander_peddler",
    "background.legend_ranger": "background.legend_warden",
    "background.legend_warlock_summoner": "background.legend_reanimator",
}

# the origins' script names, as the new-campaign menu holds them
SCENARIOS = {
    "legend_random_3_scenario": "legends_random_3_scenario",
    "legend_random_party_scenario": "legends_random_party_scenario",
    "legend_random_solo_scenario": "legends_random_solo_scenario",
    "legend_risen_legion_scenario": "legends_risen_legion_scenario",
}


def trait(trait_id):
    """The newest id of a trait (without "trait.")."""
    return TRAITS.get(trait_id, trait_id)


def background(background_id):
    """The newest id of a background (with "background.")."""
    return BACKGROUNDS.get(background_id, background_id)


def scenario(script):
    """The newest script name of an origin."""
    return SCENARIOS.get(script, script)
