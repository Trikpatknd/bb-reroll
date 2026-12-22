# BB Reroll

> [!NOTE]
> **Antivirus warnings.** Some antivirus programs, Microsoft Defender among them, flag `bb_reroll_gui.exe` as a threat. These are false positives: the exe is a PyInstaller build, and machine-learning scanners often flag such builds. The full source code is in this repository. The exe goes online only for the update check, one request to GitHub at most once a day, and you can turn that off. Each release lists the SHA-256 of its files. If you would rather not run the exe, run BB Reroll from source or build it yourself (see **Install**).

Seed finder for **Battle Brothers**, vanilla or with the **Legends** mod. It searches campaign seeds for a starting roster that matches your conditions (talent stars per brother, banned and required traits) **without running the game**, and shows the full roster of every seed it finds. With Legends, or with the base game and all its DLCs, it can also search by the **world map**: the number of ports and towns.

The seeds are ordinary campaign seeds. Anyone with the same game version, mods and recruit-related Mod Options gets the same brothers by typing the seed into the New Campaign screen. Neither of you needs a mod for this. For the map, the Map Options must be the same too.

> **Coming from 3.x?** 4.0 replaced the in-game search (type `REROLL`, wait, restart). Remove the old `mod_bb_reroll_dump.zip` from `Battle Brothers/data/`. While it is there, the game rolls different brothers for every seed, so seeds found here would not match. The GUI warns about it and offers to remove it. If you want the old method, use the [3.4.7 release](https://github.com/Trikpatknd/bb-reroll/releases).

---

## How it works

Battle Brothers creates the starting brothers with its own scripts, from a random generator seeded with the seed text. BB Reroll runs those same scripts, from the base game and from the installed mods, in its own interpreter with a stand-in for the engine. It reads them straight from the files of your install:

- the base game's compiled scripts inside `data/data_*.dat`,
- every mod zip in `data/` (Legends, MSU, Modern Hooks, …), in the versions you have.

Nothing is extracted or copied into the game, and no game or mod files are part of this project. The first search after a game update takes about 15 seconds longer, because BB Reroll reads the game's scripts once and caches them under `%LOCALAPPDATA%\BB Reroll`.

The search runs in parallel worker processes. Every match is rolled a second time on a freshly built game state before it is shown.

The world map comes from the game's scripts in the same way. The game makes the map from the seed text, before it makes the brothers. BB Reroll runs the game's map scripts with stand-ins for the engine's map functions: the tile grid and the path finder. These stand-ins copy what the game does. This works with Legends, and with the base game when all DLCs are installed. See **Map conditions** below.

### What it was checked against

- **Battle Brothers 1.5.2.3, unmodded:** rosters compared by hand in the real game.
- **Battle Brothers 1.5.2.3 + Legends 19.4.22 + MSU 1.9.0 + Modern Hooks 0.6.0:** 96 real campaign starts (every searchable origin, two seeds each, plus searched and letter seeds) logged by the game and reproduced on every field: names, backgrounds, talents, traits, stats and gear.
- **The world map, Battle Brothers 1.5.2.3 + Legends 19.4.22:** 40 maps made by the game itself, compared with the maps of this program. The game had these Map Options: Land Mass Ratio 55, Water 38, Snowline 85, Settlements 24, Factions 4, and Decked Out Citadels and All trade buildings available on. On all 40 maps, every town matches in kind, tile, size, port and name. Only the names of city states differ. The terrain before the roads are made matches too, and 96 older logged map generations match up to the end of the land and sea step. Later checks on more maps made by the game (Legends and the base game) showed that the roads, the region names, the faction names and the city-state names match as well.
- **Deserters, Battle Brothers 1.5.2.3 + Legends 19.4.22 and the base game with all DLCs:** 100 Deserters starts made by the game (40 Legends with the Map Options above, 20 Legends with the default Map Options, 40 base game). On all 100, the start tile and every brother match.
- **The start tile of every origin:** 96 campaign starts made by the game (every searchable origin, Legends 19.4.22 and the base game with all DLCs). On all 96, the company starts on the same square as on the map of this program.
- **The world map, Battle Brothers 1.5.2.3 with all DLCs and no mods:** 40 maps made by the game itself, compared with the maps of this program. On all 40 maps, every town matches in kind, tile, size and port, and in name except the city states (their names were not compared). The terrain before the roads matches, and the game needed the same number of land and sea attempts. The 40 rosters of these campaigns match too.
- **Legends 19.4.23:** compared file by file with 19.4.22: it changes two combat skills, the draw layer of four helmets and its version number, and nothing that runs when a campaign starts. On the same seeds, both versions give the same brothers (34 origins, 30 seeds each, also with the perk trees), the same maps and the same Deserters starts. So 19.4.23 (with Legends assets 19.4.23) counts as a checked setup. It was not compared in the game.
- **Battle Brothers 1.5.2.3 + Legends 20.0.9 + MSU 1.9.0 + Modern Hooks 0.7.0:** 88 campaign starts made by the game: every origin, and 40 of them with other Map Options or other Mod Options for the brothers. 13 of the starts were Deserters. On all 88, every brother, every town with its name, the terrain, the roads and the start tile match. The shops, the prices and the travel speeds match too.
- **Modern Hooks 0.7.0:** compared file by file with 0.6.0: it changes an error text and scripts of the user interface, and nothing that runs when a campaign starts. On the same seeds, Legends 19.4.22 gives the same brothers with both versions (34 origins, 10 seeds each, also with the perk trees), the same maps and the same Deserters starts. So 0.7.0 counts as a checked version for Legends 19 too. With Legends 19 it was not compared in the game.

Other versions are read the same way and will usually just work, but they are unverified until someone compares a seed in the game. Seeds are specific to the game version and mod versions: an update that changes how recruits are rolled changes what every seed gives.

---

## Requirements

- Windows 10/11
- Battle Brothers installed (Steam installs are found automatically; otherwise point the GUI at the game folder)
- To build: Python 3.15 from python.org (see `requirements.txt`). Dev mode also runs on Python 3.10 or later, but slower
- About 1 GB of memory per search worker with Legends, about 0.35 GB with the unmodded game (1.5 GB and 0.55 GB in PyPy). The window warns when the workers do not fit the free memory or would use all processor threads, but it lets you start the search anyway.

## Install

Download `bb_reroll_gui.exe` from the [latest release](https://github.com/Trikpatknd/bb-reroll/releases/latest) (the release notes give its SHA-256), or build from source:

```powershell
git clone https://github.com/Trikpatknd/bb-reroll.git
cd bb-reroll
build_exe.bat
# → dist\bb_reroll_gui.exe
```

Put the `.exe` anywhere and double-click it. For dev mode (no build): `pip install -r requirements.txt` and `python gui.py`.

**Updates.** One time each day, when BB Reroll starts, it asks GitHub for the newest release. When there is a newer one, the **Updates** button says **Update to X.Y.Z**, and a banner tells you one time. The button opens the releases page; BB Reroll does not download or install anything. GitHub sees your IP address. To stop the check, clear **Check for updates** under the button.

---

## Use

1. **Game setup:** `Legends` (your game with the mods in its data folder) or `Vanilla` (your game without mods). Only what is installed is offered; the header shows the game that was found, and **Game folder** lets you pick another install.
2. **Origin:** the brother count fills in by itself. Origins that other installed mods add to the game's menu are listed too.
3. **Stars grid:** 0 = no condition, 1-3 = minimum stars. Row **All** is for every brother; a numbered row is for one brother and replaces row All for him (a numbered row of all zeros uses row All). Above the grid you see what each brother of the origin gets: fixed stars, how many random stars, and the stats that never get stars. Each cell only offers what is possible: cells a brother can never get and the stars the origin fixes are grey and locked (fixed stars are shown with their value; they are no condition, so row All still applies to that brother). Conditions no seed can meet (more starred stats than a brother can have, a stat he never gets stars in, a fixed star asked higher) are named before the search starts.
   **Stat rolls** (switch above the grid): the least a base stat's roll may be: *mid* = the middle third or better, *high* = the top third **of what that brother's background can roll**. The background sets most of a stat (a Minstrel always has 55 melee skill), and the seed only moves it inside that range, so the range is what a search can choose from. Cells for stats the seed cannot move for that brother are greyed. **Set row** at the end of a row sets the whole row at once, e.g. every stat to *high*. Results show each brother's rolls under **Details**, e.g. `MSK 48 high (45-50)`.
   **Backgrounds** (third switch): the background a brother must have. Most origins always give the same backgrounds (the view lists them); some let the seed pick a brother's background from a list: Legends' Free Company, Random Party / Trio / Solo and both games' Peasant Militia. For those, each brother whose background varies gets a menu with exactly the backgrounds his list holds, and row **Any brother** (two or more varied brothers) asks that at least one brother has the background. Together with **Stat rolls** this asks for strong stats outright: a *high* roll is high for that background, so *Hedge Knight* + *MSK high* is a strong fighter.
   **Map** (fourth switch): conditions for the world map, that is ports and towns. See **Map conditions** below.
4. **Banned / Required traits:** tick what matters. No brother may have a banned trait; every brother needs one (`any`) or all (`all`) of the required ones. Hover a trait to see what it does, from the game's own tooltip (▲ good, ▼ bad). Traits can be renamed, removed and added.
5. **Mod Options for the brothers** (Legends only): **Battle Sisters** with Legends 19. **Player Female Character %**, **Gender Stat Difference** and **Commander Avatar Gender** with Legends 20. They change who is rolled, so they must be the same as in the game's Mod Options. When the program starts, it reads them from your saved Mod Options. If you set other values, the program keeps them, and the text below **Origin** names the saved values that are different.
6. **▶ Search:** searches until **Seeds to test** are tested or **Matches to find** are found. The status line shows progress, speed and, after a few hundred seeds, an estimate like *Approximately 1 in 3,400 seeds matches*. If a brother (or row Any brother) has not matched once in 300 seeds, a notice says so. **■ Stop** ends it. Matches appear in the result list with their roster and the buttons **Copy seed**, **Copy roster** (full details), **Copy seed post** (a ready-made Legends Discord post with every brother's background and stars, the game version and the installed mods, so others can tell whether the seed works for them) and **Details** (each brother's stat rolls and, with Legends, perk groups). A search with map conditions also gives the button **Show map**.
7. Start a New Campaign with the same origin and type the seed **exactly as shown**.

The program texts follow the writing rules of ASD-STE100 (Simplified Technical English).

The first start after installing or updating the game or a mod works out what each origin can roll and what each trait does (about 2 minutes with Legends, in the background; kept under `%LOCALAPPDATA%\BB Reroll`). You can search meanwhile; only the extra checks and tooltips wait for it.

**Check a seed**, then **Show roster**, shows the roster any seed gives for the chosen setup and origin, for example a seed someone shared with you. Seed text is case-sensitive in the game (`SEEDTEST` and `seedtest` are different seeds); the search only produces digit seeds, so there is nothing to mistype.

**Closest seed.** Some conditions are very rare. When no seed matches after 35,000 seeds (with a map for each seed: after 100 maps), or when a search ends with no match, an amber card shows the closest seed and how it differs. You can change both numbers: **Closest seed after (seeds)** and **Closest seed after (maps)**. On a slow computer, use smaller numbers. With brother conditions and map conditions, BB Reroll builds the map of each closest seed that it shows, so the card also shows the ports and towns that are short. A map takes about 25 seconds. If you stop the search before the closest seed has its map, the card says that BB Reroll did not check the map conditions.

The search goes on after the card appears: a nearer seed replaces the card, and a match removes it. "Closest" has a fixed order: first the number of trait and background differences, then the stars and stat rolls that are short, then the ports and towns that are short. So a seed with the right brothers and a wrong map is nearer than any seed with a wrong brother. **Build map** builds the map of the seed. This takes about 1 minute with the default Map Options. **Show map** then replaces the button. "Not checked yet" means that BB Reroll did not roll the seed a second time: **Check this seed** does that.

Speed with Legends is about 4 seeds per second per worker; each worker takes about 10 seconds to load the game's scripts. A seed stops as soon as a brother makes it no better than the best seed so far, so strict conditions on the first brothers are the fastest: the same seeds show, 1.3 to 2.4 times faster on most origins. Legends' Peasant Militia and Gladiators do not stop early, because these origins change or read their brothers later.

### Map conditions

Use them to search for seeds by their world map. They work with the **Legends** setup, and with the **Vanilla** setup when all DLCs of the game are installed. The map of the base game depends on the DLCs, and the program can check it only with all of them. When a DLC is missing, the Map view stays closed and says why. Open the switch **Map** above the grid. Each condition is a minimum. 0 is no condition. A map must meet all conditions.

| Field | What it counts |
|---|---|
| Ports | Towns with a harbor. Ships travel between ports. |
| Southern ports | Ports of the southern city states. |
| Northern ports | Ports in the north band that are not southern. |
| North band (%) | The part of the map that counts as north: this percent of the map rows, counted from the north edge. The default is 33. |
| City states, Strongholds, Villages, Towns, Cities | The number of towns of each type. |

**Map Options.** With Legends, the map depends on the Map Options of the game. The Map view has the Map Options of the Legends version that you have. Legends 19 has seven: Land Mass Ratio, Water, Snowline, Settlements, Factions, Decked Out Citadels and All trade buildings available. Legends 20 has six: Land Mass Ratio is gone, and Water has other values. When the program starts, it reads them from your saved Mod Options (the file that MSU writes in `Documents\Battle Brothers\savegames`). If you typed other values since the last read, the program keeps your values and the Map view says that they are not the same as your saved Mod Options. **Read my Mod Options** reads the saved values again, for example after you changed them in the game. You can change the values, for example to search for the Map Options of a friend. Without a saved file, the fields start with the Legends defaults (Legends 19: 50, 38, 85, 19, 3, No, No. Legends 20: 50, 85, 19, 3, No, No). With values other than the game's, the game makes a different map, and the seed does not match. The Map Options do not change the brothers (Deserters is the exception, see **Deserters** below). A search without map conditions does not use them (except a Deserters search). The base game has no Map Options: on the Vanilla setup the Map view shows only the conditions.

**PyPy download (optional).** Searches that need a map for each seed (map conditions with no conditions on the brothers, or Deserters) can run about 2 to 3 times as fast in PyPy. Download `bb_reroll_pypy-<version>.zip` from the release of the same version. Unpack it next to the exe, so that the folder `bb_reroll_pypy` is beside it. The Map view then shows **Search with PyPy**, which is on. Each worker uses about 1.5 GB of memory (about 1 GB without PyPy). The seeds are the same. Searches with conditions on the brothers do not use PyPy, and a ticked trait is a condition: PyPy is slower at those. A folder of another version or a damaged folder is not used, and the Map view says why.

**Speed.** One map takes about 25 seconds on one worker, with the default Map Options. With Legends 19, a low Land Mass Ratio with a high Water value can make one map take many minutes. With Legends 20, a high Water value can make one map take several minutes. 8 workers make about 0.33 maps per second. Set brother conditions too: then the search builds a map only for the seeds whose brothers match. With map conditions alone, it builds a map for every seed. The estimate *Approximately 1 in N seeds matches* shows after 30 maps. With brother conditions, it also needs 100 tested seeds. Until it shows, a search with brother conditions says how often the brothers of a seed match, and how many maps are built. If no map meets the conditions in 100 maps, a notice says that such maps are rare. The search continues. Conditions that no map can meet (for example, more southern ports than the map has city states) are named before the search starts.

**What to expect.** Legends 19: in a survey of 997 maps with the default Map Options, the median was 4 ports. 22.6 % of the maps had 5 or more ports, and 3.9 % had 6 or more. 39 % had at least one southern port. 22 % had at least one northern port (band 33 %). Every map had 6 strongholds. Legends 20: in a survey of 300 maps, the median was 3 ports. 9 % of the maps had 5 or more ports, and 1 % had 6. 34 % had at least one southern port. 87 % had at least one northern port. A map had 5 or 6 strongholds. In the 40 maps of the base game that were checked in the game, a map had 19 to 22 towns. Every map had 6 strongholds and 3 city states.

**Results.** **Show map** on a result opens the map of the seed: terrain, roads, towns and ports. North is at the top. A ring marks a port. A dashed line marks the north band. Thin lines show the roads, and a yellow star marks the square where your company starts (both on the checked setups only). Point at a town to read its name and type. On a setup that was not checked, the names of city states say that they are not verified. **Copy map picture** copies the map as a picture: paste it into Discord after the seed post. **Save map picture** saves it as a PNG file. The picture shows the seed and the origin under the map. With very many results, the list shows only the newest ones, and the status line gives the number of all matches. **Copy seed post** adds a Map line and the Map Options to the post (the base game has none). **Check a seed** with a map condition builds the map of that seed too. If the map cannot be built, the result shows the brothers and says why.

**Trade routes.** Tick **Trade routes** in the Map view to see where to make money at the start. The map window and the map picture then show the 3 best trade loops of the seed, each in its own colour: the towns in walking order, the days of one lap, the crowns per lap and per day, and the best goods to buy and sell. A loop has 2 to 5 towns, and no town is in two loops. You buy a good where it is cheap and sell it where the loop pays most. A dashed line is a short ship passage between two ports; its fare is taken from the profit. The crowns are before wages and food, with your starting company's prices and no town events. A town asks more and pays less when its owner does not like your company: the crowns use the relations that your origin has at the start. Shops restock every 3 days, so a lap counts at least 3 days. The days are approximate. The routes are for the first campaign after you start the game, and only on the checked setups. The towns' shops and prices were compared with the game on 88 maps of Legends 20, 20 maps of Legends 19 and 20 maps of the base game, and the travel speed on all three. The box is off by default.

The map depends on the seed, the Map Options, the game version and the mod versions. It does not depend on the origin; only the start star does. The brothers do not depend on the map. Deserters is the exception.

**Deserters.** Deserters makes its brothers after it finds a start tile on the map. So the brothers depend on both the seed and the map. BB Reroll builds the whole map for each Deserters seed: one seed takes about 25 seconds on one worker. Deserters is offered only on the two checked setups: game 1.5.2.3 with Legends 19.4.22, 19.4.23 or 20.0.9 (Legends assets 19.4.3, 19.4.23 or 20.0.9, MSU 1.9.0, Modern Hooks 0.6.0 or 0.7.0, no other mod), and game 1.5.2.3 with all DLCs and no mods. With Legends, the Map Options change the brothers of Deserters: use the same Map Options in the game, and start the seed as your first campaign after you start the game. The seed post tells you both. The stars of the three Deserters are always the same, so set traits and backgrounds instead.

**Legends: start the seed as your first campaign.** A seed gives this map when you start it as your first campaign after you start the game. Towns, ports and the land are the same in every campaign; other details can change. (Legends keeps a counter for the whole game session that changes some details after the roads are made. The base game has no such counter.)

### Star keys

| Key | Stat |
|---|---|
| `hp` | Hitpoints |
| `fat` | Fatigue |
| `res` | Resolve |
| `init` | Initiative |
| `msk` | Melee Skill |
| `rsk` | Ranged Skill |
| `mdf` | Melee Defense |
| `rdf` | Ranged Defense |

### Command line

The search is also a command-line tool:

```powershell
python -m bbseed.search --profile legends --origin trader_scenario --stars 1 "res2 fat2" --ban dumb --count 3
python -m bbseed.search --profile legends --origin trader_scenario --tier 1 "msk:high hp:mid" --count 3
python -m bbseed.search --profile legends --origin legends_free_company_scenario --background 3 "hedge_knight swordmaster" --tier 3 "msk:high"
python -m bbseed.search --profile legends --origin legends_random_party_scenario --background any hedge_knight
python -m bbseed.search --profile vanilla --origin early_access_scenario --show 1234567890
python -m bbseed.search --profile legends --list-origins
python -m bbseed.catalog --profile legends     # what each origin's brothers can get (stars, backgrounds), per slot
python -m bbseed.search --profile legends --origin trader_scenario --ports 5 --ports-north 1 --towns city_state=3 --workers 8
python -m bbseed.search --profile legends --origin trader_scenario --ports 4 --mod-setting mod_legends:Settlements=24 --mod-setting mod_legends:StackCitadels=true
python -m bbseed.search --profile legends --map 1234567890 --svg map.svg     # the map of one seed (about 25 s): towns and ports as text, a picture as SVG
python -m bbseed.search --profile vanilla --origin trader_scenario --ports 4 --workers 8     # the base game (all DLCs): map conditions, no Map Options
```

Map conditions: `--ports N`, `--ports-south N`, `--ports-north N`, `--north-band P` (default 33) and `--towns TYPE=N` (use it again for more types). The town types are `city_state`, `military` (strongholds), `size1` (villages), `size2` (towns) and `size3` (cities). With Legends, set the Mod Options with `--mod-setting mod_legends:KEY=VALUE` (the command line does not read your saved Mod Options). The keys of the Map Options are `LandRatio` and `Water` (Legends 19) or `WaterLevel` (Legends 20), and `Snowline`, `Settlements`, `Factions`, `StackCitadels` and `AllTradeLocations` (the last two take `true` or `false`). The options for the brothers are `GenderEquality` (Legends 19: `Disabled`, `Enabled` or `Enabled (Cosmetic)`), and in Legends 20 `FemaleGenderPercent` (`0` to `100`), `GenderStatDifference` (`Enabled` or `Disabled (Cosmetic)`) and `CommanderAvatarGender` (`Random`, `Male` or `Female`). Write a text exactly as here, and put a setting with a space in quotes: `--mod-setting "mod_legends:GenderStatDifference=Disabled (Cosmetic)"`. Use the same values as in the Mod Options of your game; a key you leave out has the Legends default. A key that your Legends does not have, or a value that the option does not have, stops the search with an error. `--map` uses the origin `trader_scenario` unless you give `--origin`; the map does not depend on it.

---

## Limits

- **Deserters needs a checked setup and is slow.** It is offered only on the two setups that were checked in the game (see **Deserters** above). Each seed needs its whole map, so a Deserters search tests far fewer seeds than other origins.
- **Vanilla's "Random" origin is not offered**: the game picks the origin with a random draw before the seed is used, so a seed cannot decide it. Pick the origin itself instead.
- **Mod Options**: only the Legends options for the brothers (see **Use**, step 5) and the Map Options can be set. The program reads only these from your saved Mod Options. Every other mod setting is taken at the mod's default; if you changed one that affects recruits, results can differ.
- **Legends 20 changed the starting brothers.** A seed that you found with Legends 19 gives other brothers with Legends 20. Search again after the update. Legends 20 does not load the saved campaigns of Legends 19.
- **Origins whose backgrounds change from seed to seed** (Legends' Random Party/Solo/Trio, Free Company, Peasant Militia) get no limits in the stars grid: what they can roll is only what a sample of seeds showed. Their background menus are exact: they hold the lists the origin picks from (a list the sample seeds never used, like Random Party's rare second list, can only show up when a brother who shares the first list used it).
- **Other mods** are loaded as they are installed. A mod that needs engine functions the stand-in does not model stops the search with a load error instead of giving wrong results.
- The game's **Map Options do not affect the starting brothers** (they are rolled from the seed after the map is made), only the map itself. Deserters is the exception: its brothers depend on the map.
- **Map conditions work with Legends and with the base game with all DLCs.** The maps are checked for game 1.5.2.3 with Legends 19.4.22, 19.4.23 or 20.0.9, MSU and Modern Hooks, and for game 1.5.2.3 with all DLCs and no mods. For other versions, or with Legends and other mods, the Map view says that the results are not verified. The Vanilla setup never loads mods: use its seeds in a game without mods. On the base game with a DLC missing, the Map view stays closed. A map that needs an engine function the program does not model gives an error, and the search skips that seed.
- **The Map Options must match the game.** The program reads them from your saved Mod Options, but you can change the fields. With values other than the game's, the seed gives another map.
- **No conditions on roads and names.** The roads, region names, faction names and city-state names match the game on the checked maps. The map shows the roads on the checked setups, but no condition uses roads or names.
- **The start is a picture only.** The map window shows a star on the square where your company starts, on the checked setups only, and no condition uses it. With Legends, the start is for the first campaign after you start the game.
- **Maps are slow.** One map takes about 25 seconds on one worker, with the default Map Options. With Legends 19, a low Land Mass Ratio with a high Water value can make one map take many minutes. With Legends 20, a high Water value can make one map take several minutes. A map search tests far fewer seeds than a search for brothers alone. Set brother conditions too.
- **A few seeds stop the map step with an error** (3 of 1,000 in a survey). The program does not know if the game makes a map for these seeds. The search skips them.

---

## File layout

```
bb_reroll/
├── README.md
├── VERSION                       # single source of truth for the version
├── gui.py                        # GUI entry point
├── gui.spec                      # PyInstaller spec
├── build_exe.bat                 # one-click build
├── requirements.txt              # runtime deps (requirements-dev.txt for tests)
├── bbreroll/                     # GUI helpers (tkinter-free, unit-tested)
│   ├── criteria.py               #   criteria model, default trait lists, pre-search checks
│   ├── offline_origins.py        #   game setups found on this PC, origins and their scenario scripts
│   ├── origin_hardcoded_stars.py #   per-origin fixed talent stars (Legends; fallback until the catalog exists)
│   ├── star_limits.py            #   what stars each brother can get → grid limits, info text, impossible criteria
│   ├── backgrounds.py            #   which backgrounds each brother can get → Backgrounds view, impossible criteria
│   ├── seed_report.py            #   Discord seed-share post formatter (with the map and the Map Options)
│   ├── map_conditions.py         #   map conditions: labels, what a map can have at most, impossible conditions, the post's map line
│   ├── map_view.py               #   the Map view without tkinter: fields, checks, settings
│   ├── mod_options.py            #   the fields of the Mod Options without tkinter: checks, settings, saved Mod Options
│   ├── old_settings.py           #   a settings file of an older BB Reroll, in the names of today
│   ├── map_picture.py            #   the map as a PNG picture (Pillow): the clipboard, a file
│   ├── near_view.py              #   the closest seed's differences as lines for the card and the post
│   ├── external_search.py        #   a search in another Python, with the same events
│   ├── pypy_addon.py             #   the optional PyPy download: which folder counts, which searches use it
│   ├── update_check.py           #   the daily question to GitHub for a newer release
│   └── trait_names.py            #   trait ID → display name
├── bbseed/                       # the search: the game's campaign-start scripts, run without the game
│   ├── rng.py                    #   the game's seeded random generator
│   ├── sq/                       #   Squirrel interpreter (source text and compiled scripts)
│   ├── engine.py, world.py       #   stand-in for the engine's native side
│   ├── gamedata.py, profiles.py  #   finds the install and its DLCs, reads its script archives, defines the setups
│   ├── msu_settings.py           #   reads the saved Mod Options (the settings file of MSU)
│   ├── legends_options.py        #   the Mod Options of Legends 19 and 20 that change what a seed gives
│   ├── legends_ids.py            #   traits, backgrounds and origins that Legends 20 renamed
│   ├── lab.py                    #   Lab(profile).roster(seed, origin), world_map(seed), perk groups, installed mods
│   ├── hexmap.py                 #   the tile grid of the world map: stand-in for the engine's tile functions
│   ├── navigator.py              #   the path finder of the world map: stand-in for the engine's navigator
│   ├── mapgen.py                 #   builds the map of a seed (the game's own map scripts), the map summary, the condition counts
│   ├── mapdraw.py                #   the map as a picture (SVG, and the same numbers for the GUI's canvas)
│   ├── search.py                 #   the parallel search (brothers and map) + match-odds estimate (+ command line)
│   ├── nearness.py               #   how far a seed is from the conditions
│   ├── talents.py                #   which stars the talent roll makes, which ones an origin fixes, background lists
│   ├── rolls.py                  #   each stat roll's place in what the background can roll (low/mid/high)
│   ├── traits.py                 #   what each trait does, from the game's tooltips
│   └── catalog.py                #   per installed game: origins, star facts, trait effects (cached)
└── tests/                        # pytest suite (python -m pytest)
```

Tests that need the game (`tests/test_offline_game.py`, `tests/test_game_features.py`, `tests/test_mapgen_game.py`, `tests/test_offline_map.py`, part of `tests/test_offline_origins.py`) are skipped when it is not installed. `tests/test_legends20_game.py` and `tests/test_legends20_log.py` need a game with Legends 20: the installed one, or the game folder in the environment variable `BB_REROLL_TEST_GAME_20`.

---

## Acknowledgements

The idea of brute-forcing seeds for a starting roster comes from `mod_seedfinder` (credit: Discord user **mmgru**), which BB Reroll 1.x to 3.x built on inside the game. The layout of the game's compiled script files follows the public Squirrel 3.0.4 sources and the documentation of Adam Milazzo's Battle Brothers mod kit.
