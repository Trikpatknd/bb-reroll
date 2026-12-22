"""Legends 20 as the running game has it. On 2026-12-22 the game (1.5.2.3, Legends 20.0.9, MSU 1.9.0, Modern Hooks 0.7.0)
started campaigns of every origin and logged brothers, maps, starts and shops (bb_seedlab MODLOG "LEGENDS 20 IN THE GAME").
BB Reroll gives the same for all of them. The values here are rows of that log (default Mod Options). The game folder is the
one of the fixture `legends20_folder` (conftest.py); skipped without Legends 20 there."""
import pytest

from bbseed import trade

pytestmark = pytest.mark.xdist_group("labs20_log")      # a worker of its own beside test_legends20_game.py: these take minutes
TRAINING = "legend_intensive_training"          # every recruit of Legends has it
GAME_BROTHERS = {
    ("7900000017", "trader_scenario"): [
        ("Amr Ibn Sabti", "legend_commander_peddler", ["player", "cocky", "quick"]),
        ("Mauger", "caravan_hand", ["teamplayer", "hesitant"])],
    ("7900000019", "legends_beggar_scenario"): [
        ("Avin", "legend_commander_beggar", ["player", "spartan", "legend_predictable"])],
    ("OJYIEZHQGH", "legends_noble_scenario"): [
        ("Sir Yates", "legend_commander_noble", ["player", "legend_noble_killer", "drunkard"]),
        ("Conan", "legend_foot_soldier", ["determined", "greedy", "optimist"]),
        ("Wolfard", "legend_house_guard", ["fat", "huge", "gluttonous"]),
        ("Yvon", "legend_foot_soldier", ["legend_pragmatic", "loyal", "legend_slack"]),
        ("Folki", "servant", ["survivor", "old", "loyal", "lucky"]),
        ("Armand", "legend_arbalester", ["legend_predictable", "teamplayer", "legend_sureshot"])],
    ("7600000108", "legends_troupe_scenario"): [
        ("Anstrude the Fascinating", "legend_illusionist", ["hate_beasts", "hesitant"]),
        ("Alboin", "minstrel", ["deathwish", "legend_nyctophobia"]),
        ("Avelina", "minstrel", ["night_owl", "tiny"]),
        ("Yves", "juggler", ["hate_beasts", "pessimist"])],
}


@pytest.mark.core
def test_the_brothers_are_the_games(legends20_lab):
    for (seed, origin), wanted in GAME_BROTHERS.items():
        roster = legends20_lab.roster(seed, origin)
        assert [(b["name"], b["background"], b["traits"]) for b in roster] == \
            [(name, "background." + background, [TRAINING] + traits) for name, background, traits in wanted], origin


def _speeds(data):
    """{(terrain type, on a road): the company's speed in pixels per second} as trade.tile_seconds has it."""
    from bbseed.mapgen import TERRAIN_CHARS
    seconds = [trade.tile_seconds({"terrain": TERRAIN_CHARS, "roads": road * len(TERRAIN_CHARS), "trade": data})
               for road in ".1"]
    return {(i, on == 1): round(trade.TILE_PIXELS / s, 4)
            for on, row in enumerate(seconds) for i, s in enumerate(row) if s is not None}


@pytest.mark.core
@pytest.mark.slow
def test_a_map_and_its_prices_are_the_games(legends20_lab):
    """The Noble's start: one house does not like the company (a relation of 0), and its brothers haggle a little."""
    out = legends20_lab.world_map("OJYIEZHQGH", "legends_noble_scenario", stop_at="spawn", blackmarket=0, trade=True)["map"]
    assert out["start"] == [50, 96]
    assert [(t["name"], t["x"], t["y"]) for t in out["towns"]] == [
        ("Strande", 16, 36), ("Heiligort", 70, 40), ("Tiefenforst", 61, 81), ("Tiefenmark", 27, 73), ("Grafenhain", 38, 48),
        ("Hochgrube", 78, 53), ("Dunkeltal", 44, 59), ("Brookstadt", 8, 78), ("Grafenstadt", 49, 75),
        ("Grunenbach", 9, 102), ("Wolkenstein", 80, 92), ("Oberwallheim", 43, 99), ("Thalburg", 49, 161),
        ("Marschburg", 14, 119), ("Bruchburg", 56, 115), ("Gerholm", 80, 158), ("Schanzberg", 7, 61), ("Al-Anwar", 105, 25),
        ("Quadim", 79, 16), ("Karrakan", 52, 12)]
    data = out["trade"]
    towns, company, consts = data["towns"], data["company"], data["consts"]
    assert company["barter"] == pytest.approx(0.015) and company["stock"] == 2
    assert [(t["price_mult"], t["buy_mult"], t["sell_mult"]) for t in towns[1:4]] == [
        pytest.approx((0.98, 0.9653, 0.9947)), pytest.approx((1.11, 1.38885, 0.82215)), pytest.approx((1.28, 1.5563, 0.9947))]
    dyes = data["goods"]["trade/dies_item"]
    assert consts["OriginIsMaker"] and trade.buy_price(dyes, towns[1], 1.0, company, consts) == 169
    sells = [trade.sell_price(dyes, town, company, consts) for town in towns]
    del sells[1]                # what Heiligort pays for the dyes of another town: the game's dyes were from Heiligort
    assert sells == [175, 145, 175, 224, 134, 150, 229, 175, 132, 150, 132, 193, 213, 165, 188, 181, 229, 218, 229]
    speeds = _speeds(data)
    assert {k: speeds[k] for k in ((16, False), (17, False), (4, False), (18, True), (17, True), (9, False), (14, False))} \
        == pytest.approx({(16, False): 37.5, (17, False): 56.25, (4, False): 48.75, (18, True): 101.25, (17, True): 84.375,
                          (9, False): 19.5, (14, False): 68.625}, abs=1e-3)


@pytest.mark.core
@pytest.mark.slow
def test_the_caravans_professions_are_the_games(legends20_lab):
    """The Trading Caravan of Legends 20 starts with "Friends in the right places" (a chance of 0.85 for a third item of a
    good). What the professions do stays in the lab's world: the next roster is the same."""
    fresh = legends20_lab.roster("7900000019", "legends_beggar_scenario")
    out = legends20_lab.world_map("7900000017", "trader_scenario", stop_at="spawn", blackmarket=0, trade=True)["map"]
    eng = legends20_lab.lab.eng
    effects = eng.vm.compile("return ::World.Assets.m.ProfessionEffect;", "effects").invoke(eng.root, ()).d
    assert {k: v for k, v in effects.items() if v} == pytest.approx({"LegendFriendsInRightPlaces": 0.85, "LegendScouting": 1})
    assert legends20_lab.roster("7900000019", "legends_beggar_scenario", fresh=False) == fresh
    assert out["start"] == [20, 136]
    data = out["trade"]
    assert (data["company"]["barter"], data["company"]["stock"]) == pytest.approx((0.033, 2.85))
    assert [(t["price_mult"], t["buy_mult"], t["sell_mult"]) for t in data["towns"][1:4]] == [
        pytest.approx((1.11, 1.07337, 1.14663)), pytest.approx((1.31, 1.26677, 1.35323)),
        pytest.approx((1.28, 1.23776, 1.32224))]
    speeds = _speeds(data)
    assert {k: speeds[k] for k in ((18, False), (17, False), (2, False), (2, True))} == pytest.approx(
        {(18, False): 76.875, (17, False): 57.0, (2, False): 91.875, (2, True): 137.8125}, abs=1e-3)


@pytest.mark.core
@pytest.mark.slow
@pytest.mark.parametrize("seed, fort, tile, loop, names", [
    ("7900000033", 11, (69, 52), 1, ["Ademar", "Manegold the Worm", "Bertram"]),
    ("JDEMFFECYM", 13, (64, 125), 32, ["Meginulf", "Asbjorn", "Ageric the Runner"])])
def test_the_deserters_start_is_the_games(legends20_lab, seed, fort, tile, loop, names):
    out = legends20_lab.world_map(seed, "deserters_scenario", stop_at="spawn", blackmarket=0)
    spawn = out["spawn"]
    assert (spawn["fort"], tuple(spawn["tile"]), spawn["loop"]) == (fort, tile, loop)
    assert [b["name"] for b in out["roster"]] == names
