"""What talent stars an origin's brothers can get at all.

Every recruit's stars come from the player's fillTalentValues(): it picks stats that have no
star yet and that the background does not exclude, and gives each pick 1, 2 or 3 stars
(60 / 30 / 10 %, in the base game and in Legends). On top of that an origin or a background
can set stars itself, before the roll (Legends' Berserker: melee skill 3 and hitpoints 3, then
two forced picks) or after it, overwriting what was rolled (vanilla's A New Company, Legends'
Inquisition). So for each brother slot:

  rolled     stats the roll can give stars to: each of them can reach 3
  fixed      stars the origin's code sets, the same on every seed
  most       how many stats can have stars at the same time
  picks      how many of those the roll chooses

are facts of the scripts, not of luck. They are found by rolling a few seeds with
fillTalentValues wrapped: the wrapper records, for every call, the talents before and after
and what the call could choose from (stats without a star, minus the background's excluded
talents and, in Legends, the stats undead recruits cannot get; Legends' pick weights are never
0). A call whose picks survive to the final roster tells which stats the roll could have
starred; a call the origin overwrites afterwards tells nothing. More seeds are rolled only to
see every background an origin can give a slot.

The backgrounds a slot can get come the same way: the origin hands setStartValuesEx() a list of
backgrounds (script names; Legends 20: the numbers of ::Legends.Background) and it picks one with
one draw. The wrapper records that list; when the
recruit's final background is the one that call picked, the list is the slot's whole choice on
that seed (an origin that picks from different lists on different seeds, like Legends' Random
Party with its rare second list, shows each list only on the seeds that used it).
"""
from . import legends_ids
from .sq.runtime import tostring

STATS = ("hp", "fat", "res", "init", "msk", "rsk", "mdf", "rdf")

# One log entry per fillTalentValues call: [entity, talents before, talents after, excluded talents,
# pick weights (Legends) or null, zombie?, skeleton?]. Vanilla's version takes no arguments,
# Legends' takes (_num, _force): pass them on as they come. A skeleton has the flag PlayerSkeleton
# in Legends 19 and is a legend_player_legion in Legends 20.
# setStartValuesEx: one entry per call, [entity, the backgrounds it could pick from (null: not a
# list), the background id the recruit has after it]. It reads, it draws nothing.
# vargv[0]: the player class and the copies derived classes hold.
_WRAP = """
if (!("BBR_TalentLog" in ::getroottable()))
{
    ::BBR_TalentLog <- [];
    ::BBR_BackgroundLog <- [];
}
foreach (c in vargv[0])
{
    if ("BBR_BackgroundWrapped" in c) continue;
    local start = c.setStartValuesEx;
    c.BBR_BackgroundWrapped <- true;
    c.setStartValuesEx <- function (...)
    {
        local list = vargv.len() > 0 && typeof vargv[0] == "array" ? clone vargv[0] : null;
        local args = [this];
        args.extend(vargv);
        local ret = start.acall(args);
        local background = this.getBackground();
        ::BBR_BackgroundLog.push([this, list, background != null ? background.getID() : null]);
        return ret;
    };
}
local kinds = "MSU" in ::getroottable() && "isKindOf" in ::MSU;
foreach (c in vargv[0])
{
    if ("BBR_TalentWrapped" in c) continue;
    local fill = c.fillTalentValues;
    c.BBR_TalentWrapped <- true;
    c.fillTalentValues <- function (...)
    {
        local before = clone this.m.Talents;
        local background = this.getBackground();
        local excluded = background != null ? clone background.getExcludedTalents() : [];
        local weights = "StarWeights" in this.m ? clone this.m.StarWeights : null;
        local flags = this.getFlags();
        local skeleton = flags.has("PlayerSkeleton") || (kinds && ::MSU.isKindOf(this, "legend_player_legion"));
        local args = [this];
        args.extend(vargv);
        local ret = fill.acall(args);
        ::BBR_TalentLog.push([this, before, clone this.m.Talents, excluded, weights, flags.has("PlayerZombie"), skeleton]);
        return ret;
    };
}
"""
# Per recruit, in roster order: [his fillTalentValues calls, his last setStartValuesEx call as
# [list, background id after it] or null].
_TAKE = """
local out = [];
foreach (bro in ::World.getPlayerRoster().getAll())
{
    local calls = [];
    foreach (e in ::BBR_TalentLog)
        if (e[0] == bro) calls.push(e.slice(1));
    local pick = null;
    foreach (e in ::BBR_BackgroundLog)
        if (e[0] == bro) pick = e.slice(1);
    out.push([calls, pick]);
}
::BBR_TalentLog.clear();
::BBR_BackgroundLog.clear();
return out;
"""
# [[background id, name]] for backgrounds as setStartValuesEx takes them: script names, or Legends 20's numbers (a new
# background instance each).
_NAMES = """
local out = [];
foreach (b in vargv[0])
{
    b = typeof b == "integer" ? ::Legends.Backgrounds.new(b) : ::new("scripts/skills/backgrounds/" + b);
    out.push([b.getID(), b.getName()]);
}
return out;
"""

# Legends' fillTalentValues skips these for undead recruits
_ZOMBIE_SKIPS = ("res", "fat", "init")
_SKELETON_SKIPS = ("res", "fat", "hp")


def _pad(talents, n):
    talents = list(talents)
    return talents + [0] * (n - len(talents))


def analyse(calls, stars, index):
    """One recruit: (rolled, fixed, can_roll).

    calls: [(before, after, excluded, weights, zombie, skeleton)] of every fillTalentValues call
    on this recruit; stars: {stat: final stars}; index: {stat: position in the talents array}.
    A call survives when every pick it made is still there in the final stars; when the origin
    sets stars after the roll, the roll's other picks are gone (a pick that equals what the
    origin sets is a coincidence, not a rolled star).
    rolled / fixed: the final stars split into those a surviving call made (and no later call
    changed) and those the origin's or background's code set.
    can_roll: the stats a surviving call could have starred instead — every stat it could
    choose from that the code did not fix afterwards."""
    n = len(index)
    final = [0] * n
    for stat, value in stars.items():
        final[index[stat]] = value
    surviving, last = [], {}
    for call in calls:
        before, after = _pad(call[0], n), _pad(call[1], n)
        picked = [i for i in range(n) if after[i] != before[i]]
        survives = bool(picked) and all(final[i] == after[i] for i in picked)
        for i in picked:
            last[i] = after[i] if survives else None
        if survives:
            surviving.append((before, call[2], call[3], call[4], call[5]))
    rolled, fixed = {}, {}
    for stat, value in stars.items():
        if value:
            (rolled if last.get(index[stat]) == value else fixed)[stat] = value
    can_roll = set()
    for before, excluded, weights, zombie, skeleton in surviving:
        skips = set(_ZOMBIE_SKIPS if zombie else ()) | set(_SKELETON_SKIPS if skeleton else ())
        for stat, i in index.items():
            if (before[i] == 0 and i not in excluded and stat not in skips and stat not in fixed
                    and (weights is None or i >= len(weights) or weights[i] > 0)):
                can_roll.add(stat)
    return rolled, fixed, can_roll


class SlotFacts:
    """What one brother slot of an origin showed over the samples.

    Fixed stars are the ones with the same value on every sample: a rolled star repeating on
    every seed is next to impossible (a pick has ~1 in 6 chances to be a given stat at a given
    level), while telling them apart call by call fails when an origin writes a star the roll
    happened to make already (Legends' Ranger sets MSK 2 / HP 2 after the roll, keeping the rest).
    Which stats the roll can star comes from the calls themselves (analyse(): can_roll)."""

    def __init__(self):
        self.samples = 0
        self.can_roll = set()          # stats a surviving roll could star
        self.values = {s: set() for s in STATS}    # final stars seen per stat
        self.starred = []              # per sample: the stats with stars
        self.backgrounds = set()
        self.spread = set()            # stats whose base roll has a range (rolls.py): the seed moves them
        self.lists = set()             # the background lists the slot picked from (frozensets of ids)
        self.listed = 0                # samples whose background came from a recorded list

    def add(self, background, stars, can_roll, rolls=None, pool=None):
        """pool: the background ids the slot picked from on this seed (None: not known)."""
        self.samples += 1
        self.backgrounds.add(background)
        if pool and background in pool:
            self.lists.add(frozenset(pool))
            self.listed += 1
        self.can_roll.update(can_roll)
        for stat, r in (rolls or {}).items():
            if r["hi"] > r["lo"]:
                self.spread.add(stat)
        for stat in STATS:
            self.values[stat].add(stars.get(stat, 0))
        self.starred.append(frozenset(s for s in STATS if stars.get(s)))

    def _fixed(self):
        return {s: next(iter(v)) for s, v in self.values.items() if len(v) == 1 and next(iter(v)) > 0}

    def signature(self):
        """What the samples taught so far (a new background alone teaches nothing)."""
        return (frozenset(self.can_roll), tuple(sorted(self._fixed().items())),
                frozenset(len(s) for s in self.starred))

    def summary(self):
        """{"samples", "most" / "least": stats with stars, "picks": most stars besides the fixed
        ones, "max": {stat: highest stars possible}, "fixed": {stat: stars} the same on every
        seed, "rolled": [stats the roll can star], "backgrounds": [ids seen], "varied": does the
        background change from seed to seed (then the facts are only what the samples showed),
        "spread": [stats whose base roll the seed can move] (empty without roll data),
        "choices": [background ids the slot can get], "choices_exact": every sample picked its
        background from a recorded list (else "choices" may miss some)}"""
        fixed = self._fixed()
        rolled = [s for s in STATS if s in self.can_roll and s not in fixed]
        top = {s: 3 if s in rolled else max(self.values[s]) for s in STATS}
        choices = set(self.backgrounds).union(*self.lists)
        return {"samples": self.samples, "most": max(len(s) for s in self.starred),
                "least": min(len(s) for s in self.starred),
                "picks": max(len(s - fixed.keys()) for s in self.starred), "max": top, "fixed": fixed,
                "rolled": rolled, "backgrounds": sorted(self.backgrounds), "varied": len(choices) > 1,
                "spread": [s for s in STATS if s in self.spread], "choices": sorted(choices),
                "choices_exact": self.listed == self.samples}


def share_lists(slots):
    """Brothers that picked from the same background list come from the same code (Legends'
    Random Party rolls each brother in one loop, from a common list or, 1 time in 100, a second
    one): each of them can get what any of them picked from. Changes the SlotFacts in place."""
    changed = True
    while changed:
        changed = False
        for a in slots:
            for b in slots:
                if a is not b and a.lists & b.lists and not b.lists >= a.lists:
                    b.lists |= a.lists
                    changed = True


class TalentWatch:
    """A lab whose recruits report which of their stars were rolled. Call inside big_stack()."""

    def __init__(self, lab):
        self.lab = lab
        eng = lab.eng
        cls = eng.class_table("scripts/entity/tactical/player")
        from .rolls import _copies
        players = [cls] + _copies(eng, cls.get("ClassName"))
        eng.vm.compile(_WRAP, "talents_wrap").invoke(eng.root, (players,))
        self._take = eng.vm.compile(_TAKE, "talents_take")
        self._names = eng.vm.compile(_NAMES, "talents_background_names")
        self._ids = {}                  # background script or number -> id
        self.names = {}                 # background id -> name

    def _pool(self, backgrounds):
        """The background ids of a list of background scripts or, in Legends 20, background numbers."""
        backgrounds = [b if type(b) is int else tostring(b) for b in backgrounds]
        new = [b for b in dict.fromkeys(backgrounds) if b not in self._ids]
        if new:
            for b, (bid, name) in zip(new, self._names.invoke(self.lab.eng.root, (new,))):
                bid = self._ids[b] = legends_ids.background(tostring(bid))
                self.names.setdefault(bid, _plain_name(tostring(name)))
        return [self._ids[b] for b in backgrounds]

    def roll(self, seed, origin, loop=None, stop_after=None):
        """(roster, [(rolled, fixed, can_roll) per recruit], [background ids each recruit picked
        from, or None, per recruit]). loop: for Deserters only, how many times its start loop runs (the roster
        depends on it: Lab.deserters_start). stop_after: as in Lab.roster, here only to look (it must answer False)."""
        if loop is None:
            roster, taken = self.lab.roster(seed, origin, fresh=False, probe=self._take, stop_after=stop_after)
        else:
            found = self.lab.deserters_start(seed, loop, fresh=False, probe=self._take)
            roster, taken = found["roster"], found["probe"]
        index = self.lab.attr_index
        out, pools = [], []
        for bro, (bro_calls, pick) in zip(roster, taken):
            plain = [(list(c[0]), list(c[1]), list(c[2]), None if c[3] is None else list(c[3]), c[4], c[5])
                     for c in bro_calls]
            out.append(analyse(plain, bro["stars"], index))
            pool = None
            if pick is not None and pick[0] is not None and legends_ids.background(tostring(pick[1])) == bro["background"]:
                pool = self._pool(pick[0])
            pools.append(pool)
            self.names.setdefault(bro["background"], _plain_name(bro["background_name"] or bro["background"]))
        return roster, out, pools


def _plain_name(name):
    """'Background: Hedge Knight' -> 'Hedge Knight'."""
    name = str(name)
    return name[len("Background: "):] if name.startswith("Background: ") else name


def survey_seeds():
    """The seeds a survey rolls: fixed, so the same game gives the same answer."""
    n = 0
    while True:
        yield str(4000000000 + n * 7919)
        n += 1


# Deserters' recruits depend on the map through the length N of its start loop (Lab.deserters_start), so a survey of
# it rolls each seed with an N of its own: the N values of the 400 whole maps of stage 2 C2 Task 1 (200 Legends maps
# with the player's Map Options, 200 Vanilla maps; bb_seedlab MODLOG "DESERTERS IN THE LAB"): the middle of each
# twelfth of the sorted values (1, 4, 7, 10, 14, 18, 25, 34, 42, 56, 80, 132) and the two largest tails (181, 197).
# The recruits' kind of stars does not change with N, only the stream they draw from, so a spread is enough.
DESERTERS_SCRIPT = "deserters_scenario"
DESERTERS_LOOPS = (1, 4, 7, 10, 14, 18, 25, 34, 42, 56, 80, 132, 181, 197)
FINAL_SAMPLES = 40          # rosters that decide final_from for an origin with 2 or more brothers


def _final_part(bro):
    """What a condition reads of a brother (search.slot_failure): it must not change once he is complete."""
    return (bro["stars"], sorted(bro["traits"]), bro["background"],
            {stat: r["tier"] for stat, r in (bro.get("rolls") or {}).items()})


class FinalWatch:
    """Compares, over several rosters of one origin, each brother's view at the moment he is complete with the finished
    roster. final_from(): the first slot whose view is final and stays final for all later slots. An origin that changes a
    brother later (Legends' Militia adds traits) or whose brother cannot be read yet (Gladiators) has a later slot."""

    def __init__(self):
        self.bad, self.views, self.size = set(), [], 0

    def look(self, slot, bro):
        self.views.append((slot, bro))
        return False

    def finish(self, roster):
        self.size = max(self.size, len(roster))
        for slot, bro in self.views:
            if bro is None or slot > len(roster) or _final_part(bro) != _final_part(roster[slot - 1]):
                self.bad.add(slot)
        del self.views[:]

    def final_from(self):
        return max(self.bad) + 1 if self.bad else 1


def survey(watch, origin, least=12, most=100, calm=8, calm_varied=25):
    """Roll seeds for one origin until `calm` samples in a row taught nothing new (`calm_varied`
    when a slot has shown more than one background: its other backgrounds must get a chance to
    show up); at least `least`, at most `most` samples. Returns {"samples", "sizes": [roster sizes seen],
    "slots": [SlotFacts.summary() per slot], "background_names": {id: name} of every background in
    the slots' choices, "final_from": the first slot from which on a brother is final when the next one starts, and no
    roster part after it changes him (FinalWatch; Deserters: None, its search never stops early)}. A multi-brother
    origin gets FINAL_SAMPLES rosters at least. Raises LabError if the origin cannot be rolled."""
    slots, sizes, quiet = [], set(), 0
    final = FinalWatch() if origin != DESERTERS_SCRIPT else None
    for n, seed in enumerate(survey_seeds(), 1):
        roster, split, pools = watch.roll(seed, origin, DESERTERS_LOOPS[(n - 1) % len(DESERTERS_LOOPS)]
                                          if origin == DESERTERS_SCRIPT else None,
                                          stop_after=final.look if final is not None else None)
        if final is not None:
            final.finish(roster)
        before = (frozenset(sizes), tuple(s.signature() for s in slots))
        sizes.add(len(split))
        while len(slots) < len(split):
            slots.append(SlotFacts())
        for facts, bro, (_rolled, _fixed, can_roll), pool in zip(slots, roster, split, pools):
            facts.add(bro["background"], bro["stars"], can_roll, bro.get("rolls"), pool)
        quiet = quiet + 1 if (frozenset(sizes), tuple(s.signature() for s in slots)) == before else 0
        varied = len(sizes) > 1 or any(len(s.backgrounds) > 1 or any(len(p) > 1 for p in s.lists) for s in slots)
        settled = n >= most or (n >= least and quiet >= (calm_varied if varied else calm))
        if settled and (final is None or n >= FINAL_SAMPLES or final.size < 2):
            share_lists(slots)
            summaries = [s.summary() for s in slots]
            ids = {b for s in summaries for b in s["choices"]}
            return {"samples": n, "sizes": sorted(sizes), "slots": summaries,
                    "background_names": {b: watch.names.get(b, b) for b in sorted(ids)},
                    "final_from": final.final_from() if final is not None else None}
