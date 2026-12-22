"""Snapshot tests for origin_hardcoded_stars.summarize() (drives the GUI info
panel). Dict insertion order is preserved (Python 3.7+), so the rendered token
order is stable."""
import pytest

from bbreroll import origin_hardcoded_stars as ohs


@pytest.mark.core
def test_gladiators_snapshot():
    assert ohs.summarize("Gladiators") == (
        "Fixed stars (the seed cannot change them):\n"
        "  Brother 1: MSK 3, MDF 2, FAT 2\n"
        "  Brother 2: HP 3, FAT 2, RES 2\n"
        "  Brother 3: MSK 2, MDF 2, INIT 3"
    )


@pytest.mark.edge
def test_fully_rolled_snapshot():
    assert ohs.summarize("Davkul Cultists") == \
        "All 5 brothers get random stars."


@pytest.mark.edge
def test_origin_without_a_fixed_roster_snapshot():
    # Random Party rolls 4-6 brothers per seed
    assert ohs.summarize("Random Party") == \
        'The brothers of Random Party change with the seed.'


@pytest.mark.core
def test_partial_lists_rolled_slots():
    # Escaped Slaves: slots 1 & 3 hardcoded, 2/4/5 rolled.
    out = ohs.summarize("Escaped Slaves")
    assert out.startswith("Fixed stars (the seed cannot change them):")
    assert "Brother 1: RES 3, MSK 1, RDF 3" in out
    assert "Brother 3: INIT 2, RES 2, RSK 2" in out
    assert "Brothers 2, 4, 5: random stars." in out


@pytest.mark.edge
def test_brothers_without_stars():
    """Legends 20 gives the brothers of the Risen Legion no stars; without a version the newest Legends counts."""
    assert ohs.summarize("Risen Legion", "20.0.9") == "The brothers of Risen Legion get no stars."
    assert ohs.summarize("Risen Legion") == ohs.summarize("Risen Legion", "20.0.9")
    assert ohs.summarize("Risen Legion", "19.4.22") == "All 8 brothers get random stars."
    assert "Brother 2: HP 2, MDF 1, RDF 1, and random stars" in ohs.summarize("The Cabal", "20.0.9")
    assert "Brother 2: MDF 2, RDF 1, and random stars" in ohs.summarize("The Cabal", "19.4.22")


@pytest.mark.dirty
def test_unknown_origin_message():
    assert "no data" in ohs.summarize("Nonexistent")
