"""A settings file (bb_reroll_gui.json) of an older BB Reroll in the names of today, so that the window knows only those.
tkinter-free; unit-tested (tests/test_old_settings.py).

- 4.5.2 and older: trait and background ids of Legends 19. The program now uses the ids of Legends 20 for both
  (bbseed/legends_ids.py).
- 4.5.2 and older: "battle_sisters", the only Mod Option that changes the brothers; now "recruit_options" has all.
The name of an origin depends on the installed Legends too: offline_origins.current_name.
"""
from bbseed import legends_ids


def current(data):
    """The settings with the names of today. A new dict; `data` stays as it was. A value of the wrong kind (a damaged
    file) stays as it is: the window ignores it."""
    out = dict(data)
    for key in ("known_banned", "known_required"):
        if key in out:
            out[key] = _traits(out[key])
    if isinstance(out.get("display_overrides"), dict):
        names = out["display_overrides"]
        out["display_overrides"] = {**{legends_ids.trait(t): name for t, name in names.items()},
                                    **{t: name for t, name in names.items() if t not in legends_ids.TRAITS}}
    if isinstance(out.get("criteria"), dict):
        criteria = out["criteria"] = dict(out["criteria"])
        for key in ("banned", "required"):
            if key in criteria:
                criteria[key] = _traits(criteria[key])
        wanted = criteria.get("backgrounds_by_slot")
        if isinstance(wanted, dict):
            criteria["backgrounds_by_slot"] = {
                slot: [_translated(b, legends_ids.background) for b in backgrounds] if isinstance(backgrounds, list)
                else backgrounds for slot, backgrounds in wanted.items()}
    sisters = out.pop("battle_sisters", None)
    if isinstance(sisters, str) and "recruit_options" not in out:
        out["recruit_options"] = {"GenderEquality": sisters}
    return out


def _traits(ids):
    """The newest trait ids, each one time, in the same order."""
    if not isinstance(ids, list):
        return ids
    out = []
    for trait in ids:
        trait = _translated(trait, legends_ids.trait)
        if trait not in out:
            out.append(trait)
    return out


def _translated(value, newest):
    return newest(value) if isinstance(value, str) else value
