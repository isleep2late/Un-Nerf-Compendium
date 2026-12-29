# Gen 1 - Pocket Monsters Pikachu (Japanese Yellow): Pikachu Surf and Fly, the starter evolves and still follows, the truck, New York moves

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
**UNTESTED DRAFT, now the default Pikachu patch (2026-12-07).** Build 13. No person has played it yet; keep a backup of your save.


## 2026-12-09: trading with yourself waits for YES / NO (UNTESTED)

The "Trade by yourself?" question in the Cable Club answered itself: the menu's auto-answer counter
(`wMenuJoypadPollCount`) was still set from the link check. It is now cleared before the YES / NO box
(`engine/link/unnerf_self_trade.asm` in this game's overlay under `block-sources/gb-gen1/`), and the patches were
rebuilt. Current SHA-1 values of every patch, input and result are in `SHA1SUMS.txt` in this folder. Output hashes in the older sections below are the builds of their dates. Not played in this game; the same one-line fix was checked in an emulator on Red (see `gen1_rb/README.md`).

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



## 2026-12-08 update: Pokemon Center event delivery (untested)

A delivery man (scientist) stands in the 11 Pokemon Centers (tile 12,4). Each talk gives one random real Japanese
event Pokemon the save has not had yet: the Nintendo Space World '99 MEW (OT マクハリ, level 5, POUND, DVs A1C5,
random ID) and the 9 Pokemon Stadium gifts (OT スタジアム, ID 1999, the gift's level and moves, Gorgeous Box catch
rate). The two earlier Japanese MEW events (Space World '97 and the Hobby Fair, OT マリオ and フクオカ) were
Red/Green/Blue only, so Pikachu has 10 events. A full party gets nothing and nothing is recorded; when all are given
he says so. The record is 2 bytes at wGameProgressFlagsEnd + 8 (saved, unused, zero in every old save).

Source: `block-sources/gb-gen1/pikachu-japanese/pokeyellow-jp/overlay/`, switch `DEF UNC_PCEVENTS EQU 1` in
`constants/unnerf_constants.asm`; comment it out and the build gives the previous patches byte for byte (checked on
all four revisions). The table comes from `builders/ue1a12-pc-events/gen_table_jp.py pikachu`. To make room in Rev 0
to Rev 2, the leftover data at the end of banks $11, $12, $17 and $1D is shortened.

| Revision | Output SHA-1 |
|---|---|
| Pikachu (Rev 0) | `361e8171d94b994e8b7070e99e0e082b3b833c90` |
| Pikachu Rev 1 | `b65055fdbc272b9a3230720957f1422f17b505c4` |
| Pikachu Rev 2 | `6fd51299cfb9d52391c95ecb1eb9e0025c76aa7a` |
| Pikachu Rev 3 | `0f01e863d53e5765333c0a53cd6d3e157bbd0207` |

Checked on each revision on the mGBA core, from a save made before the change: 10 different Centers' talks give the
10 events once each, each matching its template; a full party waits; the record survives an in-game save and reload;
the eleventh talk gives nothing. PKHeX (26.12.02, Japanese save) reports all 40 gifts legal; a MEW with a non-event
OT is reported illegal. The switch-off build gives no gift. Not checked: playing it.

## 2026-12-08 update: catch every Pokemon (untested, owner waived testing)

All four Pikachu patches (Rev 0 to Rev 3) now have the Pokemon the game lacks, on the maps where Red or Green has them,
so the Pokedex can be completed in one game (Mew stays an event Pokemon). The placements are the same as in
`gen1_yellow`: each takes one wild slot, at the Red / Green level, from a Pokemon still found elsewhere on that map.
JYNX comes from a man in Melanie's house in Cerulean City who trades his JYNX まさこ for a POLIWHIRL, once (Melanie and
her BULBASAUR are unchanged). To make room, Melanie's house (its header, script, objects and a copy of the house
blocks) moved to its own section, `Un-Nerf Cerulean Melanies House`, in free space. Gen 1 records no origin game.
Rebuilt from `block-sources/gb-gen1/pikachu-japanese/pokeyellow-jp/overlay/` on pokeyellow-jp `f282e72a`.

| Map | Pikachu (all revisions) |
|---|---|
| Cerulean Cave 1F | Arbok (in place of one Golbat slot) |
| Cerulean Cave B1F | Arbok (in place of one Golbat slot) |
| Pokemon Mansion 1F | Koffing (in place of one Growlithe slot), Weezing (in place of one Growlithe slot) |
| Pokemon Mansion 2F | Koffing (in place of one Grimer slot), Weezing (in place of one Grimer slot) |
| Pokemon Mansion 3F | Koffing (in place of one Grimer slot), Weezing (in place of one Grimer slot), Magmar (in place of one Rattata slot) |
| Pokemon Mansion B1F | Koffing (in place of one Raticate slot), Weezing (in place of one Raticate slot), Magmar (in place of one Ditto slot) |
| Power Plant | Electabuzz (in place of one Magnemite slot) |
| Route 1 0 | Ekans (in place of one Magnemite slot) |
| Route 1 1 | Ekans (in place of one Drowzee slot) |
| Route 2 | Weedle (in place of one Pidgey slot) |
| Route 2 3 | Ekans (in place of one Nidorino slot), Arbok (in place of one Nidorina slot) |
| Route 2 4 | Weedle (in place of one Pidgey slot), Kakuna (in place of one Oddish slot) |
| Route 2 5 | Weedle (in place of one Pidgey slot), Kakuna (in place of one Oddish slot) |
| Route 4 | Ekans (in place of one Spearow slot) |
| Route 8 | Ekans (in place of one Pidgey slot) |
| Route 9 | Ekans (in place of one Nidoran♂ slot) |
| Viridian Forest | Weedle (in place of one Caterpie slot), Kakuna (in place of one Caterpie slot) |

| Revision | Output SHA-1 | Output CRC32 |
|---|---|---|
| Rev 0 | `182cddc648e360c9affb2a0c90ad021583b283fc` | `BF4DA145` |
| Rev 1 | `882da4dd0ba163d6343b0155f3d16054e246e9bf` | `1ACCA767` |
| Rev 2 | `b7cea30d8a5976e04f187ee8ffa45fcdb3ebfca5` | `14AE70E5` |
| Rev 3 | `148a4986be5c99dac1609490a97f098b41b9a2b7` | `EA4275BF` |

Checked: every revision assembles and links, and each IPS and BPS applies to its clean input and gives the output
above. Not checked: playing it, including the new trade.

## 2026-12-08 update: trading with yourself (untested, owner waived testing)

The default patches here are now build 13 plus one change, rebuilt from
`block-sources/gb-gen1/pikachu-japanese/pokeyellow-jp/overlay/` (LEVEL255 and REMATCH off) on pokeyellow-jp `f282e72a`:
talk to the Cable Club receptionist upstairs in any Pokemon Center. With a link cable and a second game it works as
before. With nobody linked she asks whether you want to trade with yourself: pick a Pokemon, the normal trade
animation plays, the same Pokemon comes back, and KADABRA, MACHOKE, GRAVELER and HAUNTER evolve as after a real
trade. Nothing is added to or removed from the party. Already in build 13: the EEVEE and CLEFAIRY lab balls, both
Mt. Moon fossils and both Fighting Dojo balls can be taken.

| Revision | Patch | Output SHA-1 | Output CRC32 |
|---|---|---|---|
| Rev 0 | `Pikachu_UnNerf.ips` | `cba63cb827622aff8c7601f5a6773425f9ac3c9f` | `F2DB854B` |
| Rev 1 | `Pikachu11_UnNerf.ips` | `34ad103f78ba3abf4ca67618ce4bb1563efdadda` | `AD0A0830` |
| Rev 2 | `Pikachu12_UnNerf.ips` | `282d18c22f0abef60229520caed4f3fbf8c38043` | `C5486BD9` |
| Rev 3 | `Pikachu13_UnNerf.ips` | `4d85be337b4a868c3764f2cc8f410b46ff3763e1` | `B5F43357` |

Checked: each patch applies to its clean input and gives the output above; the ROMs assemble and link. Not checked:
playing them. The patches here are no longer the same files as `history/gen1_yellow_jp/postgame-untested/b13/`, which is unchanged; the
add-ons in `history/addons/pocket-monsters-pikachu-japan-*` are still built over build 13 and do not apply over these ROMs
until they are rebuilt. Older hashes further down describe earlier builds.

## Default since 2026-12-07: build 13 replaces the beta

Until 2026-12-07 this folder held the beta (798-byte IPS files). Build 13, which was the newest draft in
`history/gen1_yellow_jp/postgame-untested/b13/`, is now the default for all four revisions. It contains everything below plus the post-game
of builds 5 to 13, including the CLEFAIRY ball in Professor Oak's lab and the EEVEE ball that stays on the table. The
build-by-build changes are listed in `history/gen1_yellow_jp/postgame-untested/b13/README.md`, and the post-game itself in
`history/gen1_yellow_jp/postgame-untested/README.md`. The patches here and in `history/gen1_yellow_jp/postgame-untested/b13/` are the same files. They were rebuilt
from the Compendium's source overlay (`block-sources/gb-gen1/pikachu-japanese/pokeyellow-jp/overlay/`, with the LEVEL255
and REMATCH add-ons off) on pokeyellow-jp `f282e72a`, whose unmodified build reproduces each clean dump, and gave the
same four ROMs byte for byte. The ROM-offset table further down describes the beta changes only.

**The lab balls, checked on an emulator core (libmgx, by key presses) on 2026-12-07** on all four revisions, each from
a new game: Oak's intro, the rival takes EEVEE, the player gets PIKACHU; both balls stay on the table. The CLEFAIRY ball
gives CLEFAIRY at level 5 and is gone afterwards; after the rival battle the EEVEE ball gives EEVEE at level 5 and is
gone for good. Final party PIKACHU, CLEFAIRY, EEVEE; 9 of 9 checks passed on each revision. On a save whose rival scene
was played on the beta, the EEVEE ball does not come back (that scene already removed it). Not checked: real
cartridges, and playing the rest of the game to the end on this build.
Status: **not yet played by a person**. This is the Japanese counterpart of `gen1_yellow`: the same changes, made in the
Japanese game, with the game's text left in Japanese (the three new truck messages are written in kana). The patches
were built from the disassembly of the Japanese game (Narishma-gb/pokeyellow-jp, commit f282e72a): the unmodified build
reproduces all four revisions byte for byte, the changes were made in the source, and each patch is the difference
between the two builds of one revision. What was checked: every patch re-applies to its stated input and gives the
stated output byte for byte; no existing code or data moved; the RAM and save layout are identical to the clean game.
An automated tester then played all four revisions in an emulator (PyBoy) by key presses: Surf and Fly taught to Pikachu
and Raichu from HM03 and HM02, surfing on Pikachu, the starter Raichu and its follower, the sailor, the dock without the
ship, the truck Mew (running away, fainting it and catching it), the Pikachu's Beach minigame, the New York moves in
wild battles and on the gift Eevee, and saves moved between the patched and the clean game, including a save made
inside the dock. Not played: link play and trades, real hardware. Keep a backup of your save before you try them, and
please report what misbehaves.

**There is no English form of this patch.** No English translation of Japanese Yellow was available to build on, and
none was written for this. The English translation projects used for Red, Green and Blue do not cover Yellow.

- **Pikachu and Raichu can learn Surf and Fly** from HM03 and HM02 (two bits in each one's TM/HM compatibility data).
  The clean game already shows the surfing Pikachu sprite for any Pikachu that knows Surf and already opens the
  Pikachu's Beach minigame for it; with HM03 this no longer needs a Pikachu from the Nintendo 64 games.
- **The starter Pikachu can evolve**: the Thunder Stone is no longer refused. A Raichu with your trainer ID and name
  counts as the starter: it keeps walking behind you (drawn as Pikachu, as the game has no other follower picture) and
  keeps its friendship, mood, voice and face screens. The surfing sprite and the beach minigame stay Pikachu-only.
- **The truck**: after the S.S. Anne has left, the sailor in Vermilion City still says so but lets you through, so
  you can return to the dock. The ship is gone: there is open water where it was, and the way onto it is closed.
  Surf to the walkway on the right, use Strength (かいりき) from the party menu, then face the truck and press A: a
  **level 5 Mew** jumps out as a wild battle. If it faints or you run, it is there again the next time; once caught it
  is gone for good. Without Strength the truck only shows a hint. The truck does not move.
- **Pokemon Center New York moves**: wild and gift Pokemon of the listed species have a 1 in 2 chance of knowing a
  move that was only ever given out at the Pokemon Center New York (table below).

The three new messages on the truck:

| When | Text |
|---|---|
| Strength not in use | ふるい　トラックだ / かいりきを　つかえば / うらを　しらべられそうだ |
| Strength in use | トラックの　うらから / なにかが　とびだしてきた！ |
| Mew already caught | ふるい　トラックが / あるだけだ |

## Files

| File | For | What |
|---|---|---|
| `Pikachu_UnNerf.ips` | Rev 0 | everything above, IPS (80775 bytes, 352 records) |
| `bps/Pikachu_UnNerf.bps` | Rev 0 | the same change as a BPS (24057 bytes, checks the input CRC32) |
| `Pikachu11_UnNerf.ips` | Rev 1 | everything above, IPS (80776 bytes, 352 records) |
| `bps/Pikachu11_UnNerf.bps` | Rev 1 | the same change as a BPS (24055 bytes, checks the input CRC32) |
| `Pikachu12_UnNerf.ips` | Rev 2 | everything above, IPS (80776 bytes, 352 records) |
| `bps/Pikachu12_UnNerf.bps` | Rev 2 | the same change as a BPS (24056 bytes, checks the input CRC32) |
| `Pikachu13_UnNerf.ips` | Rev 3 | everything above, IPS (78611 bytes, 423 records) |
| `bps/Pikachu13_UnNerf.bps` | Rev 3 | the same change as a BPS (23957 bytes, checks the input CRC32) |

One patch per revision; a patch for one revision does not fit another.

## Input (exact), how to apply, output

| Game | Input SHA-1 | Input CRC32 | Output SHA-1 | Output CRC32 |
|---|---|---|---|---|
| Rev 0 | `1fb6c264e950d97ce3fd99b347e485b2150df4ff` | `4ec85504` | `cba63cb827622aff8c7601f5a6773425f9ac3c9f` | `f2db854b` |
| Rev 1 | `28e4b8531ea4ea1de5a396fccb0cfba51b06b149` | `a2545d33` | `34ad103f78ba3abf4ca67618ce4bb1563efdadda` | `ad0a0830` |
| Rev 2 | `91864ecdf26d1c593bde4d9ed615520eb57d5e41` | `fd3da7ff` | `282d18c22f0abef60229520caed4f3fbf8c38043` | `c5486bd9` |
| Rev 3 | `a40298a8123613ee60cd7aab204d788b8425976e` | `e9e6483a` | `4d85be337b4a868c3764f2cc8f410b46ff3763e1` | `b5f43357` |

The inputs are the four revisions of ポケットモンスター ピカチュウ (Japan, Game Boy, SGB enhanced, 1,048,576 bytes),
listed in the disassembly as "Pocket Monsters - Yellow (J) (V1.0)" to "(V1.3)". The header version byte at `0x14C` is
`00`, `01`, `02` or `03`. Check your dump's SHA-1 first; other games and regions are not supported. The IPS files do
not check the input; the BPS files refuse a wrong input. Apply with Floating IPS, Lunar IPS, Rom Patcher JS or any
IPS/BPS tool. The result must have the output SHA-1 above. The ROM size is unchanged in Rev 3 and grows to 2,097,152 bytes in Rev 0 to Rev 2; the header checksums are already
correct in the output.

Saves are compatible both ways with the clean game: nothing in the save file or in RAM was added or moved. The truck
Mew uses three event flags the clean game never reads. A save made inside the dock loads in the clean game too; the
clean game then draws the ship again, while the dock's warp count and sign list stay as they were saved until the map
is entered afresh. In the clean game a starter Raichu is an ordinary Raichu and does not follow.

## What each change does (ROM offsets)

Offsets are the same in all four revisions unless two are given (Rev 0 / Rev 1 to 3).

| Feature | Offset | Size | Where (pokeyellow-jp) |
|---|---|---|---|
| Surf and Fly | `0x38698`, `0x386B4` | 1 byte each | TM/HM bits of Pikachu and Raichu in `BaseStats` |
| Starter evolves | `0xD8BF` / `0xD8B6` | 1 byte | `ItemUseEvoStone`: the refusal branch is never taken |
| Starter Raichu | `0xFCDC5`, `0xFCE27`, `0xFD0DF` | 16 bytes | `IsStarterPikachuAliveInOurParty`, `IsThisMonStarterPikachu`, `IsPlayerPikachuAsleepInParty`: the species test accepts Pikachu or Raichu |
| Sailor | `0x1A18D` | 2 bytes | `VermilionCityDefaultScript`: `jr nz, .ship_departed` becomes `ret nz` |
| Sailor | `0x1A2D2`, `0x1A306` | 1 and 16 bytes | `VermilionCitySailor1Text`: the "ship set sail" branch also lets you pass, like the ticket branch |
| Dock | `0x1E5D5` | 3 bytes | the first instruction of `VermilionDock_Script` becomes a jump to the new code (the script and text addresses the game stores in the save stay the clean ones) |
| Dock | `0x1E73F` | 2 bytes | the dock's one text entry (an unused empty text) now points at the truck text |
| Dock | `0x1FFEB` | 15 bytes, new | end of bank 7: two short entry points that call the new code in bank `$3F` |
| New York moves | `0xF5A1` / `0xF598` | 5 bytes | `_AddPartyMon`: the move fill goes through the new routine |
| New York moves | `0xFE30` / `0xFE27` | 157 bytes, new | end of bank 3: routine and table for gift Pokemon |
| New York moves | `0x3F048` | 5 bytes | `LoadEnemyMonData`: the wild move fill goes through the new routine |
| New York moves | `0x3FFE3` | 18 bytes, new | end of bank `$0F`: entry point that calls the new code in bank `$3F` for wild battles |
| All of the above | `0xFF262` | 455 bytes, new | end of bank `$3F`: the shared starter species test (12 bytes), the wild-battle routine and table, the dock script (sets the two truck signs at (20,0) and (21,0), removes the ship and its entrance once it has left, checks whether Mew was caught), the truck script and its three texts |
| Header | `0x14E` | 2 bytes | global checksum |

Where the new code sits: banks 7 and `$0F` of this game are full to within 21 and 29 bytes, so the dock script and the
wild-battle routine could not go at the end of those banks as in the English patch. They sit in bank `$3F` and are
reached through short entry points.

The space the new code uses is not blank in any revision. The ends of these banks hold leftover bytes, which the
disassembly keeps as `garbage` files, and the new code replaces the first bytes of those leftovers; every leftover
byte after it is unchanged. Only the bank 3 block in Revision 3 is fully blank. Clean bytes that are neither `00` nor
`FF` under each new block (counted by a script):

| Block | Size | Rev 0 | Rev 1 | Rev 2 | Rev 3 |
|---|---|---|---|---|---|
| end of bank 3, `0xFE30` / `0xFE27` | 157 | 139 | 106 | 104 | 0 |
| end of bank 7, `0x1FFEB` | 15 | 14 | 14 | 14 | 4 |
| end of bank `$0F`, `0x3FFE3` | 18 | 18 | 17 | 17 | 18 |
| end of bank `$3F`, `0xFF262` | 455 | 434 | 259 | 251 | 434 |
| Total | 645 | 605 | 396 | 386 | 456 |

That these bytes are unused rests on the disassembly, not on their being blank: the unmodified tree rebuilds all four
ROMs byte for byte with these bytes as unnamed data, the clean build has no label inside any of the four blocks, and
no test run reached them. It was not proved by tracing every possible access.

The dock's map header and object data are not changed: the two truck signs are written to RAM by the dock's map
script, in the same RAM fields the game fills from the object data.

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
showed in battle. Gift Pokemon (Eevee, Lapras, the fossils, the Magikarp) are decided when they are handed over. Nothing
is decided when the save file is created: save in front of Snorlax and each attempt is a fresh roll. Trainers'
Pokemon are never affected.

Source: Bulbapedia, "List of PCNY event Pokemon distributions in Generation II".

## Notes

- A legality checker will flag a Pikachu or Raichu that knows Fly, a truck Mew with your own trainer name, and most Pokemon carrying a New York move. Surf on
  Pikachu is accepted only where the checker allows Pokemon Stadium moves.
- Link trades with a clean game should work; the clean game treats these Pokemon as ordinary data. This was not run.
- The new Japanese text has not been proofread by a native speaker.
- Not checked: real cartridges, Super Game Boy, link cable play, the Nintendo 64 games, the Game Boy Printer.

## What was tested, and how

All of this was run on all four revisions with PyBoy (headless, DMG mode). 79 checks per revision, 316 in total, 0
failed. A new game was started by key presses; the party, bag, badges and event flags were then written to RAM, and the
player was sent to the test place by changing the destination of the bedroom stairs warp in RAM and walking onto it.
Everything after that was key presses unless it says otherwise. The same key presses were run on the clean ROM as a
control.

| What | How | Result |
|---|---|---|
| Patches | IPS and BPS applied to the clean ROM with two separately written appliers | stated output, byte for byte; BPS refuses a wrong input |
| Surf and Fly | HM03 and HM02 used from the bag on Pikachu and on Raichu | all four learned; on the clean ROM none |
| Surfing | Surf chosen from the party menu on the pier | surfing; the player sprite in video RAM is the surfing Pikachu picture |
| Pikachu's Beach | talked to the man in the Summer Beach House | minigame starts for a Pikachu taught Surf by HM03; not for a Raichu with Surf; not on the clean ROM |
| Starter | Thunder Stone used from the bag | starter Pikachu becomes Raichu, the stone is used up; on the clean ROM it is refused |
| Starter Raichu | walked, turned to it, pressed A | it follows and answers; a Raichu of another trainer does not; on the clean ROM a Raichu with your ID does not |
| Sailor, ship in port | walked onto the sailor's tile | no ticket: pushed back; with ticket: dock entered, ship there, boarding works |
| Ship leaves | left the ship with the HM01 flag set | the departure plays and the player is walked out, as on the clean ROM; going back in shows the dock without the ship |
| Sailor, ship gone | walked onto the sailor's tile | patched: let through into the dock; clean: pushed back |
| Dock | looked at map RAM, walked down the pier | ship blocks replaced by walkway and water, one warp left, the old entrance cannot be walked onto |
| Truck | A without Strength; Strength from the party menu, then A | hint text only; then a wild level 5 Mew |
| Mew | ran; fought until it fainted; threw a Master Ball | there again after running and after fainting; caught: in the party at level 5; afterwards the truck shows text only |
| New York moves, wild | battle started by writing the species to RAM (the way the game starts its fixed encounters); 32 species, levels 5 and 40, 60 each | every moveset is the clean moveset plus the special move exactly when the Special DV is odd; 1782 of 3600 (Rev 0) and 1804 of 3600 (Rev 1, 2, 3) had the move; both moves seen for Psyduck, Poliwag and Snorlax; the two unlisted species never had one |
| New York moves, gift | the Eevee in Celadon taken by key presses 300 times with random press timing | Growth exactly when the Special DV is odd; 127, 155, 141 and 143 of 300 on Rev 0 to 3; never on the clean ROM |
| Saves | saved by key presses, loaded in the other ROM | dock save with the caught Mew loads on the clean ROM and back; a clean save loads on the patched ROM, Surf is taught there, and that save loads on the clean ROM again |
| Layout | compared the symbol files of both builds | all RAM and save labels at the same address (3420 in Rev 0, 3422 in Rev 1 to 3); of the ROM labels (17408 in Rev 0, 17410 in Rev 1 to 3) only one moved, a label inside the 16 rewritten bytes of the sailor's text |
| Space used | counted the clean bytes under the four new blocks | see the table under the offsets: 605, 396, 386 and 456 of the 645 replaced bytes are not `00`/`FF` in Rev 0 to 3; the clean build has no label inside the blocks |

Not tested: a person playing; real hardware; link play and trades; using Fly in the field; the starter Raichu at a
Pokemon Center and in the PC box; gift Pokemon other than Eevee; wild battles started by walking in grass; trainer
battles (their Pokemon have fixed DVs with an even Special DV, and the routine returns before the table for them, but no
trainer battle was run).

## Untested post-game draft (2026-12-01)

`history/gen1_yellow_jp/postgame-untested/` (at the top of the Compendium) holds an **UNTESTED DRAFT**, written and built but never played. Un-Nerf build 8 for all four revisions of Japanese Yellow, with the post-game set. An automated suite passed; no person has played it. Nothing above in this README changes. Read `history/gen1_yellow_jp/postgame-untested/README.md` first and keep a backup of your save.
