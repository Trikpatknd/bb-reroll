"""The Mod Options of Legends as fields of the window: their texts, the values the search gets, what the settings file
keeps, and when start-up may fill the fields from the saved Mod Options of the game. tkinter-free; unit-tested
(tests/test_mod_options.py).

Two groups of fields are made this way: the Map Options (the Map view) and the options that change the brothers (beside
"Brothers"). `options` is always a tuple of bbseed.legends_options.Option: those of the installed Legends, () for the
base game. A field holds a text: the digits of a number, "Yes" or "No", or the text that the game has for a choice.
"""
import re

from bbseed.legends_options import CHOICE, YES_NO

YES, NO = "Yes", "No"


def text(value):
    """The text of a value in a field."""
    if isinstance(value, bool):
        return YES if value else NO
    return str(value)


def field_label(option):
    """The name in the game; a number that the player types also has its range: "Land Mass Ratio (45-70)"."""
    if menu_texts(option) is None:
        return "%s (%d-%d)" % (option.label, option.low, option.high)
    return option.label


def menu_texts(option):
    """What the menu of an option offers, or None for a number that the player types. A slider of the game with bigger
    steps has few values: a menu too."""
    if option.kind == YES_NO:
        return [YES, NO]
    if option.kind == CHOICE:
        return list(option.choices)
    if option.step > 1:
        return [str(n) for n in range(option.low, option.high + 1, option.step)]
    return None


def default_texts(options):
    """The defaults of Legends, in the order of the page in the game."""
    return {option.key: text(option.default) for option in options}


def whole(typed):
    """The whole number in a text (spaces around it are ignored), or None when it is not one."""
    typed = str(typed if typed is not None else "").strip()
    return int(typed) if re.fullmatch(r"[0-9]+", typed) else None


def values(texts, options):
    """({key: number, bool or text}, []) from the texts of the fields, or (None, errors for the player)."""
    out, errors = {}, []
    for option in options:
        typed = str(texts.get(option.key, "")).strip()
        if option.kind == YES_NO or option.kind == CHOICE:
            allowed = menu_texts(option)
            if typed in allowed:
                out[option.key] = typed == YES if option.kind == YES_NO else typed
            else:
                errors.append("%s must be %s or %s." % (option.label, ", ".join(allowed[:-1]), allowed[-1]))
            continue
        n = whole(typed)
        if n is not None and option.low <= n <= option.high:
            out[option.key] = n
        else:
            errors.append("%s must be a whole number from %d to %d." % (option.label, option.low, option.high))
    return (None, errors) if errors else (out, [])


def mod_settings(chosen):
    """The values as the search takes them: {"mod_legends:<key>": value}."""
    return {"mod_legends:" + key: value for key, value in chosen.items()}


def saved_texts(read, options):
    """The texts for the saved Mod Options of the game (msu_settings.read_options); an option that the file does not have
    has its default. None when nothing was read."""
    if read is None:
        return None
    return {option.key: text(read.get(option.key, option.default)) for option in options}


def differ_line(current, saved, options):
    """The line for the player when fields are not as the saved Mod Options of the game (both: texts; saved may be None);
    "" when they are."""
    other = ["%s: %s" % (option.label, saved[option.key]) for option in options
             if saved is not None and current[option.key] != saved[option.key]]
    if not other:
        return ""
    return ("Your saved Mod Options are different: %s. Use the same values here. If not, the game gives different "
            "brothers." % ", ".join(other))


def from_settings(data, name, options):
    """The texts that the settings file of BB Reroll holds under `name`; a missing or damaged one is the default."""
    kept = data.get(name)
    kept = kept if isinstance(kept, dict) else {}
    out = default_texts(options)
    for option in options:
        value = kept.get(option.key)
        if isinstance(value, bool) or not isinstance(value, (str, int)):
            continue
        if option.kind in (YES_NO, CHOICE) and value not in menu_texts(option):
            continue
        out[option.key] = str(value)
    return out


def may_fill(last, current, saved, options):
    """May the program fill these fields with the saved Mod Options by itself? `last`: the texts it last read (None: never);
    `current`, `saved`: those in the fields and those of the saved Mod Options now (saved_texts). Yes when the player
    never changed a field since: each one still has the text of the last read, or its default when that read did not have
    the option (another version of Legends)."""
    if saved is None:
        return False
    return all(current[option.key] == (last or {}).get(option.key, text(option.default)) for option in options)
