"""Building the catalog (bbseed/catalog.py) with stand-ins for the lab, and threads for its worker processes: what an error
in one origin does, and what a worker that dies does."""
import threading
import time

import pytest

from bbseed import catalog
from test_bbseed_search import ThreadContext

ORIGINS = [["trader_scenario", "scenario.trader", "Trading Caravan"], ["raiders_scenario", "scenario.raiders", "Raiders"],
           ["militia_scenario", "scenario.militia", "Peasant Militia"], ["tutorial_scenario", "scenario.tutorial", "Tutorial"]]


class CatalogLab:
    def __init__(self, profile=None, mod_settings=None):
        self.started_over = 0

    def origins(self):
        return [tuple(o) for o in ORIGINS]

    def info(self):
        return {"game_version": "1.5.2.3"}

    def watch_rolls(self):
        return self

    def start_over(self):
        self.started_over += 1


class Watch:
    def __init__(self, lab):
        self.lab = lab


@pytest.fixture
def build(monkeypatch, tmp_path):
    """build(workers) with the stand-ins; gives (catalog or None, events). It stops waiting after 8 seconds."""
    from types import SimpleNamespace

    import bbseed.lab
    import bbseed.talents
    import bbseed.traits
    monkeypatch.setattr(catalog.profiles, "get", lambda *args, **kwargs: ([], "1.5.2.3"))
    monkeypatch.setattr(catalog, "path", lambda *args: tmp_path / "catalog.json")
    monkeypatch.setattr(catalog, "mp", SimpleNamespace(get_context=lambda kind: ThreadContext))
    monkeypatch.setattr(bbseed.lab, "Lab", CatalogLab)
    monkeypatch.setattr(bbseed.talents, "TalentWatch", Watch)
    monkeypatch.setattr(bbseed.talents, "survey", lambda watch, script: {"slots": [], "sizes": [2]})
    monkeypatch.setattr(bbseed.traits, "tooltips", lambda lab: {"brave": {}})

    def run(workers=2):
        events, end = [], time.time() + 8
        found = catalog.build("legends", workers=workers, on_event=lambda kind, payload: events.append((kind, payload)),
                              should_stop=lambda: time.time() > end)
        assert time.time() < end, "the build waited for ever"
        return found, events
    return run


@pytest.mark.core
def test_a_catalog_has_every_origin_but_the_tutorial(build):
    found, events = build()
    assert set(found["talents"]) == {"trader_scenario", "raiders_scenario", "militia_scenario"}
    assert found["version"] == catalog.CATALOG_VERSION == 8 and found["traits"] == {"brave": {}}
    assert [kind for kind, _payload in events].count("origin") == 3
    assert catalog.load("legends") == found


@pytest.mark.dirty
def test_an_error_in_one_origin_stays_with_that_origin(build, monkeypatch):
    from bbseed import talents
    from bbseed.lab import LabError
    labs = []

    def survey(watch, script):
        if script == "raiders_scenario":
            labs.append(watch.lab)
            raise KeyError("background.raider")
        if script == "militia_scenario":
            raise LabError("seed '1', origin 'militia_scenario': the index 'x' does not exist")
        return {"slots": [], "sizes": [2]}
    monkeypatch.setattr(talents, "survey", survey)
    found, events = build(workers=1)
    assert found["talents"]["trader_scenario"]["sizes"] == [2]
    assert found["talents"]["raiders_scenario"]["error"] == "KeyError: 'background.raider'"
    assert found["talents"]["militia_scenario"]["error"].startswith("seed '1', origin 'militia_scenario': ")
    assert "fatal" not in [kind for kind, _payload in events]
    assert labs[0].started_over == 2, "the next origin starts on a new world state"


@pytest.mark.dirty
@pytest.mark.parametrize("dies", ["before the origins", "with an origin in its hands"])
def test_a_worker_that_dies_without_a_word_ends_the_build(build, monkeypatch, dies):
    from bbseed import talents
    real, taken = catalog._worker, threading.Event()

    def worker(index, profile, mod_settings, tasks, out):
        if dies == "before the origins":
            return
        if index == 1:
            assert tasks.get() is not None
            taken.set()
            return
        real(index, profile, mod_settings, tasks, out)
    monkeypatch.setattr(catalog, "_worker", worker)
    monkeypatch.setattr(talents, "survey", lambda watch, script: {"slots": [], "sizes": [2] if taken.wait(5) else []})
    found, events = build()
    assert found is None
    fatal = [payload for kind, payload in events if kind == "fatal"]
    assert len(fatal) == 1 and fatal[0].startswith("A catalog process ended without a result")


@pytest.mark.dirty
def test_a_game_whose_stars_cannot_be_watched_is_a_fatal(build, monkeypatch):
    from bbseed import talents

    def watch(lab):
        raise ValueError("the index 'fillTalentValues' does not exist")
    monkeypatch.setattr(talents, "TalentWatch", watch)
    found, events = build()
    assert found is None
    assert [payload for kind, payload in events if kind == "fatal"] == [
        "ValueError: the index 'fillTalentValues' does not exist"]
