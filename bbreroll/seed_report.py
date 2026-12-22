"""Assemble the Legends Discord seed-sharing post for a seed the search found.

Pure / tkinter-free so it is unit-tested (tests/test_seed_report.py). The GUI
calls build_seed_report() with the origin, a free-text description, the seed,
report_info (what the search's game setup reported: Legends version and build
name, the Mod Options that change the brothers) and the tool version for the footer.
Each option has the name of the game (bbseed/legends_options.py); Legends 19 and 20 have different ones.

Map Options: the starting brothers are rolled from the seed text alone, after
the map is made — they are the same whatever the Map Options are, so the post
says so unless the caller knows the options and passes them.

A search with map conditions passes the map of the seed (game_map, a map summary): the post then
adds a 'Map:' line and always lists the Map Options, because the map depends on them. A Deserters seed lists them too
(its brothers depend on the map) and, on Legends, says it is for the first campaign after the game starts. report_info "legends" False
(the base game) has no Map Options: the post says so in one line instead.
"""

from bbreroll import mod_options
from bbreroll.criteria import STATS
from bbreroll.map_conditions import DEFAULT_NORTH_BAND, map_line
from bbseed import legends_options
from bbseed.mapgen import FIRST_CAMPAIGN

GITHUB_URL = "github.com/Trikpatknd/bb-reroll"

_UNKNOWN = "(unknown)"
_ANY_MAP = "Map Options: any. They change the map, not the starting brothers."
_NO_MAP_OPTIONS = "Map Options: none. The base game has no Map Options."     # report_info "legends" False
# Deserters make their brothers on the map, so the Map Options change them and the post lists every one. Legends keeps
# a black-market counter for the whole game session that changes the map after the roads (and with it the start of the
# Deserters): the seed is for the first campaign after the game starts. The base game has no such counter.
_DESERTERS = "Deserters"
_FIRST_CAMPAIGN = FIRST_CAMPAIGN


def _option_lines(options, reported, of_version=()) -> list:
    """'Settlements: 24' for each option the run reported; one of the Legends version that it did not report is
    unknown."""
    return ["%s: %s" % (option.label, _UNKNOWN if reported.get(option.key) is None
                        else mod_options.text(reported[option.key]))
            for option in options if option.key in reported or option in of_version]


def _version_line(report_info: dict) -> str:
    ver = report_info.get("version")
    if not ver:
        return _UNKNOWN
    build = report_info.get("build_name")
    return f"{ver} {build}" if build else ver


def _bros_line(roster) -> str:
    """'Bros: 1) Hedge Knight MSK3 MDF2 | 2) Sellsword FAT2 | ...' — each brother's background
    (when the roster has it) and talent stars, in stat order."""
    parts = []
    for i, bro in enumerate(roster, 1):
        stars = bro.get("stars") or {}
        text = " ".join(f"{s.upper()}{stars[s]}" for s in STATS if stars.get(s)) or "no stars"
        background = (bro.get("background_name") or "").replace("Background: ", "")
        parts.append(f"{i}) {background + ' ' if background else ''}{text}")
    return "Bros: " + " | ".join(parts)


def _mods_text(mods) -> str:
    """'Legends Mod 19.4.22, MSU 1.9.0' — every installed mod zip, with its version when known."""
    parts = [" ".join(p for p in (m.get("name"), m.get("version")) if p) for m in mods or ()]
    return ", ".join(p for p in parts if p) or "none"


def _map_text(game_map, north_band) -> str:
    """'Map: Ports 7 (south 2, north 3) · 3 city states'. The north band sets which ports are northern, so a band
    other than the default is named: 'Map: Ports 7 (south 2, north 3) · 3 city states · north band: the top 50 % of
    the map'. A reader can search again with the same band."""
    text = "Map: " + map_line(game_map, north_band)
    if north_band != DEFAULT_NORTH_BAND:
        text += f" · north band: the top {north_band:g} % of the map"
    return text


def build_seed_report(origin, description, seed, report_info, tool_version, roster=None,
                      game_map=None, north_band=DEFAULT_NORTH_BAND, not_exact=None) -> str:
    """Return the ready-to-paste Discord post as a single string. With the seed's
    roster, a 'Bros:' line lists every brother's talent stars.

    game_map: the seed's map summary (bbseed.mapgen.summary), from a search with map conditions;
    north_band: the band percent that search used. With a map the post has a 'Map:' line and
    lists every Map Option (one the game did not report shows as unknown); without it nothing
    changes.

    not_exact: the lines that say how a closest seed differs from the conditions (bbreroll/near_view.py); the post says
    that it is not an exact match. None: an exact match."""
    report_info = report_info or {}
    version = report_info.get("version")
    map_options = report_info.get("map_options") or {}

    lines = [
        f"Version: {_version_line(report_info)}",
        f"Origin: {report_info.get('origin') or origin}",
        f"Brief description: {description}",
    ]
    if roster:
        lines.append(_bros_line(roster))
    lines += [
        f"Seed: {seed}",
    ]
    if not_exact is not None:
        lines += ["Not an exact match. The differences from the conditions:"] + list(not_exact)
    if report_info.get("legends") is not False:     # the base game has no Mod Options
        lines += _option_lines(legends_options.RECRUIT_OPTIONS, report_info.get("recruit_options") or {},
                               legends_options.recruit_options(version))
    if "mods" in report_info:       # a seed is only valid for the same game and mod versions
        lines.append(f"Game version: {report_info.get('game_version') or _UNKNOWN}")
        lines.append(f"Mods: {_mods_text(report_info['mods'])}")
        if report_info.get("legends") is False and report_info.get("dlc_complete") is not None:
            # the base game's map depends on the DLCs: the post says whether all of them are installed
            lines.append("DLCs: all" if report_info["dlc_complete"] else "DLCs: not all installed")
    lines.append("")
    with_map = game_map is not None
    deserters = (report_info.get("origin") or origin) == _DESERTERS
    map_matters = with_map or deserters         # then the post lists every Map Option
    if with_map:
        lines.append(_map_text(game_map, north_band))
    if map_matters and report_info.get("legends") is False:     # the base game: no Map Options to list
        lines.append(_NO_MAP_OPTIONS)
    elif map_options or map_matters:
        lines.append("Map Options:")        # the map depends on every option: say which one is not known
        lines += _option_lines(legends_options.MAP_OPTIONS, map_options,
                               legends_options.map_options(version) if map_matters else ())
    else:
        lines.append(_ANY_MAP)
    if deserters and report_info.get("legends") is not False:
        lines.append(_FIRST_CAMPAIGN)

    lines.append("")
    footer = "Found with BB Reroll"
    if tool_version and tool_version != "unknown":
        footer += f" v{tool_version}"
    footer += f" — {GITHUB_URL}"
    lines.append(footer)

    return "\n".join(lines)
