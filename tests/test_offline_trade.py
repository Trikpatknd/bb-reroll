"""The towns' trade data read from the lab (bbseed/trade.py read_trade), pinned to what the real game had.

On 2026-11-12 the game (1.5.2.3, Legends 19.4.22, MSU 1.9.0, Modern Hooks 0.6.0) started 20 Trader campaigns
(7430000000..019, map jobs, black-market counter 0) with the player's Map Options 55/38/85/24/4/yes/yes and logged
every town's price mults, attached locations and marketplace entries (bb_seedlab MODLOG "TRADE DATA OF THE TOWNS"):
the lab equals the game on all 20 maps, and on 20 maps of the base game. The values here are the game's log rows. The
Trading Caravan's barter was 0.033 (job 0) and 0.0363 (job 7, a second brother with barter).

Whole maps (one spawn run each, ~15 s): every test is slow (--full). Skips unless the setup is installed.
"""
import pytest

from bbseed import profiles

FOUND = profiles.installed_summary()
HAVE_GAME = FOUND is not None and FOUND["game_version"] == "1.5.2.3"
HAVE_LEGENDS = HAVE_GAME and any("mod_legends-19.4.22" in m for m in FOUND["mods"]) \
    and any("1.9.0" in m for m in FOUND["mods"])

# the in-game batch's Mod Options
MAP_OPTIONS = {"mod_legends:LandRatio": 55, "mod_legends:Water": 38, "mod_legends:Snowline": 85,
               "mod_legends:Settlements": 24, "mod_legends:Factions": 4, "mod_legends:StackCitadels": True,
               "mod_legends:AllTradeLocations": True}
RUNS = {}


def mults(row):
    """What the shops of a town add to a price for the company: (when it buys, when it sells), without the price mult."""
    return round(row["buy_mult"] / row["price_mult"], 4), round(row["sell_mult"] / row["price_mult"], 4)


def relation_prices(rows):
    """The amounts that the relation to its owner adds to a town's buy mult and takes from its sell mult (a company
    without barter), and how many towns have each."""
    import collections
    out = collections.Counter()
    for row in rows:
        more, less = row["buy_mult"] - row["price_mult"], row["price_mult"] - row["sell_mult"]
        assert more == pytest.approx(less, abs=1e-5)
        out[round(more, 3) + 0.0] += 1
    return dict(out)


@pytest.fixture(scope="module")
def trade_maps():
    """seed|origin -> the map summary of a stop_at="spawn" run with trade=True, built on first use."""
    if not HAVE_LEGENDS:
        pytest.skip("Battle Brothers 1.5.2.3 with Legends 19.4.22 + MSU 1.9.0 is not installed")
    from bbseed.lab import Lab, big_stack
    from bbseed.search import checked_world_map
    lab = big_stack(lambda: Lab(None, MAP_OPTIONS))

    def get(seed, origin="trader_scenario"):
        key = seed + "|" + origin
        if key not in RUNS:
            RUNS[key] = big_stack(lambda: checked_world_map(lab, seed, origin, stop_at="spawn", blackmarket=0,
                                                            trade=True))["map"]
        return RUNS[key]
    return get


@pytest.mark.core
@pytest.mark.slow
def test_trade_matches_game_7430000000(trade_maps):
    summary = trade_maps("7430000000")
    data = summary["trade"]
    assert len(data["towns"]) == len(summary["towns"])
    assert summary["towns"][0]["name"] == "Schiffbauen"
    town = data["towns"][0]
    assert (town["price_mult"], town["buy_mult"], town["sell_mult"]) == pytest.approx((1.07, 1.03469, 1.10531))
    assert town["shop"] == [["trade/amber_shards_item", 0, 1.0], ["trade/legend_seashells_item", 0, 1.0]]
    assert summary["towns"][1]["name"] == "Seedock"
    town = data["towns"][1]
    assert (town["price_mult"], town["buy_mult"], town["sell_mult"]) == pytest.approx((1.11, 1.07337, 1.14663))
    assert len(town["shop"]) == 4
    assert {mults(row) for row in data["towns"]} == {(0.967, 1.033)}, "every town likes the caravan the same"
    company = data["company"]
    assert company["barter"] == pytest.approx(0.033)
    assert (company["goods_buy"], company["goods_sell"], company["stock"], company["brothers"]) == (1.0, 1.0, 2, 2)
    good = data["goods"]["trade/amber_shards_item"]
    assert good["value"] > 0 and good["makers"] and good["name"]
    assert data["consts"]["BuyPriceNotProducedHere"] == pytest.approx(1.5)
    assert data["consts"]["SellPriceNotLocalCulture"] == pytest.approx(1.1)
    assert data["consts"]["OriginIsMaker"] is False, "a rule of Legends 20"


@pytest.mark.core
@pytest.mark.slow
def test_speed_table_legends(trade_maps):
    speed = trade_maps("7430000000")["trade"]["speed"]
    assert speed["terrain"][4] == pytest.approx(0.64)               # hills, Legends' table
    # the lab's Legends player party has 100 (the base game's player_party.create sets 105, and so does the lab on
    # Vanilla): NOT measured in the game; the routes' days are "about"
    assert speed["base"] == pytest.approx(100.0)
    assert speed["global"] == pytest.approx(0.75)
    assert speed["road"] == pytest.approx(1.5)
    assert speed["assets"] == pytest.approx([1.0] * len(speed["assets"]))


@pytest.mark.core
@pytest.mark.slow
def test_barter_second_brother_7430000007(trade_maps):
    data = trade_maps("7430000007")["trade"]
    assert data["company"]["barter"] == pytest.approx(0.0363)
    assert {mults(row) for row in data["towns"]} == {(0.9637, 1.0363)}


@pytest.mark.core
@pytest.mark.slow
def test_origin_assets_legends(trade_maps):
    data = trade_maps("7430000000", "beast_hunters_scenario")["trade"]
    assert {mults(row) for row in data["towns"]} == {(1.2, 0.8)}


@pytest.mark.core
@pytest.mark.slow
@pytest.mark.parametrize("origin, assets", [("trader_scenario", (0.9, 1.1)), ("beast_hunters_scenario", (1.1, 0.9))])
def test_origin_assets_vanilla(vanilla_lab, origin, assets):
    summary = vanilla_lab.world_map("7450000000", origin, stop_at="spawn", trade=True)["map"]
    assert {mults(row) for row in summary["trade"]["towns"]} == {assets}
    assert summary["trade"]["company"]["barter"] == 0.0
    assert summary["trade"]["speed"]["base"] == pytest.approx(105.0)
    assert summary["trade"]["speed"]["terrain"][4] == pytest.approx(0.65)


@pytest.mark.core
@pytest.mark.slow
def test_a_town_asks_more_when_its_owner_does_not_like_the_company(trade_maps, vanilla_lab):
    """settlement.getBuyPriceMult / getSellPriceMult: 0.006 per point of relation under 50, 0.003 per point over 50. The
    raiders start with a relation of 0 to two noble houses and 18 to some villages; one town likes the militia (90). The
    game logged such towns on Legends 20 (test_legends20_log.py)."""
    raiders = trade_maps("7430000000", "raiders_scenario")["trade"]
    assert raiders["company"]["barter"] == 0.0 and relation_prices(raiders["towns"]) == {0.0: 13, 0.192: 3, 0.3: 12}
    for origin, wanted in (("raiders_scenario", {0.0: 10, 0.192: 2, 0.3: 10}), ("militia_scenario", {-0.12: 1, 0.0: 21})):
        rows = vanilla_lab.world_map("7450000000", origin, stop_at="spawn", trade=True)["map"]["trade"]["towns"]
        assert relation_prices(rows) == wanted, origin
