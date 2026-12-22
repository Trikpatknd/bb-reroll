"""Integrity checks for the per-origin hardcoded-stars catalog and its
agreement with the GUI's ORIGINS list (bbreroll/offline_origins.py)."""
import pytest

from bbreroll import offline_origins
from bbreroll import origin_hardcoded_stars as ohs

VALID_STATS = {"hp", "fat", "res", "init", "msk", "rsk", "mdf", "rdf"}
# Hard-disabled scenarios (isValid() == false) that must never be offered.
DISABLED = {"Build your own", "Druid [Legacy]", "Horse Party", "Mage"}


def _gui_origins():
    return offline_origins.ORIGINS


@pytest.mark.core
def test_catalog_has_expected_count():
    # 14 vanilla Legends-hooked + 21 Legends-added (Legends 19.4.22) + Beggar (the name of Legends 20)
    assert len(ohs.ORIGIN_HARDCODED_STARS) == 36


@pytest.mark.core
def test_slot_keys_and_values_valid():
    for origin, slots in ohs.ORIGIN_HARDCODED_STARS.items():
        assert isinstance(slots, list), origin
        for i, slot in enumerate(slots, 1):
            assert isinstance(slot, dict), f"{origin} slot {i}"
            for stat, val in slot.items():
                assert stat in VALID_STATS, f"{origin} slot {i}: bad stat {stat!r}"
                assert isinstance(val, int) and 1 <= val <= 3, \
                    f"{origin} slot {i}: {stat} out of range ({val})"


@pytest.mark.core
def test_catalog_matches_gui_origins():
    gui_names = [name for name, _count in _gui_origins()]
    assert set(gui_names) == set(ohs.ORIGIN_HARDCODED_STARS), \
        "ORIGINS and ORIGIN_HARDCODED_STARS keys must match exactly"
    for name in DISABLED:
        assert name not in gui_names


@pytest.mark.core
def test_slot_count_matches_gui_bro_count():
    """For origins with a fixed bro count in the dropdown, the catalog should
    list exactly that many slots."""
    counts = {name: count for name, count in _gui_origins()}
    for origin, slots in ohs.ORIGIN_HARDCODED_STARS.items():
        count = counts.get(origin)
        if count is None:
            continue  # Random Party: 4-6 bros, rolled per seed
        assert len(slots) == count, f"{origin}: catalog has {len(slots)} slots, dropdown says {count}"


@pytest.mark.core
def test_two_origins_have_other_stars_on_legends_20():
    """From the catalogs of 19.4.22 and 20.0.9: all other fixed stars are the same."""
    assert set(ohs.LEGENDS_20) == {"The Cabal", "Risen Legion"}
    assert ohs.slots("The Cabal", "19.4.22")[1] == {"mdf": 2, "rdf": 1}
    assert ohs.slots("The Cabal", "20.0.9")[1] == {"hp": 2, "mdf": 1, "rdf": 1}
    assert ohs.slots("The Cabal", "20.0.9")[0] == ohs.slots("The Cabal", "19.4.22")[0]
    assert ohs.slots("Gladiators", "20.0.9") == ohs.ORIGIN_HARDCODED_STARS["Gladiators"] == ohs.slots("Gladiators", "19.4.22")
    assert ohs.slots("Risen Legion", "19.4.22") == [{}] * 8 and ohs.slots("Risen Legion", "20.0.9") == [None] * 8
    for origin, slots in ohs.LEGENDS_20.items():
        assert len(slots) == offline_origins.COUNTS[origin], origin
    assert ohs.slots("Nonexistent", "20.0.9") is None


@pytest.mark.core
def test_every_origin_has_a_scenario_script_and_a_brother_count():
    assert [name for name, _count in _gui_origins()] == list(offline_origins.SCENARIO)
    assert offline_origins.COUNTS["Peasant Militia"] == 12 and offline_origins.COUNTS["Random Party"] is None
