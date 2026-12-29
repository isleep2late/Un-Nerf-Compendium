# Gen 1 - Pokemon Red / Blue: Pikachu Surf and Fly, the truck, New York moves, every starter, both fossils, both Dojo balls, the post-game

## 2026-12-28: Bill's garden, and glitch Pokemon that are safe to catch (UNTESTED on hardware; emulator checks below)

Everything here starts after your first Hall of Fame. Before it the game plays as it did.

**Bill's garden.** A grass garden behind BILL's house on Route 25. To unlock it, in this order:

1. Surf 10 laps round one of the two ponds in front of BILL's house, all in the same direction.
2. Talk to the old man in Viridian City.
3. In BILL's house, walk 3 laps round BILL without leaving the ring of squares next to him.

Then walk up into either capsule from below and you come out behind the house. Walk down into the back of the house to
go back in. The garden stays unlocked in your save, and you can save in it.

Wild Pokemon there: EEVEE 10%, VAPOREON 20%, JOLTEON 20%, FLAREON 20%, glitch Pokemon 30% (each glitch equally often),
at any level from 1 to 255.

**Glitch City (Route 14).** Still reached through the same capsules: you need to have helped BILL, and a party Pokemon
that knows FLY (it may be fainted). Face a capsule, press A and answer YES. Once the garden is unlocked, stand
**beside** the capsule for this, because walking up from below now takes you to the garden. Leave with FLY or TELEPORT.

**Glitch Pokemon are guarded.** In earlier builds a glitch Pokemon from Route 14 could freeze the game, change bag items
or turn into another Pokemon when caught, levelled or boxed. Now, in the garden and on Route 14: they do not evolve,
they learn the moves of a real species, their picture cannot overrun memory, they never write outside the Pokedex flags and
open no Pokedex page (some carry a real Pokedex number, and catching one marks that number as caught), and unsafe characters in their name show as "?". Broken cry numbers play a normal cry instead;
see the fixes below.

**Fixed later the same day.** If you downloaded the Gen 1 patches on 2026-12-28 before this fix, download them again. Saves
carry over. In that first version:

- Japanese Pikachu (Rev 0 to 3) and Japanese-text Ao: some glitch cries locked the buttons for up to 11 minutes. The game
  had not frozen, and it went on by itself afterwards.
- Aka, Midori and Ao, in English and in Japanese text: after choosing a TM or HM in the bag, the Pokedex showed every
  Pokemon on screen as caught. Only the display was wrong.

**Levels after a box trip.** After the Hall of Fame, a Pokemon caught into the box at a level from 1 to 255 keeps its level when taken out.
Medium-slow species settle at 245 and slow ones at 237, the most their experience can hold.

**Checked 2026-12-28** in PyBoy on all 13 Gen 1 result ROMs: the unlock steps, both capsules, the way back, saving in
the garden, the wild odds, the way to Glitch City, and 1,608 runs over every glitch Pokemon at levels 1, 50, 100 and 255
(catch, box, status, level up, save, reload, Hall of Fame): no freeze and no save damage. One of those runs stopped only
because the test Pokemon's Speed had been lowered too far to run away. The longest wait for a glitch cry was 2 seconds.
Every real Pokemon keeps its own cry. Saves from the previous build load with the same party, boxes and progress.

**Before you go back to an older build,** leave the garden and save: a save made inside the garden crashes the older ROM on
Continue (the save is not harmed and still works in this build). A MissingNo. caught on Route 14 in an older build can
change its level at its first box trip.

A second, independent check of the same ROMs passed too, with the Day Care and evolution stones on glitch Pokemon.

**Not checked:** a real Game Boy, other emulators, link trades and link battles. Do not trade glitch
Pokemon to another version or to Gold, Silver or Crystal. Keep a backup of your save.

Source: the overlays under `block-sources/gb-gen1/`. Current hashes: `SHA1SUMS.txt` in this folder.

## 2026-12-16: catchable Ghost Marowak, TMs never run out (UNTESTED on hardware; emulator checks below)

* **Marowak in Pokemon Tower.** The ghost Marowak on the sixth floor can be caught with any ball: no Poke Flute and no Silph Scope needed, the ball is no longer dodged. It is caught at its own level 30 with the usual catch odds. The caught Marowak's stored types are Ground / Ghost (the second type byte of the party or box record is set once, at capture, and nothing rewrites it; evolving, trading or re-typing it in a save editor works as for any stored type). Catching it clears the tower event the same way defeating it does. Defeating it or running away works as before. The status screen now prints the stored types of the Pokemon it shows, so the Marowak reads GROUND / GHOST there; in battle the game still uses the species types, as Gen 1 always does.
* **TMs.** Teaching a TM no longer uses it up, and TMs are refused by Toss and by the mart's Sell like HMs ("too important").
* Addresses the earlier build used do not move: every changed routine keeps its size, and the new code sits in two fixed-address sections (end of the item-effects bank and of the status-screen bank).
* Checked 2026-12-16 in PyBoy, headless, on every ROM of this folder: catch without the Silph Scope, catch with it, party types, box round trip, the tower event, a TM taught twice with the count unchanged, Toss refused. Defeat and run paths checked on Red, Yellow, the English Green and Japanese Yellow rev 2. The mart Sell refusal was not run (it shares the Toss check). Not played on a console.
**UNTESTED DRAFT, now the default Red / Blue patch (2026-12-08, owner approved).** Build 16. No person has played it yet; keep a backup of your save.


## 2026-12-09: trading with yourself waits for YES / NO (checked in an emulator on Red)

The "Trade by yourself?" question in the Cable Club answered itself: the menu's auto-answer counter
(`wMenuJoypadPollCount`) was still set from the link check. It is now cleared before the YES / NO box
(`engine/link/unnerf_self_trade.asm` in this game's overlay under `block-sources/gb-gen1/`), and the patches were
rebuilt. Current SHA-1 values of every patch, input and result are in `SHA1SUMS.txt` in this folder. Output hashes in the older sections below are the builds of their dates.

Checked 2026-12-09 in the libmgx emulator on Red_UnNerf (result 6c977005): new game, fly to Viridian City, three talks
with the delivery man (three different events, Stadium ones with OT STADIUM and ID 2000), then the Cable Club
receptionist with no link: "Trade by yourself?" with YES / NO stays on screen for 400 frames without input. The
previous build (origin 24fb21dac) on the same input went past the question by itself. Blue was not run (same source).

## 2026-12-08: one unified default patch (untested)

The default patch is now the only patch for this game. On top of everything it already held (take every choice,
trade with yourself, catch every Pokemon, the post-game, the event delivery man) it now builds in:

- LEVEL255: levels go past 100 up to 255; experience follows each growth curve.
- REMATCH (LIVE): after the first Hall of Fame every Gym Leader, the Elite Four and the Champion offer a rematch with a
  team generated in the game. The level follows the leader's won rematches: 100, 100, 150, 200, 250, 255, then 255.
- GYMTEAMS: the first battle with every Gym Leader, Elite Four member and the Champion uses a type-themed hackmons
  team (MultiBot team builder, `block-sources/shared/gymteams/data/<game>/gym.json`), six Pokemon at level 255
  (100 if LEVEL255 is out), with their moves, DVs 15 and Stat Exp 65535. The team is read from a table in the REMATCH
  bank by a hook in ReadTrainer, so bank $0E (full in the Japanese builds) is not touched.
- Gen 1 has no 510 EV total and no battle facility, so EVTOTAL, FACILITY255 and FACILITYHACKMONS do not apply.

Each block is one `DEF` line in the switch file (`DEF UNC_LEVEL255`, `DEF UNC_REMATCH`, `DEF UNC_REMATCH_LIVE`,
`DEF UNC_GYMTEAMS`). With those four lines commented out the blocks are left out (written on 2026-12-08; the 2026-12-09 changes were built in afterwards, and the build without them was not compared byte for byte with a published default since).
`block-sources/unified-g123/build.sh <out>` rebuilds every Gen 1 and Gen 2 tree on the build PC (it reads the pret clones, rgbds 0.6.1 and the Gold/Silver livegen tables from local paths named at its top; the tables are not in the Compendium). The old post-game builds, caps and
add-ons moved to `history/` (not in the catalog).


## 2026-12-08 update: Pokemon Center event delivery is part of the default (untested)

A delivery man (scientist) stands in the 11 Pokemon Centers. Each talk gives one random real event Pokemon the save has not had yet: the 13 tour Mews PKHeX accepts and the 9 Pokemon Stadium gifts. A full party gets nothing and nothing is recorded.
This was the separate PCEVENTS layer of branch `local/20261208-takeall-delivery` (commit df59a7f41); it is now built
into the default patch. To leave it out, comment out `DEF UNC_PCEVENTS EQU 1` in `data/maps/unnerf_switches.asm` and rebuild: that build gives the previous default
(Red `a1572cd4...`, Blue `b878f7b1...`) byte for byte, which was checked.

| Game | Output SHA-1 |
|---|---|
| Red | `3b2314c759df024cdf60b0b4c841125d30cf97aa` |
| Blue | `23fdf77d365c77eef70491d79aaa27eb646f3773` |

Checked: rgbds 1.0.3 builds of the block-source overlay with the switch on give these outputs, the same ROMs as the
delivery layer; every IPS and BPS here re-applies to its clean input and gives them. Not checked: playing it.

## 2026-12-08 update: catch every Pokemon (untested, owner waived testing)

The default Red and Blue patches now put every version exclusive in the wild on the maps where the other version has
it, so the Pokedex can be completed in one game (Mew stays an event Pokemon; the starters, fossils and trade
evolutions come from take-all and trading with yourself). Only wild encounter tables change: each other-version
Pokemon takes one slot, at the other version's level, from a Pokemon that is still found elsewhere on that map, or,
where the map has no spare slot, elsewhere in the game. Gen 1 records no origin game, so a caught Pokemon is the same
as one from the other version. Rebuilt from `block-sources/gb-gen1/red-blue/pokered/overlay/` (the changed files are
in `data/wild/maps/`) on pret pokered `ba9c0568`.

| Map | Red | Blue |
|---|---|---|
| Cerulean Cave 1F | Sandslash (in place of one Arbok slot) | Arbok (in place of one Sandslash slot) |
| Cerulean Cave B1F | Sandslash (in place of one Arbok slot) | Arbok (in place of one Sandslash slot) |
| Pokemon Mansion 1F | Vulpix (in place of one Ponyta slot) | Growlithe (in place of one Ponyta slot) |
| Pokemon Mansion 2F | Vulpix (in place of one Koffing slot) | Growlithe (in place of one Grimer slot) |
| Pokemon Mansion 3F | Vulpix (in place of one Ponyta slot), Magmar (in place of one Ponyta slot) | Growlithe (in place of one Grimer slot) |
| Pokemon Mansion B1F | Vulpix (in place of one Koffing slot), Magmar (in place of one Weezing slot) | Growlithe (in place of one Grimer slot) |
| Power Plant | - | Electabuzz (in place of one Raichu slot) |
| Route 10 | Sandshrew (in place of one Ekans slot) | Ekans (in place of one Sandshrew slot) |
| Route 11 | Sandshrew (in place of one Ekans slot) | Ekans (in place of one Sandshrew slot) |
| Route 12 | Bellsprout (in place of one Oddish slot), Weepinbell (in place of one Gloom slot) | Oddish (in place of one Bellsprout slot), Gloom (in place of one Weepinbell slot) |
| Route 13 | Bellsprout (in place of one Oddish slot), Weepinbell (in place of one Gloom slot) | Oddish (in place of one Bellsprout slot), Gloom (in place of one Weepinbell slot) |
| Route 14 | Bellsprout (in place of one Oddish slot), Weepinbell (in place of one Venonat slot) | Oddish (in place of one Bellsprout slot), Gloom (in place of one Venonat slot) |
| Route 15 | Bellsprout (in place of one Oddish slot), Weepinbell (in place of one Venonat slot) | Oddish (in place of one Bellsprout slot), Gloom (in place of one Venonat slot) |
| Route 23 | Sandshrew (in place of one Ekans slot) | Ekans (in place of one Sandshrew slot) |
| Route 24 | Bellsprout (in place of one Oddish slot) | Oddish (in place of one Bellsprout slot) |
| Route 25 | Bellsprout (in place of one Oddish slot) | Oddish (in place of one Bellsprout slot) |
| Route 4 | Sandshrew (in place of one Ekans slot) | Ekans (in place of one Sandshrew slot) |
| Route 5 | Bellsprout (in place of one Oddish slot), Meowth (in place of one Mankey slot) | Oddish (in place of one Bellsprout slot), Mankey (in place of one Meowth slot) |
| Route 6 | Bellsprout (in place of one Oddish slot), Meowth (in place of one Mankey slot) | Oddish (in place of one Bellsprout slot), Mankey (in place of one Meowth slot) |
| Route 7 | Bellsprout (in place of one Oddish slot), Meowth (in place of one Mankey slot), Vulpix (in place of one Growlithe slot) | Oddish (in place of one Bellsprout slot), Mankey (in place of one Meowth slot), Growlithe (in place of one Vulpix slot) |
| Route 8 | Meowth (in place of one Mankey slot), Sandshrew (in place of one Ekans slot), Vulpix (in place of one Growlithe slot) | Mankey (in place of one Meowth slot), Ekans (in place of one Sandshrew slot), Growlithe (in place of one Vulpix slot) |
| Route 9 | Sandshrew (in place of one Ekans slot) | Ekans (in place of one Sandshrew slot) |
| Safari Zone Center | Pinsir (in place of one Exeggcute slot) | Scyther (in place of one Exeggcute slot) |
| Safari Zone East | Pinsir (in place of one Exeggcute slot) | Scyther (in place of one Exeggcute slot) |
| Seafoam Islands 1F | Krabby (in place of one Horsea slot) | Horsea (in place of one Krabby slot) |
| Seafoam Islands B1F | Krabby (in place of one Horsea slot), Kingler (in place of one Slowpoke slot) | Horsea (in place of one Krabby slot), Seadra (in place of one Psyduck slot) |
| Seafoam Islands B2F | Krabby (in place of one Horsea slot) | Horsea (in place of one Krabby slot) |
| Seafoam Islands B3F | Krabby (in place of one Horsea slot), Kingler (in place of one Slowpoke slot) | Horsea (in place of one Krabby slot), Seadra (in place of one Psyduck slot) |
| Seafoam Islands B4F | Krabby (in place of one Horsea slot) | Horsea (in place of one Krabby slot) |

Route 23 keeps its own Arbok or Sandslash slot (the other one is in Cerulean Cave); in Cerulean Cave 1F and B1F the
single Arbok (Red) or Sandslash (Blue) slot became the other version's, so that species is caught on Route 23 there.
Every species except Mew is now wild, a gift, a fossil, a trade evolution or an evolution in each game. The Game Corner
prizes are unchanged.

| Game | Output SHA-1 | Output CRC32 |
|---|---|---|
| Red | `a1572cd4192b64a2de67b3f4c252f41368a42bcb` | `8CA6F19E` |
| Blue | `b878f7b1a17c5422347773da811618845e11f433` | `D1299B07` |

Checked: the ROM assembles and links, each patch applies to its clean input and gives the output above, and only the
wild tables (52 bytes) and the header checksum differ from the take-all build below. Not checked: playing it.

## 2026-12-08 update: take-all and trading with yourself (untested, owner waived testing)

The default patches here are now build 16 plus two changes, rebuilt from `block-sources/gb-gen1/red-blue/pokered/overlay/`
(LEVEL255, REMATCH and PC events left out) on pret pokered `ba9c0568`:

- **The Celadon Mansion EEVEE ball can be taken 3 times.** A full party sends it to the PC box; a full box refuses
  and the ball stays. (Build 16 as shipped earlier today did not contain this, although the change was described.)
- **Trading with yourself.** Talk to the Cable Club receptionist upstairs in any Pokemon Center. With a link cable and
  a second game it works as before. With nobody linked she asks "Trade by yourself?": pick a Pokemon, the normal trade
  animation plays, the same Pokemon comes back, and KADABRA, MACHOKE, GRAVELER and HAUNTER evolve as after a real
  trade. Nothing is added to or removed from the party.

Already in build 16: all three starter balls, both Mt. Moon fossils and both Fighting Dojo balls can be taken.

| Game | Output SHA-1 | Output CRC32 |
|---|---|---|
| Red | `5643aa6a62d1c38f16fe99586dc87afe7d8be14c` | `5229C026` |
| Blue | `b48744f9eff94066024b499684f8a9858d494448` | `F49CD0B5` |

Checked: each patch applies to its clean input and gives the output above; the ROM assembles and links. Not checked:
playing it. The LEVEL255 / REMATCH add-ons in `history/addons/` are still built over build 16 (`ffb93427...`, `8cf3b30f...`) and
do not apply over this ROM until they are rebuilt; the build 16 patches in `history/gen1_rb/postgame-untested/b16/` are unchanged.
Older hashes and sizes further down describe earlier builds, except the tables in "Files" and "Input (exact), how to apply, output", which are the current patches.

## Default since 2026-12-08: build 16 replaces build 4

Until 2026-12-08 this folder held build 4 (826-byte IPS, Red output `4719f60e...`, Blue output `3b1f69cc...`). Build 16,
the newest draft in `history/gen1_rb/postgame-untested/b16/`, is now the default: it is build 4 plus the post-game of builds 5 to 11
(see `history/gen1_rb/postgame-untested/README.md`), all three starter balls in Professor Oak's lab, both Mt. Moon fossils, both
Fighting Dojo balls, and every gift Pokemon, both fossils and the Old Amber given again each time their map is entered
after the Hall of Fame. The patches here and `history/gen1_rb/postgame-untested/b16/` give the same ROM byte for byte (Red output
SHA-1 `ffb93427...`, CRC-32 `DD77BA59`; Blue output SHA-1 `8cf3b30f...`, CRC-32 `A2D4D52A`). The IPS files were made
from the b16 BPS output against a clean build of pret pokered `ba9c0568`, which reproduces the clean dumps.
Not checked for this promotion (the owner waived testing): playing the game on this build.


Status: **not yet played by a person**. These patches were built from the pret disassembly (pret/pokered): the unmodified build
reproduces the clean dump byte for byte, the changes were made in the source, and the patch is the difference between
the two builds. What was checked: every patch re-applies to its stated input and gives the stated output byte for
byte; no existing code or data moved (new code sits in unused space at the end of a bank); the RAM and save layout are
identical to the clean game. An automated tester then played Red, Blue and Yellow in an emulator by key presses: Surf and Fly on Pikachu and Raichu, the starter Raichu and its follower, the sailor, the dock without the ship, the truck Mew (running away, fainting it and catching it), the Pikachu's Beach minigame, the New York moves in wild battles and on gift Pokemon, and saves moved between the patched and the clean game, including a save made inside the dock (a save made there after the ship left shows the ship again on the clean game, but it cannot be boarded). Not played: link play and trades. Keep a backup of your save before you try them, and please report what misbehaves.

- **Pikachu and Raichu can learn Surf and Fly** from HM03 and HM02 (two bits in each one's TM/HM compatibility data).
  In Red and Blue a surfing Pikachu uses the normal surfing sprite.
- **The truck**: after the S.S. Anne has left, the sailor in Vermilion City still says so but lets you through, so
  you can return to the dock. The ship is gone: there is open water where it was, and the way onto it is closed.
  Surf to the walkway on the right, use STRENGTH from the party menu, then face the truck and press A: a
  **level 5 Mew** jumps out as a wild battle. If it faints or you run, it is there again the next time; once caught it
  is gone for good. Without STRENGTH the truck only shows a hint. The truck does not move.
- **Pokemon Center New York moves**: wild and gift Pokemon of the listed species have a 1 in 2 chance of knowing a
  move that was only ever given out at the Pokemon Center New York (table below).

- **Route 1 side grass**: after the Hall of Fame, a small patch of tall grass beside Route 1 opens, with level 100
  Pokemon that have top DVs, maximum stat experience and competitive moves. See "Route 1 side grass".
- **Post-game areas**: after the Hall of Fame sealed ponds, a lake, a grass strip on Route 2, fenced pockets in towns
  and routes, Lance's side room and a sixth S.S. ANNE cabin door open, using the game's own map blocks; the opened grass
  and water have the same level 100 encounters. See "Post-game areas".

## Route 1 side grass

- Where: Route 1, on the left (west) edge: a 2 by 4 patch of tall grass cut into the tree line (squares x 2-3,
  y 14-17). Trees close it on the other sides.
- When: only after you have entered the Hall of Fame (the Hall of Fame count in the save is 1 or more). Before that,
  Route 1 is the clean map and the patch cannot be entered.
- What lives there: one of 81 fully evolved or single-stage Pokemon, every one at **level 100**, at about 1 in 10
  steps (25/256). Each species is equally likely. The list includes Articuno, Zapdos, Moltres, Mewtwo and Mew.
- Hidden stats: half of them have the best DVs (all 15), the other half have Attack 15 and Defense, Speed and Special
  10, the spread that is shiny when the Pokemon is moved to Gold, Silver or Crystal. Their stat experience is already
  at the maximum (65535 in every stat), in battle and after the catch, in the party or in the PC box.
- Moves: each species knows a fixed set (the same 81 sets as Yellow, listed in `gen1_yellow/README.md`).
- Repel does not keep them away (a Repel only blocks wild Pokemon below your lead's level).
- Source: `block-sources/gb-gen1/red-blue/pokered/overlay/engine/overworld/unnerf_route1.asm` (included from
  `maps.asm`), table rows in `data/maps/unnerf_areas.asm`.

## Post-game areas

After the Hall of Fame (the saved Hall of Fame count is not 0) a table of the game's own map blocks is written into the
map in memory each time a map loads; with the count at 0 nothing is written. The map data in the ROM is unchanged. The
table in `data/maps/unnerf_areas.asm` has 169 block edits on 25 maps.

**Grass and water with level 100 encounters** (about 1 in 10 steps, 25/256, the same 81 sets as the Route 1 grass):

| Where | Encounters |
|---|---|
| Route 1 | grass x2-3 y14-17 |
| Route 2 | grass x0-7 y20-21 |
| Route 25 | water x56-59 y2-13 and x36-59 y14-17 (Surf) |
| Route 24 | water x16-19 y22-34 (Surf) |
| Route 6 | water x0-6 y32-35 (Surf) |
| Route 12 | water x16-18 y4-7 (Surf) |
| Fuchsia City | water x5-11 y16-18 (Surf) |
| Route 13 | water x4-34 y14-16 (Surf) |
| Route 14 | water x16-18 y20-49 (Surf) |

**Glitch rows**: the table also marks Route 14 from x 20 and from y 54 as glitch area (any tile, rate 15/256). That
area is outside the normal map and is the Glitch City of this patch; there the wild Pokemon are picked from a short
list of glitch Pokemon (`data/maps/unnerf_glitch.asm`, separate lists for Red and Blue) whose Pokedex entry is not yet
owned, at level 100.

**Other blocks opened** (ground, no encounter row): Route 1's top strips, Route 2's pockets, Route 3, Route 4,
Route 5, Route 8, Route 11, Route 18, Route 22, Route 23, Viridian City, Pewter City, Cerulean City, Vermilion City,
Saffron City and Lavender Town edges; Lance's room (the side chamber); one block on S.S. ANNE B1F.

**Not opened**: the Route 16 pond (`UNNERF_R16_SURF EQU 0` in `data/maps/unnerf_switches.asm`).

## Files

| File | For | What |
|---|---|---|
| `Red_UnNerf.ips` | Red | everything above, IPS (59334 bytes, 384 records) |
| `bps/Red_UnNerf.bps` | Red | the same change as a BPS (checks the input CRC32) |
| `Blue_UnNerf.ips` | Blue | everything above, IPS (59329 bytes, 383 records) |
| `bps/Blue_UnNerf.bps` | Blue | the same change as a BPS (checks the input CRC32) |

## Input (exact), how to apply, output

| Game | Clean input (No-Intro) | Input SHA-1 | Input CRC32 | Output SHA-1 | Output CRC32 |
|---|---|---|---|---|---|
| Red | `Pokemon - Red Version (USA, Europe) (SGB Enhanced).gb` | `ea9bcae617fdf159b045185467ae58b2e4a48b9a` | `9f7fdd53` | `06bce9303e402376c504346211efe508c906a76f` | `1f1566cc` |
| Blue | `Pokemon - Blue Version (USA, Europe) (SGB Enhanced).gb` | `d7037c83e1ae5b39bde3c30787637ba1d4c48ce2` | `d6da8a1a` | `dd59f0cc15969b0bb5009f7ce483ba2b799edd91` | `594bd617` |

Check your dump's SHA-1 first; other regions and revisions are not supported. The IPS files do not check the input; the
BPS files refuse a wrong input. Apply with Floating IPS, Lunar IPS, Rom Patcher JS or any IPS/BPS tool. The result must
have the output SHA-1 above. The ROM size is unchanged; the header checksums are already correct in the output.

Saves are compatible both ways with the clean game: nothing in the save file or in RAM was added or moved. The truck Mew uses three event flags the clean game never reads. A save made inside the dock loads in the clean game too (which then shows the ship again).

## What each change does (ROM offsets, the same in Red and Blue)

| Feature | Offset | Size | Where (pokered) |
|---|---|---|---|
| Surf and Fly | `0x38698`, `0x386B4` | 1 byte each | TM/HM bits of Pikachu and Raichu in `BaseStats` |
| Sailor | `0x19804` | 2 bytes | `VermilionCityDefaultScript`: `jr nz, .ship_departed` becomes `ret nz` |
| Sailor | `0x198B8`, `0x198EC` | 1 and 16 bytes | `VermilionCitySailor1Text`: the "ship set sail" branch also lets you pass, like the ticket branch |
| Dock | `0x1DB50` | 5 bytes | `VermilionDock_h` points at the new object data; the first instruction of `VermilionDock_Script` becomes a jump to the new script (the script and text addresses the game stores in the save stay the clean ones) |
| Dock | `0x1DCBF` | 2 bytes | the dock's one text entry (an unused text) now points at the truck text |
| Dock | `0x1ECC2` (about 346 bytes) | new | free space at the end of bank 7: the map script (removes the ship and its entrance once it has left, checks whether Mew was caught), the truck text and its script, the dock's object data with two sign events on the truck at (20,0) and (21,0) |
| New York moves | `0xF417` | 5 bytes | `_AddPartyMon`: the move fill goes through the new routine |
| New York moves | `0xFC4A` (about 155 bytes) | new | free space at the end of bank 3: routine and table |
| New York moves | `0x3EBC5` | 5 bytes | `LoadEnemyMonData`: the wild move fill goes through the new routine |
| New York moves | `0x3FBC8` (about 161 bytes) | new | free space at the end of bank `$0F`: routine and table |
| Header | `0x14E` | 2 bytes | global checksum |

## Pokemon Center New York moves in this patch

The New York machines (2001 to 2003) only served Gold, Silver and Crystal. These are the 33 species and move pairs from
that list where both the species and the move exist in Generation I, so the real ones could be traded back through the
Time Capsule. None of them can be obtained in the clean games.

| Species | Special move |
|---|---|
| Spearow | SonicBoom |
| Nidoran (female) | Lovely Kiss |
| Nidoran (male) | Lovely Kiss |
| Oddish | Leech Seed |
| Psyduck | Petal Dance, Tri Attack |
| Poliwag | Growth, Lovely Kiss |
| Machop | Thrash |
| Bellsprout | Lovely Kiss |
| Tentacool | Confuse Ray |
| Ponyta | Low Kick |
| Doduo | Low Kick |
| Magnemite | Agility |
| Voltorb | Agility |
| Onix | Sharpen |
| Drowzee | Amnesia |
| Cubone | Fury Attack |
| Lickitung | DoubleSlap |
| Horsea | Haze |
| Goldeen | Swords Dance |
| Scyther | SonicBoom |
| Pinsir | Rock Throw |
| Tauros | Quick Attack |
| Magikarp | Bubble |
| Lapras | Bite |
| Eevee | Growth |
| Omanyte | Rock Throw |
| Kabuto | Rock Throw |
| Aerodactyl | Rock Throw |
| Snorlax | Lovely Kiss, Splash |
| Dratini | Hydro Pump |

When it is decided: when the Pokemon itself is created. A wild Pokemon gets its hidden stats (DVs) at the moment the
battle starts, and the special move follows from them: an odd Special DV means it has the move (1 in 2), and for
Psyduck, Poliwag and Snorlax the Speed DV picks which of the two. The move goes into the first empty move slot, or over
the fourth move when all four are taken. A caught Pokemon keeps the same DVs, so it has the same move the wild one
showed in battle. Gift Pokemon (Eevee, Lapras, the fossils, the Magikarp) are decided when they are handed over. Known limit, found by a run on 2026-11-29: a gift that goes to the PC box because the party is full never gets the move (Lapras, 100 per game on Red and Blue: 0 of 90 odd-DV Lapras had Bite; with a free slot 55 of 55 did), so take gifts with a free slot in the party. Nothing
is decided when the save file is created: save in front of Snorlax and each attempt is a fresh roll. Trainers'
Pokemon are never affected.

Source: Bulbapedia, "List of PCNY event Pokemon distributions in Generation II".

## Notes

- A legality checker will flag a Pikachu or Raichu that knows Fly, a truck Mew with your own trainer name, and most Pokemon carrying a New York move. Surf on
  Pikachu is accepted only where the checker allows Pokemon Stadium moves.
- Link trades with a clean game work; the clean game treats these Pokemon as ordinary data.
- Not checked: real cartridges, link cable play, Pokemon Stadium.

## Untested post-game draft (2026-12-01)

`history/gen1_rb/postgame-untested/` (at the top of the Compendium) holds an **UNTESTED DRAFT**, written and built but never played. Un-Nerf build 11 for Red and Blue from the clean dump: Professor Oak battle, post-game areas with level 100 encounters, regenerating TMs and items, the Master Ball again, legendaries and both Snorlax again, Glitch City through Bill's capsules with a safe MissingNo. An automated emulator suite passed; no person has played it. Nothing above in this README changes. Read `history/gen1_rb/postgame-untested/README.md` first and keep a backup of your save.
