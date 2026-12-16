# Gen 2 - Pokemon Gold / Silver: Pikachu Surf and Fly, New York moves

## 2026-12-16: TMs never run out (emulator check below)

Teaching a TM no longer uses it up (`engine/items/tmhm.asm`: the ConsumeTM call is gone), and the 50 TMs carry the can't-toss attribute HMs have, so Toss and the mart's Sell refuse them. Three code bytes and 50 attribute bytes change; no address moves. Checked 2026-12-16 in PyBoy on every ROM of this folder: TM01 taught twice, count still 1 (the earlier build ends at 0). Toss and Sell were not run.
**UNTESTED BETA (build 4, 2026-11-23; no person has played a patched game yet).**

## 2026-12-08: one unified default patch (untested)

The default patch is now the only patch for this game. On top of everything it already held (take every choice,
trade with yourself, catch every Pokemon, the post-game, the event delivery man) it now builds in:

- LEVEL255: levels go past 100 up to 255; experience follows each growth curve.
- REMATCH (LIVE): after the Elite Four every Gym Leader, the Elite Four, the Champion and Red offer a rematch with a
  team generated in the game. The level follows the leader's won rematches: 100, 100, 150, 200, 250, 255, then 255.
  Talking to a leader after the Elite Four opens the rematch offer first. Saying no runs the leader's own script
  (the post-game TM again); after a won rematch the reward item comes first and then the leader's own script runs
  too (g2verify checks both paths for Falkner and Jasmine).
- GYMTEAMS: the first battle with every Gym Leader, Elite Four member, the Champion and Red uses a type-themed
  hackmons team (MultiBot team builder, `block-sources/shared/gymteams/data/<game>/gym.json`), six Pokemon at level
  255 (100 if LEVEL255 is out) with item and four moves. The team is filled in by the REMATCH ReadTrainer hook from a
  table in the REMATCH bank; link battles are left alone.
- Gen 2 has no 510 EV total, so EVTOTAL does not apply.

Each block is one `DEF` line in `includes.asm` (`UNC_LEVEL255`, `UNC_REMATCH`, `UNC_REMATCH_LIVE`, `UNC_GYMTEAMS`). With those lines
commented out the build is the previous default byte for byte. `block-sources/unified-g123/build.sh <out>` rebuilds
every Gen 1 and Gen 2 tree on the build PC (it reads the pret clones, rgbds 0.6.1 and the Gold/Silver livegen tables from local paths named at its top; the tables are not in the Compendium). The old post-game builds, caps and add-ons moved to `history/` (not in the catalog). The SHA-1 of every patch file, with its clean input and its result, is in `SHA1SUMS-unc-default.txt` at the top of the Compendium. Output hashes in the older sections below are the builds of their dates.


## 2026-12-08 update: the post-game is part of the default (untested)

After the Elite Four: TMs, vitamins and gifts come back on each map entry (69 rows), Elm's Master Ball comes back, Lugia, Ho-Oh, the
Vermilion Snorlax and the Red Gyarados come back, Raikou, Entei and Suicune are re-created when caught or defeated,
and Falkner, the Route 31 man and Jasmine give their TMs again. This is the `variant-default` post-game tree merged into the take-all overlay
(`block-sources/gb-gen2/*/overlay`); every post-game change is inside `IF DEF(UNC_POSTGAME)`. Comment out
`DEF UNC_POSTGAME EQU 1` in `includes.asm` to leave it out: that build gives the previous default (995089f4... / c38efc0b...) byte
for byte, which was checked.

After the Elite Four the Ilex Forest shrine gives a CELEBI once per Hall of Fame (a full party gets nothing and it
waits). On a Gold or Silver cartridge save PKHeX accepts only one Celebi: the Pokemon Center New York gift (level 5,
LEECH SEED, CONFUSION, RECOVER, HEAL BELL, OT PCNYa, met level 5 at location 127); a Crystal-style Ilex Forest
Celebi is legal only on a Virtual Console save. The shrine gives that Celebi, so it is legal. Each Hall of Fame entry
clears its flag (EVENT_ERIN_READY_FOR_REMATCH + 1, unused). Comment out `DEF UNC_GS_CELEBI EQU 1` in `includes.asm`
to leave it out: that build gives 774c9fbe... / e549ec3d... byte for byte (checked). Checked on the mGBA core for
Gold and Silver: nothing before the Elite Four; after it the gift matches the template; a second visit gives
nothing; a full party gets nothing; the Hall of Fame clears the flag. PKHeX 26.12.02 reports the given CELEBI legal
on the saved file; with its met data cleared it is illegal.

| Game | Output SHA-1 |
|---|---|
| Gold | `dc667817d1f034835e6b6f0ab6b56324eab1dd6c` |
| Silver | `6ccdce01ffc8fba7ff048aff3f5a8dd39e644689` |

Checked (mGBA core): on Crystal and Gold, three item flags set before the Elite Four stay set on entering their map,
and are cleared on entering it after EVENT_BEAT_ELITE_FOUR (the build without the post-game leaves them set); the
Pokemon Center delivery proof passes every check on Crystal, Gold and Silver; the patches re-apply to the clean dumps.
Not checked: playing it, the legendaries, the roamers, the TM givers.

## 2026-12-08 update: Pokemon Center event delivery is part of the default (untested)

A delivery man (scientist) stands in every Pokemon Center 1F. Each talk gives one random Pokemon Center New York event Pokemon or egg this save has not received. A full party gets nothing and nothing is recorded.
This was the separate PCEVENTS layer of branch `local/20261208-takeall-delivery` (commit df59a7f41); it is now built
into the default patch. To leave it out, comment out `DEF UNC_PCEVENTS EQU 1` in `includes.asm` and rebuild: that build gives the previous default
(Gold `4a8db72f...`, Silver `acb725fb...`) byte for byte, which was checked.

| Game | Output SHA-1 |
|---|---|
| Gold | `995089f41859e5aca143f6812858b4fd3e54ffb1` |
| Silver | `c38efc0bed3dd2671ac95db0aca2bdc308ebb915` |

Checked: rgbds 1.0.3 builds of the block-source overlay with the switch on give these outputs, the same ROMs as the
delivery layer; every IPS and BPS here re-applies to its clean input and gives them. Not checked: playing it.

## 2026-12-08 update: catch every version exclusive (untested, owner waived testing)

The default Gold and Silver patches now put each version exclusive in the wild on the maps where the other version has
it, in the same times of day and at the other version's level, so neither game needs the other one: Gold gets Ekans,
Arbok, Vulpix, Meowth, Persian, Ledyba, Ledian, Delibird, Phanpy, Donphan and Skarmory; Silver gets Sandshrew, Sandslash,
Growlithe, Mankey, Primeape, Spinarak, Ariados, Gligar, Teddiursa, Ursaring and Mantine. Ninetales, Arcanine and the
other evolutions come from evolving them. The Caterpie and Weedle lines are left alone because the Bug-Catching Contest
has both in both games. Gen 2 records no origin game, so a caught Pokemon is the same as one from the other version.
Only wild encounter tables change; each Pokemon takes one slot from a Pokemon that is still found in the same time of
day on that map. Where none was spare (marked *), it takes the slot the other version uses for it, and that Pokemon is
then found at the other times of day or on other maps. The Pokemon that only come from a Gen 1 game (the Kanto
starters, the Kanto legendary birds, Mewtwo, Mew, the Kanto fossils) and Celebi are unchanged.

The edited tables are in `block-sources/gb-gen2/gold-silver/pokegold/overlay/data/wild/`, written by
`block-sources/gb-gen2/tools/gen2_catch_all.py gs <pokegold tree> - <out>` from the pret tables.

Gold:

| Map | Pokemon (level) and the slot it takes |
|---|---|
| Ice Path 1F | morn Delibird Lv 22 for one Zubat; day Delibird Lv 22 for one Swinub; nite Delibird Lv 22 for one Zubat |
| Ice Path B1F | morn Delibird Lv 22 for one Zubat; day Delibird Lv 22 for one Swinub; nite Delibird Lv 22 for one Zubat |
| Ice Path B2F Mahogany Side | morn Delibird Lv 23 for one Zubat; day Delibird Lv 23 for one Swinub; nite Delibird Lv 23 for one Zubat |
| Ice Path B2F Blackthorn Side | morn Delibird Lv 23 for one Zubat; day Delibird Lv 23 for one Swinub; nite Delibird Lv 23 for one Zubat |
| Ice Path B3F | morn Delibird Lv 24 for one Zubat; day Delibird Lv 24 for one Swinub; nite Delibird Lv 24 for one Zubat |
| Silver Cave Room 1 | morn Donphan Lv 44 for one Graveler; day Donphan Lv 44 for one Graveler; nite Donphan Lv 44 for one Graveler |
| Silver Cave Room 2 | morn Donphan Lv 47 for one Quagsire; day Donphan Lv 47 for one Quagsire; nite Donphan Lv 47 for one Larvitar |
| Silver Cave Room 3 | morn Donphan Lv 50 for one Golbat; day Donphan Lv 50 for one Golbat; nite Donphan Lv 50 for one Golbat |
| Silver Cave Item Rooms | morn Donphan Lv 47 for one Quagsire; day Donphan Lv 47 for one Quagsire; nite Donphan Lv 47 for one Larvitar |
| Route 30 | morn Ledyba Lv 3 for one Pidgey |
| Route 31 | morn Ledyba Lv 4 for one Pidgey* |
| Route 32 | morn Ekans Lv 4 for one Rattata; day Ekans Lv 4 for one Rattata; nite Ekans Lv 4 for one Wooper |
| Route 33 | morn Ekans Lv 7 for one Rattata; day Ekans Lv 7 for one Rattata; nite Ekans Lv 7 for one Rattata |
| Route 36 | morn Vulpix Lv 13 for one Pidgey; day Vulpix Lv 13 for one Nidoran M*; nite Vulpix Lv 13 for one Hoothoot |
| Route 37 | morn Ledyba Lv 13 for one Pidgey; morn Vulpix Lv 14 for one Pidgey; day Vulpix Lv 14 for one Pidgey; nite Vulpix Lv 14 for one Stantler* |
| Route 38 | morn Meowth Lv 16 for one Rattata*; day Meowth Lv 16 for one Rattata*; nite Meowth Lv 16 for one Rattata |
| Route 39 | morn Meowth Lv 16 for one Tauros; day Meowth Lv 16 for one Tauros; nite Meowth Lv 16 for one Rattata |
| Route 45 | morn Phanpy Lv 20 for one Graveler; morn Skarmory Lv 27 for one Graveler; day Phanpy Lv 20 for one Graveler; day Skarmory Lv 27 for one Graveler; nite Phanpy Lv 20 for one Graveler; nite Skarmory Lv 27 for one Graveler |
| Silver Cave Outside | morn Donphan Lv 42 for one Dodrio; day Donphan Lv 42 for one Dodrio; nite Donphan Lv 42 for one Sneasel |
| Victory Road | morn Donphan Lv 33 for one Onix; day Donphan Lv 33 for one Onix; nite Donphan Lv 33 for one Onix |
| Route 2 | morn Ledian Lv 7 for one Pikachu; morn Ledyba Lv 3 for one Pikachu |
| Route 3 | morn Arbok Lv 10 for one Rattata; morn Ekans Lv 8 for one Spearow; day Arbok Lv 10 for one Rattata; day Ekans Lv 8 for one Spearow; nite Arbok Lv 10 for one Rattata; nite Ekans Lv 8 for one Rattata |
| Route 4 | morn Arbok Lv 10 for one Rattata; morn Ekans Lv 8 for one Spearow; day Arbok Lv 10 for one Rattata; day Ekans Lv 8 for one Spearow; nite Arbok Lv 10 for one Rattata; nite Ekans Lv 8 for one Rattata |
| Route 5 | morn Meowth Lv 14 for one Pidgey; day Meowth Lv 14 for one Pidgey; nite Meowth Lv 14 for one Oddish |
| Route 6 | morn Meowth Lv 14 for one Pidgey; day Meowth Lv 14 for one Pidgey; nite Meowth Lv 14 for one Oddish |
| Route 7 | morn Meowth Lv 17 for one Rattata; morn Persian Lv 19 for one Rattata; morn Vulpix Lv 18 for one Rattata; day Meowth Lv 17 for one Rattata; day Persian Lv 19 for one Rattata; day Vulpix Lv 18 for one Spearow*; nite Meowth Lv 17 for one Murkrow; nite Persian Lv 19 for one Murkrow; nite Vulpix Lv 18 for one Houndour |
| Route 8 | morn Meowth Lv 17 for one Pidgeotto; morn Vulpix Lv 18 for one Pidgeotto; day Meowth Lv 17 for one Pidgeotto; day Vulpix Lv 18 for one Pidgeotto; nite Meowth Lv 17 for one Noctowl; nite Vulpix Lv 18 for one Noctowl |
| Route 26 | morn Arbok Lv 30 for one Doduo; day Arbok Lv 30 for one Dodrio; nite Arbok Lv 30 for one Quagsire |
| Route 27 | morn Arbok Lv 28 for one Doduo; day Arbok Lv 28 for one Raticate; nite Arbok Lv 28 for one Raticate |
| Route 28 | morn Donphan Lv 40 for one Dodrio; day Donphan Lv 40 for one Dodrio; nite Donphan Lv 40 for one Rapidash |
| Route 38 (swarm table) | morn Meowth Lv 16 for one Tauros; day Meowth Lv 16 for one Tauros; nite Meowth Lv 16 for one Tauros |

Silver:

| Map | Pokemon (level) and the slot it takes |
|---|---|
| Union Cave 1F | morn Sandshrew Lv 6 for one Rattata; day Sandshrew Lv 6 for one Rattata; nite Sandshrew Lv 6 for one Rattata |
| Union Cave B1F | morn Sandshrew Lv 8 for one Rattata; day Sandshrew Lv 8 for one Rattata; nite Sandshrew Lv 8 for one Rattata |
| Silver Cave Room 1 | morn Ursaring Lv 44 for one Graveler; day Ursaring Lv 44 for one Graveler; nite Ursaring Lv 44 for one Graveler |
| Silver Cave Room 2 | morn Ursaring Lv 47 for one Quagsire; day Ursaring Lv 47 for one Quagsire; nite Ursaring Lv 47 for one Larvitar |
| Silver Cave Room 3 | morn Ursaring Lv 50 for one Golbat; day Ursaring Lv 50 for one Golbat; nite Ursaring Lv 50 for one Golbat |
| Silver Cave Item Rooms | morn Ursaring Lv 47 for one Quagsire; day Ursaring Lv 47 for one Quagsire; nite Ursaring Lv 47 for one Larvitar |
| Route 30 | nite Spinarak Lv 3 for one Hoothoot |
| Route 31 | nite Spinarak Lv 4 for one Hoothoot |
| Route 36 | morn Growlithe Lv 13 for one Pidgey; day Growlithe Lv 13 for one Nidoran F*; nite Growlithe Lv 13 for one Hoothoot |
| Route 37 | morn Growlithe Lv 14 for one Stantler*; day Growlithe Lv 14 for one Pidgey; nite Growlithe Lv 14 for one Hoothoot; nite Spinarak Lv 13 for one Hoothoot |
| Route 42 | morn Mankey Lv 15 for one Mareep; day Mankey Lv 15 for one Mareep; nite Mankey Lv 15 for one Mareep |
| Route 45 | morn Gligar Lv 24 for one Graveler; morn Teddiursa Lv 20 for one Graveler; day Gligar Lv 24 for one Graveler; day Teddiursa Lv 20 for one Graveler; nite Gligar Lv 24 for one Graveler; nite Teddiursa Lv 20 for one Graveler |
| Silver Cave Outside | morn Ursaring Lv 42 for one Dodrio; day Ursaring Lv 42 for one Dodrio; nite Ursaring Lv 42 for one Sneasel |
| Mount Moon | morn Sandshrew Lv 8 for one Zubat; morn Sandslash Lv 10 for one Geodude; day Sandshrew Lv 8 for one Zubat; day Sandslash Lv 10 for one Geodude; nite Sandshrew Lv 8 for one Zubat; nite Sandslash Lv 10 for one Geodude |
| Victory Road | morn Ursaring Lv 33 for one Onix; day Ursaring Lv 33 for one Onix; nite Ursaring Lv 33 for one Onix |
| Route 2 | nite Ariados Lv 7 for one Noctowl; nite Spinarak Lv 3 for one Hoothoot |
| Route 7 | morn Growlithe Lv 18 for one Rattata; day Growlithe Lv 18 for one Spearow*; nite Growlithe Lv 18 for one Houndour |
| Route 8 | morn Growlithe Lv 18 for one Pidgeotto; day Growlithe Lv 18 for one Pidgeotto; nite Growlithe Lv 18 for one Kadabra |
| Route 9 | morn Mankey Lv 13 for one Spearow; morn Primeape Lv 15 for one Raticate; day Mankey Lv 13 for one Spearow; day Primeape Lv 15 for one Raticate; nite Mankey Lv 13 for one Rattata; nite Primeape Lv 15 for one Raticate |
| Route 26 | morn Sandslash Lv 28 for one Raticate; day Sandslash Lv 28 for one Raticate; nite Sandslash Lv 28 for one Raticate |
| Route 27 | morn Sandslash Lv 30 for one Dodrio; day Sandslash Lv 30 for one Dodrio; nite Sandslash Lv 30 for one Quagsire |
| Route 28 | morn Ursaring Lv 40 for one Dodrio; day Ursaring Lv 40 for one Dodrio; nite Ursaring Lv 40 for one Rapidash |
| Route 41 (water) | any Mantine Lv 20 for one Tentacool |

| Game | Output SHA-1 | Output CRC32 |
|---|---|---|
| Gold | `4a8db72f2cf89cf5687c7477809a87e041e60eec` | `D88C044D` |
| Silver | `acb725fb2ca41c49eb667b81e18b0fea0df5173e` | `BAEFE699` |

Checked: the ROM assembles and links, each patch applies to its clean input and gives the output above, and only the
wild tables (bank 10), the header checksum and the Stadium checksums at the end of the ROM differ from the take-all
build below. Not checked: playing it.

## 2026-12-08 update: take-all and trading with yourself (untested, owner waived testing)

The default patches here are now rebuilt from `block-sources/gb-gen2/gold-silver/pokegold/overlay/` (LEVEL255,
REMATCH and the facility blocks left out) on the pret commit in its `UPSTREAM.txt`. They still contain everything
below, plus:

- **Every Elm's lab starter ball can be taken.** After your first pick the other two balls ask Elm's own question for that Pokemon (for example "TOTODILE, the water POKeMON?"; seen in an emulator 2026-12-09 in Gold and Silver, all three taken). A full
  party sends the Pokemon to the PC box; a full box refuses and the ball stays.
- **Bill's EEVEE can be taken 5 times** (Goldenrod, Bill's family house), with the same party/box rule.
- **Trading with yourself.** Talk to the trade receptionist upstairs in any Pokemon Center. With a link cable and a
  second game it works as before. When no friend answers she asks "Trade by yourself?": pick a Pokemon, the normal
  trade animation plays, the same Pokemon comes back, and trade evolutions happen (KADABRA, MACHOKE, GRAVELER, HAUNTER,
  and ONIX, SCYTHER, SEADRA, POLIWHIRL, SLOWPOKE, PORYGON holding their item). Nothing else changes in the party. EGGS
  cannot be traded this way.

| Game | Output SHA-1 | Output CRC32 |
|---|---|---|
| Gold | `d7aacbaa7beeb7d7c93de89aff597363a3838786` | `E3FDD4C9` |
| Silver | `3a7b178baf291983d48f4b4dc4b49462214f19e8` | `57430DFE` |

Checked: each patch applies to its clean input and gives the output above; the ROM assembles and links, and every
byte of the earlier build 4 patch is still in it (only the header checksums differ). Not checked: playing it. The
sizes, hashes and offsets further down describe build 4, except the tables in "Files" and "Input (exact), how to apply, output", which are the current patches. The `history/gen2_gs/postgame-untested/` patches and the add-ons are unchanged
and are still built over build 4.


Status: **not yet played by a person**. These patches were built from the pret disassembly (pret/pokegold): the unmodified build
reproduces the clean dump byte for byte, the changes were made in the source, and the patch is the difference between
the two builds. What was checked: every patch re-applies to its stated input and gives the stated output byte for
byte; no existing code or data moved (new code sits in unused space at the end of a bank); the RAM and save layout are
identical to the clean game. An automated tester then played Gold and Crystal 1.0 in an emulator by key presses (Silver and Crystal 1.1 were only booted): saves both ways, Surf and Fly, the New York moves on wild Pokemon and hatched eggs, and in Crystal Battle Tower runs with legendaries, levelled to the room and restored after a win, a loss and quitting. Not played: link play. Keep a backup of your save before you try them, and please report what misbehaves.

- **Pikachu and Raichu can learn Surf and Fly** from HM03 and HM02 (two bits in each one's TM/HM compatibility data).
  The clean game already shows the surfing Pikachu sprite when a Pikachu uses Surf.
- **Pokemon Center New York moves**: wild Pokemon and hatching eggs of the listed species have a 1 in 2 chance of
  knowing one of the moves that were only given out at the Pokemon Center New York (table below).

Gold and Silver have no Battle Tower, so there is no ban list to remove here.

## Files

| File | For | What |
|---|---|---|
| `Gold_UnNerf.ips` | Gold | everything above, IPS (111265 bytes, 1159 records) |
| `bps/Gold_UnNerf.bps` | Gold | the same change as a BPS (checks the input CRC32) |
| `Silver_UnNerf.ips` | Silver | everything above, IPS (111067 bytes, 1127 records) |
| `bps/Silver_UnNerf.bps` | Silver | the same change as a BPS (checks the input CRC32) |

## Input (exact), how to apply, output

| Game | Clean input (No-Intro) | Input SHA-1 | Input CRC32 | Output SHA-1 | Output CRC32 |
|---|---|---|---|---|---|
| Gold | `Pokemon - Gold Version (USA, Europe) (SGB Enhanced) (GB Compatible).gbc` | `d8b8a3600a465308c9953dfa04f0081c05bdcb94` | `6bde3c3e` | `81e0b602843b39b4be156b2f6b66e22390ee5afd` | `7b2c1f6b` |
| Silver | `Pokemon - Silver Version (USA, Europe) (SGB Enhanced) (GB Compatible).gbc` | `49b163f7e57702bc939d642a18f591de55d92dae` | `8ad48636` | `b1cb03ad2a2be1e78e9b2e50763c4f702efb930a` | `fc76e6e5` |

Check your dump's SHA-1 first; other regions and revisions are not supported. The IPS files do not check the input; the
BPS files refuse a wrong input. Apply with Floating IPS, Lunar IPS, Rom Patcher JS or any IPS/BPS tool. The result must
have the output SHA-1 above. The ROM size is unchanged; the header checksums are already correct in the output.

Saves are compatible both ways with the clean game: nothing in the save file or in RAM was added or moved. 

## What each change does (ROM offsets, the same in Gold and Silver)

| Feature | Offset | Size | Where (pokegold) |
|---|---|---|---|
| Surf and Fly | `0x51E29`, `0x51E49` | 1 byte each | TM/HM bits of Pikachu and Raichu in `BaseData` |
| New York moves | `0x3E93B` | 5 bytes | `LoadEnemyMon.WildMoves`: the wild move fill goes through the new routine |
| New York moves | `0x3FE9B` (about 320 bytes) | new | free space at the end of bank `$0F`: routine and table |
| New York moves | `0x173AB` | 5 bytes | `HatchEggs`: the stat calculation goes through the new routine |
| New York moves | `0x1783E` (about 43 bytes) | new | free space at the end of bank 5: the hatch routine |
| Checksums | `0x14E`, `0x1FFDFE` to `0x1FFFFF` (8 bytes) | | header checksum and the Pokemon Stadium 2 checksums the build tool writes |

## Pokemon Center New York moves in this patch

All 118 species and move pairs of the egg distributions at the Pokemon Center New York (2001 to 2003), as listed by
Bulbapedia ("List of PCNY event Pokemon distributions in Generation II"). The real ones were level 5 eggs with one
special move added to the normal starting moves.

| Species | Special move(s) |
|---|---|
| Bulbasaur | AncientPower |
| Charmander | Crunch |
| Squirtle | Zap Cannon |
| Spearow | SonicBoom |
| Nidoran (female) | Lovely Kiss, Moonlight, Sweet Kiss |
| Nidoran (male) | Lovely Kiss, Morning Sun, Sweet Kiss |
| Zubat | Flail |
| Oddish | Leech Seed |
| Paras | Synthesis |
| Psyduck | Petal Dance, Tri Attack |
| Poliwag | Growth, Lovely Kiss, Sweet Kiss |
| Abra | Foresight |
| Machop | False Swipe, Thrash |
| Bellsprout | Lovely Kiss, Sweet Kiss |
| Tentacool | Confuse Ray |
| Geodude | Rapid Spin |
| Ponyta | Low Kick |
| Magnemite | Agility |
| Farfetch'd | Fury Cutter |
| Doduo | Low Kick |
| Seel | Flail |
| Onix | Sharpen |
| Drowzee | Amnesia |
| Krabby | Metal Claw |
| Voltorb | Agility |
| Exeggcute | Sweet Scent |
| Cubone | Fury Attack |
| Lickitung | DoubleSlap |
| Chansey | Sweet Scent |
| Tangela | Synthesis |
| Kangaskhan | Faint Attack |
| Horsea | Haze |
| Goldeen | Swords Dance |
| Staryu | Twister |
| Mr. Mime | Mind Reader |
| Scyther | SonicBoom |
| Pinsir | Rock Throw |
| Tauros | Quick Attack |
| Magikarp | Bubble, Reversal |
| Lapras | Bite, Future Sight |
| Eevee | Growth |
| Porygon | Barrier |
| Omanyte | Rock Throw |
| Kabuto | Rock Throw |
| Aerodactyl | Rock Throw |
| Snorlax | Lovely Kiss, Splash, Sweet Kiss |
| Dratini | Hydro Pump |
| Chikorita | Petal Dance |
| Cyndaquil | Double-Edge |
| Totodile | Submission |
| Sentret | Dizzy Punch |
| Hoothoot | Night Shade |
| Ledyba | Barrier |
| Spinarak | Growth |
| Chinchou | Light Screen |
| Pichu | Dizzy Punch, Petal Dance, Scary Face, Sing |
| Cleffa | Petal Dance, Scary Face, Swift |
| Igglybuff | Mimic, Petal Dance, Scary Face |
| Natu | Safeguard |
| Marill | Dizzy Punch, Hydro Pump, Scary Face |
| Sudowoodo | Substitute |
| Hoppip | Agility |
| Aipom | Mimic |
| Sunkern | Splash |
| Yanma | Steel Wing, Sweet Kiss |
| Wooper | Belly Drum, Scary Face |
| Murkrow | Beat Up |
| Misdreavus | Hypnosis |
| Wobbuffet | Mimic |
| Pineco | Substitute |
| Dunsparce | Fury Attack, Horn Drill |
| Snubbull | Lovely Kiss |
| Qwilfish | Double-Edge |
| Heracross | Seismic Toss |
| Sneasel | Moonlight |
| Teddiursa | Sweet Scent |
| Swinub | Whirlwind |
| Remoraid | Amnesia, Mist |
| Delibird | Pay Day, Spikes |
| Mantine | Gust |
| Skarmory | Fury Cutter |
| Phanpy | Absorb |
| Stantler | Safeguard |
| Tyrogue | Rage |
| Smoochum | Metronome, Petal Dance |
| Elekid | Dizzy Punch, Pursuit |
| Magby | Faint Attack |
| Miltank | Mega Kick |
| Larvitar | Rage |

When it is decided:

- **Wild and fixed encounters**: when the battle starts. With a 1 in 2 chance one of the species' special moves (picked
  at random when there are several) goes into the first empty move slot, or over the fourth move when all four are
  taken. Fixed encounters such as Snorlax, Lapras and Sudowoodo use the same routine, so saving in front of them and
  trying again is a fresh roll. A caught Pokemon keeps the moves it had in battle.
- **Eggs**: at the moment the egg hatches, with the same 1 in 2 chance. This is how the babies, the starters and Eevee
  can get theirs. It applies to every hatching egg of a listed species, including gift eggs.
- Nothing is decided when the save file is created. Trainers' Pokemon are never affected.

Moves introduced in Generation II stop a Pokemon from going through the Time Capsule, exactly as for the real event
Pokemon.

## Notes

- A legality checker will flag a Pikachu or Raichu that knows Fly, and most Pokemon carrying a New York move. Surf on
  Pikachu is accepted only where the checker allows Pokemon Stadium moves.
- Link trades with a clean game work; the clean game treats these Pokemon as ordinary data.
- Not checked: real cartridges, link cable play, Pokemon Stadium.

## Untested post-game draft (2026-12-01)

`history/gen2_gs/postgame-untested/` (at the top of the Compendium) holds an **UNTESTED DRAFT**, written and built but never played. Post-game for Gold and Silver (on top of build 4, from the clean dump): TMs, vitamins and gifts come back, Lugia/Ho-Oh and the three roaming beasts come back, a new Ilex shrine Celebi battle. Nothing above in this README changes. Read `history/gen2_gs/postgame-untested/README.md` first and keep a backup of your save.
