# Gen 1 - Pocket Monsters Aka / Midori / Ao (Japan): Pikachu Surf and Fly, the truck, New York moves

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

Source: the overlays under `block-sources/gb-gen1/` and, for the Japanese-text ROMs, `block-sources/gb-gen1/builders/formA-garden/`. Current hashes: `SHA1SUMS.txt` in this folder.

## 2026-12-16: catchable Ghost Marowak, TMs never run out (UNTESTED on hardware; emulator checks below)

* **Marowak in Pokemon Tower.** The ghost Marowak on the sixth floor can be caught with any ball: no Poke Flute and no Silph Scope needed, the ball is no longer dodged. It is caught at its own level 30 with the usual catch odds. The caught Marowak's stored types are Ground / Ghost (the second type byte of the party or box record is set once, at capture, and nothing rewrites it; evolving, trading or re-typing it in a save editor works as for any stored type). Catching it clears the tower event the same way defeating it does. Defeating it or running away works as before. The status screen now prints the stored types of the Pokemon it shows, so the Marowak reads GROUND / GHOST there; in battle the game still uses the species types, as Gen 1 always does.
* **TMs.** Teaching a TM no longer uses it up, and TMs are refused by Toss and by the mart's Sell like HMs ("too important").
* Addresses the earlier build used do not move: every changed routine keeps its size; in the source-built ROMs the new code sits in two fixed-address sections, and in the Japanese-text Aka, Midori and Ao it is a byte layer (`../block-sources/gb-gen1/builders/formA-marowak-tm/`) with its code in the free bank $25.
* Checked 2026-12-16 in PyBoy, headless, on every ROM of this folder: catch without the Silph Scope, catch with it, party types, box round trip, the tower event, a TM taught twice with the count unchanged, Toss refused. Defeat and run paths checked on Red, Yellow, the English Green and Japanese Yellow rev 2. The mart Sell refusal was not run (it shares the Toss check). Not played on a console.
**UNTESTED BETA (build 2, 2026-11-29; no person has played a patched game yet).**

## 2026-12-09 (round 2): Japanese Aka (Red), form A, now delivered (checked in an emulator)

New: `Aka_UnNerf.ips` and `bps/Aka_UnNerf.bps` (Japanese Aka dump -> the same default as Midori/Ao, Japanese text)
and `bps/Aka_UnNerf_English.bps` (Japanese Aka dump -> the English Red translation with Un-Nerf, form B).
Input: Pocket Monsters - Aka (Japan) (SGB Enhanced).gb, SHA-1 `0623ad12f48c259447980d68bd85ddbf8204b2cd` (the
dump the pokered-jp disassembly's roms.md5 names; Rev 1 is not supported). Output SHA-1
`25832d8a7ed54a9a99bc0a4f7d23411509a0405b` (1 MB), English output `595fc811d96ec3b29ab0f225fd8894c4535939eb`.

The earlier text below said no Aka dump was on the build machine; one was (`unc-gbjp/work/oak/rgb-jp/e3aka/roms/`,
used by the 2026-12-02 LEVEL255/REMATCH lane), so Aka now gets every form A block Midori and Ao have: build 13
(take every choice, post-game, Pikachu Surf/Fly, the truck), catch every Pokemon (Red tables), LEVEL255, REMATCH
LIVE with the ladder, GYMTEAMS (`shared/gymteams/data/aka/gym.json`), the delivery man and trading with yourself.
Chain: `block-sources/gb-gen1/builders/formA-takeall/build_aka.sh <outdir> [<clean Aka>]` (build 13 base from the
E3 lane, `tools/wild_union.py _RED`, the W1 LEVEL255 bytes, `formA-takeall/build_takeall.py` with
`UNC_GYMTEAMS=1`, `formA_pcevents.py aka`, `formA_selftrade.py aka`). The same wrapper rebuilds the Midori
take-all ROM byte for byte (5c4eee8d), so the Midori and Ao defaults are made the same way.

Checked in the libmgx emulator on the output ROM: new game; Viridian and Pewter Centers' delivery man gave five
different events (Stadium gifts ID 1999 at their levels); the plain-text Center people talk; Cable Club self-trade
(question waits, Kadabra -> Alakazam, back in the Center); Brock and Lance battles started through wCurOpponent have
six level-255 Pokemon with the gym.json species. Not checked: the wild tables in play, the rematch offer, saving.

## 2026-12-09 (round 2): trading with yourself in Midori and Ao (form A), checked in an emulator

Form A now has trading with yourself too. Talk to the Cable Club receptionist upstairs in any Pokemon Center
with no link cable: after her usual text she asks だれも　つないで　いません / ひとりで　こうかん　しますか？ (no one is linked,
trade by yourself?). YES: pick a Pokemon, the normal trade animation plays and the Pokemon comes back with its own
OT and ID, and trade evolutions happen (Kadabra, Machoke, Graveler, Haunter). NO gives her old "this area is for two
friends linked by cable" text; leaving the party menu gives her old "come again" text. YES / NO waits for the
player (`wMenuJoypadPollCount` is cleared first).

How it is built: `block-sources/gb-gen1/builders/formA-selftrade/formA_selftrade.py <midori|ao> <in.gb> <out.gb>
<workdir>` over the delivery-man ROM. The routine (`unc_self_trade_jp.asm`, the same steps as the form B
`engine/link/unnerf_self_trade.asm`) goes into the free bank $24. Every home routine it calls is found in the
Japanese ROM by matching the pocketrgb-en code with its operands left open; the trade animation predef number is
checked against the Japanese predef table. The hook is the first 12 bytes of the receptionist's "area reserved"
text in bank $01 (only one reference to it): they become a text-script that calls the routine in bank $24 and ends
the text. The old text bytes are copied into bank $24 first and used for NO. Only bank $24, those 12 bytes and
the header checksum change.

Checked in the libmgx emulator on both new ROMs (Midori 43ca8fe8, Ao e18d082a): new game, delivery man, Cable Club:
the question waits; YES, pick a Kadabra (species byte set by the test), trade animation, it evolves into Alakazam
and you are back in the Center; NO gives the old text; B in the party menu gives "come again". Not checked: saving
after a trade, a trade in Ao of a real caught Pokemon (the test wrote the species byte), PKHeX on the result.

## 2026-12-09: Pokemon Center event delivery man added (checked in an emulator)

Also 2026-12-09: trading with yourself (English translation, form B) no longer answers its own "Trade by
yourself?" question: the menu's auto-answer counter (`wMenuJoypadPollCount`) is now cleared first, so YES / NO waits
for the player. The output SHA-1 values below include this fix.

Until this build the Japanese Midori/Ao patches and the English-translation patches did not have the delivery man,
although the text below said so. Every patch in this folder now has him. He is a scientist at tile 12,4 in the 11
Pokemon Centers. Each talk gives one random real event Pokemon the save has not had yet; a full party gets nothing
and nothing is recorded; when all are given he says so. The record is at wGameProgressFlagsEnd + 8 (saved, unused,
zero in every old save).

- **English translation (form B)**: the same 22 events as `gen1_rb` (the 13 tour Mews PKHeX accepts and the 9
  Pokemon Stadium gifts, English names). Source: `block-sources/gb-gen1/aka-midori-ao-english/pocketrgb-en/overlay/`
  (the 11 `scripts/*Pokecenter.asm` and `data/maps/objects/*Pokecenter.asm`, `engine/events/unc_pc_events.asm`,
  `data/events/unc_pc_events.asm`), switch `DEF UNC_PCEVENTS EQU 1` in `constants.asm`; commented out, the build gives
  the previous three ROMs byte for byte (checked: 7ff5788b, c53b0aad, 30795650). Written by
  `block-sources/gb-gen1/builders/ue1a12-pc-events/apply_rgbjp_en.py <pocketrgb-en checkout> <overlay>`.
- **Japanese text (form A, Midori and Ao)**: 12 Japanese events: three MEW (OT マリオ, フクオカ and マクハリ, level 5,
  POUND, DVs A1C5, random ID) and the 9 Pokemon Stadium gifts (OT スタジアム, ID 1999). Built by
  `block-sources/gb-gen1/builders/ue1a12-pc-events/formA_pcevents.py <midori|ao> <in.gb> <out.gb> <workdir>` over the
  previous default ROM (5c4eee8d / 6fd118e4). The map banks of the Japanese ROMs have no room for one more person,
  so the builder writes a new copy of each Pokemon Center's map header, blocks, script, text table and object list
  into the free bank $23, next to the delivery routine and its table, and points the game's map header table at
  it. The old people keep their own text: each plain text is a short text-script that switches to the old bank
  and goes on reading the text there (the Japanese ROMs have no far-text command), the two
  scripted ones (the Jigglypuff in Pewter, the Magikarp seller at Mt. Moon) run in their old bank. Only bank $23, the
  11 map header pointers, the 11 map bank bytes and the header checksum change.

Checked: both builders run clean; every IPS and BPS here re-applies to its clean input and gives the output below.
Checked 2026-12-09 in the libmgx emulator (new game, then fly to each town): Midori and Ao (form A) and Red English
(form B). In the Viridian, Pewter and Cerulean Centers the delivery man stands at 12,4; three talks each gave three
different events until the party was full (form A: MEW with a random ID and Stadium gifts with ID 1999 at their
levels; form B: tour MEW and Stadium gifts with ID 2000); with a full party he gives nothing. The nurse and the
plain-text people in the copied Centers still say their own text in form A. Red English also passed the
"Trade by yourself?" check (YES / NO waits). Not checked: saving and reloading, giving every event, Green and Blue
English, the legality check of each gift in PKHeX.

| Output | SHA-1 |
|---|---|
| Red, English (form B) | `595fc811d96ec3b29ab0f225fd8894c4535939eb` |
| Green, English (form B) | `a45e27388cca3c18054c7ce6b719a34cf2a1d9c3` |
| Blue, English (form B) | `8cfe8ed20eb715ec10682fb1ccb4fb8133b45c89` |
| Midori, Japanese (form A, with trading with yourself) | `29a8577104925069db6c474de39568b3f2063b79` |
| Ao, Japanese (form A, with trading with yourself) | `9f1623102a5f18a0f9737ec7c760ea884c668858` |

The SHA-1 of every patch file, with its clean input and its result, is in `SHA1SUMS.txt` in this folder. Output
hashes in the older sections below are the builds of their dates.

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

Form A (the Japanese-text Midori_UnNerf / Ao_UnNerf) is a byte patch, not a decomp build: there is no decomp of the
Japanese Midori or Ao. Since 2026-12-08 it carries LEVEL255, REMATCH (ladder 100/100/150/200/250/255, then 255) and
GYMTEAMS, ported by hand over build 13 with catch every Pokemon (Midori 5c4eee8d, Ao 6fd118e4). LEVEL255 and REMATCH
come from `block-sources/gb-gen1/builders/w1live-q15b/gen1/c7tools/formA_rematch.py`; GYMTEAMS sits in bank $22:6800
with its teams from `shared/gymteams/data/<midori|ao>/gym.json`. Checked in PyBoy: boot, every gym leader, Elite Four
member and the Champion at level 255 with the gym.json species, and the rematch ladder levels. Not checked: a player
Pokemon past level 100, the talk-to-leader rematch offer and winning a rematch. Form A has no audit items; trading
with yourself was added on 2026-12-09 (see the top of this file).

**Since 2026-12-09 there is a Japanese-text Aka (Red) patch** (`Aka_UnNerf.ips`, see the top of this file). The other
files whose name starts with `Aka_UnNerf_English` are for the English translation of Red.

Status: **not yet played by a person**. The same three Gen 1 Un-Nerf features as `gen1_rb`, for the Japanese games, in two
forms: (A) on the Japanese game with the Japanese text kept, and (B) on the English translation of the Japanese games
(pocketrgb-en v1.0.1, commit 5ca72647). An automated tester played every delivered game in an emulator (PyBoy 2.7.0) by
key presses; what it did and did not do is listed at the end. Keep a backup of your save, and please report what
misbehaves.

**(Old text, replaced on 2026-12-09: Aka form A is now delivered, see the top of this file.)** Not delivered at the time: Aka (Japanese Red) in form A. There was thought to be no clean
Aka dump on the build machine and no disassembly that builds the Japanese Red/Green/Blue byte for byte, so nothing
could be made or checked for it. The English Red translation with Un-Nerf is delivered (its input is the plain
translated ROM or the USA Red dump). With an Aka dump, `tools/build_jp.py aka <dump> <folder>` finds every site in it
and builds the patched ROM in one step; that path has only ever run on Midori and Ao.

The Japanese-text patches keep the ROM at 512 KB and keep the MBC1 cartridge type: nothing in the header changes
except the global checksum.

- **Pikachu and Raichu can learn Surf and Fly** from HM03 and HM02 (two bits in each one's TM/HM compatibility data).
  A surfing Pikachu uses the normal surfing sprite.
- **The truck**: after the S.S. Anne has left, the sailor in Vermilion City still says so but lets you through, so
  you can return to the dock. The ship is gone: there is open water where it was, and the way onto it is closed.
  Surf to the walkway on the right, use STRENGTH (かいりき) from the party menu, then face the truck and press A: a
  **level 5 Mew** jumps out as a wild battle. If it faints or you run, it is there again the next time; once caught it
  is gone for good. Without STRENGTH the truck only shows a hint. The truck does not move.
- **Pokemon Center New York moves**: wild and gift Pokemon of the listed species have a 1 in 2 chance of knowing a
  move that was only ever given out at the Pokemon Center New York (same 33 pairs and the same rule as `gen1_rb`; the
  table is in `gen1_rb/README.md`). **Known limit:** a gift Pokemon that goes to the PC box because your party is
  full never gets the move. Take gifts with a free party slot. A wild Pokemon caught with a full party keeps its
  move. See "Known limits" below.

New Japanese text (form A), in the game's own kana:

| When | Text |
|---|---|
| Truck, without STRENGTH | ふるい　トラックが　ある / かいりきで　おせば / うしろを　しらべられそうだ |
| Truck, with STRENGTH | トラックの　うしろから / なにかが　とびだしてきた！ |
| Truck, after Mew was caught | ただの　ふるい　トラックだ |

The sailor's own line (ふねは　しゅっこうしました) is unchanged. Form B uses the English lines of `gen1_rb`.

## 2026-12-08: catch every Pokemon (untested, owner waived testing)

Every patch in this folder (both forms, every input) now also puts each version exclusive in the wild on the maps where
another of Red, Green and Blue has it, so the Pokedex can be completed in one game (Mew stays an event Pokemon). Only
wild encounter tables change: each missing Pokemon takes one slot, at the other version's level, from a Pokemon that
is still found elsewhere on that map, or, where the map has no spare slot, from one found elsewhere in the game. Gen 1
records no origin game, so a caught Pokemon is the same as one from the other version.

- **English translation (form B)**: rebuilt from `block-sources/gb-gen1/aka-midori-ao-english/pocketrgb-en/overlay/`
  (the changed files are in `data/wild/maps/`) on pocketrgb-en `5ca72647` with rgbds 0.6.1.
- **Japanese text (form A, Midori and Ao)**: the build 13 ROM with its wild tables replaced in place by the same
  tables, byte for byte, by `tools/wild_union.py` (it finds each original table in the ROM and writes the new one of
  the same length; only bank 3 and the header checksum change).

Four tables in pocketrgb-en did not match the real cartridges, and were corrected to the bytes found in the Japanese
Midori and Ao dumps before the merge: Route 6 (Green read a second, Blue-only block, so Green's table was 20 slots
long and Blue's was empty), Route 7 in Blue (a missing level 22 PIDGEY slot), and the Pokemon Mansion 3F (slot 7 is
KOFFING) and B1F (slot 9 is a level 38 MUK) tables in Blue. Every Red, Green and Blue table in the overlay was then
checked against the USA Red, Japanese Midori and Japanese Ao dumps and all matched.

| Map | Red | Green | Blue |
|---|---|---|---|
| Cerulean Cave 1F | Rapidash (in place of one Dodrio slot), Sandslash (in place of one Arbok slot) | Rapidash (in place of one Dodrio slot), Arbok (in place of one Sandslash slot) | Arbok (in place of one Sandslash slot) |
| Cerulean Cave B1F | Sandslash (in place of one Arbok slot) | Arbok (in place of one Sandslash slot) | Arbok (in place of one Sandslash slot) |
| Pokemon Mansion 1F | Vulpix (in place of one Ponyta slot) | Growlithe (in place of one Ponyta slot) | Vulpix (in place of one Ponyta slot) |
| Pokemon Mansion 2F | Vulpix (in place of one Koffing slot) | Growlithe (in place of one Grimer slot) | Vulpix (in place of one Grimer slot) |
| Pokemon Mansion 3F | Vulpix (in place of one Ponyta slot), Magmar (in place of one Ponyta slot) | Growlithe (in place of one Grimer slot) | Vulpix (in place of one Ponyta slot), Magmar (in place of one Ponyta slot) |
| Pokemon Mansion B1F | Vulpix (in place of one Koffing slot), Magmar (in place of one Weezing slot) | Growlithe (in place of one Grimer slot) | Vulpix (in place of one Grimer slot), Magmar (in place of one Muk slot) |
| Power Plant | - | Electabuzz (in place of one Raichu slot) | Electabuzz (in place of one Raichu slot) |
| Route 1 0 | Sandshrew (in place of one Ekans slot) | Ekans (in place of one Sandshrew slot) | Ekans (in place of one Sandshrew slot) |
| Route 1 1 | Sandshrew (in place of one Ekans slot) | Ekans (in place of one Sandshrew slot) | Ekans (in place of one Sandshrew slot) |
| Route 1 2 | Bellsprout (in place of one Oddish slot), Weepinbell (in place of one Gloom slot) | Oddish (in place of one Bellsprout slot), Gloom (in place of one Weepinbell slot) | Bellsprout (in place of one Oddish slot), Weepinbell (in place of one Gloom slot) |
| Route 1 3 | Bellsprout (in place of one Oddish slot), Weepinbell (in place of one Gloom slot) | Oddish (in place of one Bellsprout slot), Gloom (in place of one Weepinbell slot) | Bellsprout (in place of one Oddish slot), Weepinbell (in place of one Gloom slot) |
| Route 1 4 | Bellsprout (in place of one Oddish slot), Weepinbell (in place of one Venonat slot) | Oddish (in place of one Bellsprout slot), Gloom (in place of one Venonat slot) | Bellsprout (in place of one Oddish slot), Weepinbell (in place of one Venonat slot) |
| Route 1 5 | Bellsprout (in place of one Oddish slot), Weepinbell (in place of one Venonat slot) | Oddish (in place of one Bellsprout slot), Gloom (in place of one Venonat slot) | Bellsprout (in place of one Oddish slot), Weepinbell (in place of one Venonat slot) |
| Route 2 3 | Sandshrew (in place of one Ekans slot) | Ekans (in place of one Sandshrew slot) | Ekans (in place of one Sandshrew slot) |
| Route 2 4 | Bellsprout (in place of one Oddish slot) | Oddish (in place of one Bellsprout slot) | Bellsprout (in place of one Oddish slot) |
| Route 2 5 | Bellsprout (in place of one Oddish slot) | Oddish (in place of one Bellsprout slot) | Bellsprout (in place of one Oddish slot) |
| Route 4 | Sandshrew (in place of one Ekans slot) | Ekans (in place of one Sandshrew slot) | Ekans (in place of one Sandshrew slot) |
| Route 5 | Bellsprout (in place of one Oddish slot), Meowth (in place of one Mankey slot) | Oddish (in place of one Bellsprout slot), Mankey (in place of one Meowth slot) | Mankey (in place of one Meowth slot), Bellsprout (in place of one Oddish slot) |
| Route 6 | Bellsprout (in place of one Oddish slot), Meowth (in place of one Mankey slot) | Oddish (in place of one Bellsprout slot), Mankey (in place of one Meowth slot) | Mankey (in place of one Meowth slot), Bellsprout (in place of one Oddish slot) |
| Route 7 | Bellsprout (in place of one Oddish slot), Meowth (in place of one Mankey slot), Vulpix (in place of one Growlithe slot) | Oddish (in place of one Bellsprout slot), Mankey (in place of one Meowth slot), Growlithe (in place of one Vulpix slot) | Mankey (in place of one Meowth slot), Bellsprout (in place of one Oddish slot), Vulpix (in place of one Growlithe slot) |
| Route 8 | Meowth (in place of one Mankey slot), Sandshrew (in place of one Ekans slot), Vulpix (in place of one Growlithe slot) | Mankey (in place of one Meowth slot), Ekans (in place of one Sandshrew slot), Growlithe (in place of one Vulpix slot) | Mankey (in place of one Meowth slot), Ekans (in place of one Sandshrew slot), Vulpix (in place of one Growlithe slot) |
| Route 9 | Sandshrew (in place of one Ekans slot) | Ekans (in place of one Sandshrew slot) | Ekans (in place of one Sandshrew slot) |
| Safari Zone Center | Pinsir (in place of one Exeggcute slot) | Scyther (in place of one Exeggcute slot) | - |
| Safari Zone East | Pinsir (in place of one Exeggcute slot), Lickitung (in place of one Kangaskhan slot) | Scyther (in place of one Exeggcute slot), Lickitung (in place of one Kangaskhan slot) | Kangaskhan (in place of one Exeggcute slot) |
| Safari Zone North | Pinsir (in place of one Tauros slot) | - | Tauros (in place of one Pinsir slot) |
| Safari Zone West | - | - | Kangaskhan (in place of one Lickitung slot) |
| Seafoam Islands 1F | Krabby (in place of one Horsea slot) | Horsea (in place of one Krabby slot) | Psyduck (in place of one Staryu slot), Golduck (in place of one Krabby slot) |
| Seafoam Islands B1F | Krabby (in place of one Horsea slot), Kingler (in place of one Slowpoke slot) | Horsea (in place of one Krabby slot), Seadra (in place of one Psyduck slot) | Seadra (in place of one Krabby slot), Psyduck (in place of one Horsea slot) |
| Seafoam Islands B2F | Krabby (in place of one Horsea slot), Jynx (in place of one Slowpoke slot) | Horsea (in place of one Psyduck slot), Jynx (in place of one Seel slot) | Psyduck (in place of one Horsea slot), Golduck (in place of one Seel slot) |
| Seafoam Islands B3F | Krabby (in place of one Horsea slot), Kingler (in place of one Slowpoke slot) | Horsea (in place of one Psyduck slot), Seadra (in place of one Seel slot) | Seadra (in place of one Horsea slot), Psyduck (in place of one Seel slot) |
| Seafoam Islands B4F | Krabby (in place of one Horsea slot), Jynx (in place of one Shellder slot) | Horsea (in place of one Krabby slot), Jynx (in place of one Staryu slot) | Psyduck (in place of one Horsea slot), Golduck (in place of one Krabby slot) |

| Output | SHA-1 | CRC32 |
|---|---|---|
| Red, English (form B) | `0b1656a1671edb2e7b89e6f0e1b802df9db44957` | `C3E137F2` |
| Green, English (form B) | `1d11d5537fa737120a83c6cd69eb868e73146550` | `532AF5CD` |
| Blue, English (form B) | `5c4c1efc98a3a649273e3c6e10c622656784f8ca` | `DDC1CE99` |
| Midori, Japanese (form A) | `5c4eee8d54e1ad626405e05d846a59668191aa85` | `D2417AF4` |
| Ao, Japanese (form A) | `6fd118e44a99d20030273d957c26e54ec5fcedab` | `DF3209C7` |

Checked: form B assembles and links; every IPS and BPS here applies to each clean input it names and gives the output
above. Not checked: playing any of them. The `history/gen1_rgb_jp/postgame-untested/b13/` files are unchanged.

## 2026-12-08: build 13 with take-all is now the default (untested, owner waived testing)

Every patch in this folder now gives a build 13 ROM: the post-game, every starter ball in Professor Oak's lab, both
Mt. Moon fossils and both Fighting Dojo balls can be taken. The build 2 beta described below is replaced.

- **Japanese text (form A)**, `Midori_UnNerf.ips`, `Ao_UnNerf.ips` and their BPS: the same files as
  `history/gen1_rgb_jp/postgame-untested/b13/` (Midori output SHA-1 `3d9aaaea52d70fbfb06afbe15c583f7ad3ec4efa`, CRC32 `370A8B12`;
  Ao `a472310f8154cb70aa859253e94e9fd11db239d0`, CRC32 `25E0B9AF`; the ROM grows to 1 MB). Form A did **not** have
  trading with yourself in build 13 (added 2026-12-09, see the top of this file).
- **English translation (form B)**, every `*_English*` file: build 13 plus **trading with yourself**, rebuilt from
  `block-sources/gb-gen1/aka-midori-ao-english/pocketrgb-en/overlay/` (LEVEL255 and REMATCH off) on pocketrgb-en
  `5ca72647` with rgbds 0.6.1. Talk to the Cable Club receptionist upstairs in any Pokemon Center: with a link cable
  and a second game it works as before; with nobody linked she asks "Trade by yourself?", the chosen Pokemon goes
  through the trade animation and comes back, and KADABRA, MACHOKE, GRAVELER and HAUNTER evolve.

| Output | SHA-1 | CRC32 |
|---|---|---|
| Red translation + Un-Nerf | `1c26ff1b8549156cd185fd6e40d15c42a1253dee` | `2A91F0FC` |
| Green translation + Un-Nerf | `2782e452dc58a89ef71d0d1626107874fa975a2f` | `32E4726C` |
| Blue translation + Un-Nerf | `953ce8f06256b748315d15e54ed8991becbc6748` | `C2E9BCD0` |

Checked: every patch applies to its stated input (translation, USA dump or Japanese dump) and gives the output above;
the ROMs assemble and link. Not checked: playing them. The add-ons for the English translations in `history/addons/` are built
over build 13 and do not apply over these ROMs until rebuilt. The feature list further down
describes the build 2 beta; the tables in "Files" and "Input (exact), how to apply, output" are the current patches.

## Files

| File | Input | Output | What |
|---|---|---|---|
| `Midori_UnNerf.ips` | Japanese Midori | Midori + Un-Nerf, Japanese text | IPS, 18086 bytes, 154 records |
| `bps/Midori_UnNerf.bps` | Japanese Midori | the same | BPS, 15161 bytes (checks the input CRC32) |
| `Ao_UnNerf.ips` | Japanese Ao | Ao + Un-Nerf, Japanese text | IPS, 18107 bytes, 156 records |
| `bps/Ao_UnNerf.bps` | Japanese Ao | the same | BPS, 15167 bytes |
| `bps/Midori_UnNerf_English.bps` | Japanese Midori | Green translation + Un-Nerf | BPS, 264,107 bytes (see the note below) |
| `bps/Ao_UnNerf_English.bps` | Japanese Ao | Blue translation + Un-Nerf | BPS, 250,723 bytes (see the note below) |
| `Aka_UnNerf_English_from_translation.ips`, `bps/...bps` | Red translation | Red translation + Un-Nerf | IPS 59777 bytes, 391 records; BPS 25033 bytes |
| `Midori_UnNerf_English_from_translation.ips`, `bps/...bps` | Green translation | Green translation + Un-Nerf | IPS 70766 bytes, 395 records; BPS 26966 bytes |
| `Ao_UnNerf_English_from_translation.ips`, `bps/...bps` | Blue translation | Blue translation + Un-Nerf | IPS 70731 bytes, 401 records; BPS 26984 bytes |
| `bps/Aka_UnNerf_English_from_USA_Red.bps` | USA Red | Red translation + Un-Nerf | BPS, 173,193 bytes |
| `bps/Midori_UnNerf_English_from_USA_Blue.bps` | USA Blue | Green translation + Un-Nerf | BPS, 177,891 bytes |
| `bps/Ao_UnNerf_English_from_USA_Blue.bps` | USA Blue | Blue translation + Un-Nerf | BPS, 99,925 bytes |
| `source/` | | | form A source (`unnerf_jp.asm`, its character map, the move table, the addresses found in each ROM) and the form B source change (`pocketrgb-en-unnerf.diff`) |
| `tools/` | | | the build: `build_jp.py` (form A from a clean dump), `discover.py` (finds the sites and the free space), `package.py` (makes the patches), `freespace.py`, `flagscan.py` |
| `tests/` | | | the emulator tests and their results (not included in the Compendium) |

`Aka_UnNerf.ips/.bps` and `Aka_UnNerf_English.bps` were added on 2026-12-09 (see the top of this file). No IPS is given for the
Japanese-dump-to-English patches: almost every byte differs and the size doubles, so an IPS would simply be the whole
ROM.

Note on the patches that start from a Japanese dump and end in English: the translation is not built on the Japanese
ROM. pocketrgb-en is the English pret/pokered source with the Japanese content restored, and its own patches take
the **USA Red and Blue** dumps as input (USA Red for Red, USA Blue for Green and Blue). A patch from the Japanese dump
therefore has to carry everything the two do not share: 231,294 literal bytes for Midori and 218,642 for Ao. The
`from_USA` patches are the same idea as the translation's own patches and the `from_translation` patches are tiny;
whether the large Japanese-input ones belong in a public repository is for the owner to decide.

## Input (exact), how to apply, output

| Input | File name (No-Intro or as built) | Size | SHA-1 | CRC32 |
|---|---|---|---|---|
| Japanese Midori | `Pocket Monsters - Midori (Japan) (SGB Enhanced).gb` (Rev 0) | 524,288 | `82c0eef40a5e2423699d9fd8ba15dfaa8b51d196` | `baeacd2b` |
| Japanese Ao | `Pocket Monsters - Ao (Japan) (SGB Enhanced).gb` | 524,288 | `0da501e3e5c51ab8fef55b092dcdd7e6b050e424` | `e4468d14` |
| Red translation | pocketrgb-en v1.0.1 `Pocket Monsters - Red Version (Canada, Japan) (SGB Enhanced)` | 1,048,576 | `782b586fc05efd6554c57d16b78e8cd84b4eba4e` | `6397684a` |
| Green translation | pocketrgb-en v1.0.1 `Pocket Monsters - Green Version (Canada, Japan) (SGB Enhanced)` | 1,048,576 | `3fb21280ae49d2be2dbf5db2cc246158e3742c20` | `7c46332a` |
| Blue translation | pocketrgb-en v1.0.1 `Pocket Monsters - Blue Version (Canada, Japan) (SGB Enhanced)` | 1,048,576 | `1552d5038d850b83b7643030f1920eeb21d5deeb` | `ee2650b3` |
| USA Red | `Pokemon - Red Version (USA, Europe) (SGB Enhanced).gb` | 1,048,576 | `ea9bcae617fdf159b045185467ae58b2e4a48b9a` | `9f7fdd53` |
| USA Blue | `Pokemon - Blue Version (USA, Europe) (SGB Enhanced).gb` | 1,048,576 | `d7037c83e1ae5b39bde3c30787637ba1d4c48ce2` | `d6da8a1a` |

| Output | Size | SHA-1 | CRC32 |
|---|---|---|---|
| Midori + Un-Nerf (Japanese text) | 1,048,576 | `29a8577104925069db6c474de39568b3f2063b79` | `ee41195e` |
| Ao + Un-Nerf (Japanese text) | 1,048,576 | `9f1623102a5f18a0f9737ec7c760ea884c668858` | `316ac2d3` |
| Red translation + Un-Nerf | 1,048,576 | `595fc811d96ec3b29ab0f225fd8894c4535939eb` | `87ddedeb` |
| Green translation + Un-Nerf | 1,048,576 | `a45e27388cca3c18054c7ce6b719a34cf2a1d9c3` | `9ac15b94` |
| Blue translation + Un-Nerf | 1,048,576 | `8cfe8ed20eb715ec10682fb1ccb4fb8133b45c89` | `4fa42aea` |

The three translation CRC32s are the target CRC32s written in the translation's own BPS patches, so "the plain
translated ROM" is exactly what those patches produce. Other revisions of the Japanese games are not supported.
Check your dump's SHA-1 first. The IPS files do not check the input; the BPS files refuse a wrong input. Apply with
Floating IPS, Rom Patcher JS or any IPS/BPS tool. The result must have the output SHA-1 above. The header checksums
are already correct in the output.

**Where the new code went in the Japanese games.** In the build 2 beta the Japanese ROMs were 512 KB and stayed 512 KB, MBC1, as before (the current default grows them to 1 MB).
They have no zero padding, but the space the original build left unused at the end of most banks, and between the
interrupt vectors and the header, is filled with leftover noise instead of zeros. The patch puts its 453 bytes of new
code and text into seven of those leftover areas (table below). They were identified like this: the last game content
before each area is the same routine, text or table in Midori and in Ao, while the area itself is different noise in
the two ROMs (bank `$07` area: 0 of 66 bytes agree; bank `$12` area: 0 of 85; home-bank area: 22 of 159, 7 of them
the zeros at its start; `tools/freespace.py` prints all seven). As a run check, a copy of each clean ROM with every
byte of all seven areas replaced gave exactly the same results as the clean ROM in six test programs (see the tests).
A read of those bytes that none of those runs reached is not ruled out.

Saves are compatible both ways with the clean game of the same language: nothing in the save file or in RAM was added
or moved. The truck Mew uses three event flags of which no use was found in the clean game (the same three flag
numbers as in `gen1_rb`; in the Japanese games they are bits 6 and 7 of `$D782` and bit 0 of `$D783`; the clean game
itself uses bits 0 to 5 of `$D782`, see the flag check below). A save made inside the dock
loads in the clean game too. The clean game then shows the ship again, but it cannot be boarded, and because the
save still lists the two truck signs, pressing A on the truck there opens an empty text box (no battle; press A or
B and walk on).

## What each change does

### Form A: Japanese Midori and Ao (ROM offsets)

Found by matching the code of each routine against pret/pokered; nothing existing was moved. ROM size, cartridge type
and header checksum are unchanged.

| Feature | Midori | Ao | Size | What |
|---|---|---|---|---|
| Surf and Fly | `0x382BA`, `0x382D6` | `0x38698`, `0x386B4` | 1 byte each | TM/HM bits of Pikachu and Raichu in the base stats |
| Sailor | `0x1A37C` | `0x1A374` | 2 bytes | Vermilion City script: `jr nz` (ship departed) becomes `ret nz` |
| Sailor | `0x1A4BE`, `0x1A4F2` | `0x1A4B6`, `0x1A4EA` | 1 and 16 bytes | the sailor's text script: the "ship set sail" branch also lets you pass, like the ticket branch |
| Dock | `0x1E528` | `0x1E528` | 2 bytes | the first `call` of the dock's map script goes to the new script (which makes the original call itself) |
| Dock | `0x1E694` | `0x1E694` | 2 bytes | the dock's one text entry (an empty unused text) now points at the truck text |
| New York moves | `0xF74D` | `0xF76B` | 5 bytes | party Pokemon creation: the move fill goes through the new routine |
| New York moves | `0x3EEB5` | `0x3EEB9` | 5 bytes | wild Pokemon creation: the move fill goes through the new routine |
| Header | `0x14E` | the same | 2 bytes | global checksum |

New code and text, all in space the original build left unused:

| Where | Midori | Ao | Used / free (Midori, Ao) | What |
|---|---|---|---|---|
| Home bank, before the header | `0x0061` to `0x00FB` | the same | 155 / 159, 155 / 159 | both New York move routines and the 33-pair table |
| End of bank `$07` (the dock's bank) | `0x1FFBD` to `0x1FFF6` | `0x1FFBE` to `0x1FFF7` | 58 / 67, 58 / 66 | dock script (writes the two truck signs, then goes on to the two routines below) and the start of the truck text script |
| End of bank `$1D` | `0x77FC2` to `0x77FE9` | `0x77FC8` to `0x77FEF` | 40 / 62, 40 / 56 | removes the ship from the map once it has left |
| End of bank `$09` | `0x27FCE` to `0x27FF3` | `0x27F45` to `0x27F6A` | 38 / 50, 38 / 187 | catch check after the Mew battle |
| End of bank `$12` | `0x4BFAB` to `0x4BFFF` | `0x4BFA7` to `0x4BFFB` | 85 / 85, 85 / 89 | truck text script and the "just an old truck" text |
| End of bank `$17` | `0x5FFCF` to `0x5FFFA` | the same | 44 / 49, 44 / 49 | the hint text and its print routine |
| End of bank `$11` | `0x47FD0` to `0x47FF0` | the same | 33 / 48, 33 / 48 | the "something jumped out" text and its print routine |

The pieces in different banks reach each other through the game's own `Bankswitch` routine. The Japanese text engine
has no far-text command, so each text sits in the same bank as the three-instruction routine that prints it. The move
routines sit in the home bank and are called directly from banks `$03` and `$0F`. The restart and interrupt vectors
are not touched. A byte-for-byte comparison of clean and patched ROM shows 487 changed bytes in Midori and 489 in Ao
(a few new bytes happen to equal the noise they replace).

The dock keeps its own object data: the two truck signs at (20,0) and (21,0) are written into the sign table in RAM by
the dock script each time it runs.

### Form B: the translation (ROM offsets)

Made in the pocketrgb-en source exactly like `gen1_rb`; the unmodified source builds the three translated ROMs byte
for byte, and the patch is the difference between the two builds. New code sits in free space at the end of a bank.

| Feature | Red | Green | Blue | Size |
|---|---|---|---|---|
| Surf and Fly | `0x38698`, `0x386B4` | the same | the same | 1 byte each |
| Sailor script | `0x19804` | the same | the same | 2 bytes |
| Sailor text | `0x198B8`, `0x198EC` | the same | the same | 1 and 16 bytes |
| Dock header and script | `0x1DB53` | the same | the same | 5 bytes |
| Dock text entry | `0x1DCC2` | the same | the same | 2 bytes |
| Dock: new script, text, object data | `0x1ECC6` | the same | the same | 346 bytes, end of bank 7 |
| New York moves, party | `0xF475` | `0xF489` | `0xF45F` | 5 bytes |
| New York moves, party routine | `0xFCBE` | `0xFCD2` | `0xFCA8` | 157 bytes, end of bank 3 |
| New York moves, wild | `0x3EC24` | the same | the same | 5 bytes |
| New York moves, wild routine | `0x3FC3F` | the same | the same | 162 bytes, end of bank `$0F` |
| Header | `0x14E` | the same | the same | 2 bytes, global checksum |

## What was tested, and how

All of it in PyBoy 2.7.0 on the five delivered ROMs, each next to its clean game as a control (the clean game had to
show the old behaviour). The patched files that were played are the ones the delivered BPS patches produce from the
clean inputs. Every run starts a new game by key presses. To get to the places that are hours into the game the
tester then used the game's own scripted-warp flag to change map, and wrote the party, the bag and event flags into
RAM; everything after that is key presses. 87 runs (15 per game, plus 6 more each for Midori and Ao on the
changed-free-space copy), all passed.

| Check | How | Result on Midori, Ao, Red, Green, Blue (patched) |
|---|---|---|
| Pikachu and Raichu learn Fly and Surf | HM02 and HM03 used from the bag by key presses | learned on all five; the clean games refuse; a Rattata is refused Fly everywhere |
| Sailor | flags for "ship has left" set in RAM, then walked onto the sailor's tile | lets you pass on all five; the clean games push you back |
| The real departure | arrived in the dock from the ship with HM01 obtained (two RAM values), then no more RAM writes: the ship sails, the game walks you out, walked back past the sailor into the dock | ship gone, one warp left, you can walk in the dock; the three new flags are still clear |
| Ship still there | dock entered before the ship has left | ship drawn, boarding works |
| Truck without STRENGTH | placed on the walkway, A on the truck | hint text, no battle |
| Truck with STRENGTH | STRENGTH used from the party menu by key presses (one run per game), or its flag set in RAM | wild Mew, level 5 |
| Run, faint, catch | by key presses in battle (Master Ball written into the bag) | after running and after fainting it the truck gives Mew again; after catching it the truck only says it is a truck |
| Catch with a full party | six Pokemon in the party | Mew goes to the box, the truck is still switched off afterwards |
| New York moves, wild | 200 battles each against Nidoran (male), Psyduck, Dratini and Rattata, started by writing the species and level the way the game's own scripts do | in all 3,000 listed-species battles the move is there exactly when the Special DV is odd; that was 97 to 103 of 200 per run, except Psyduck on Red (77) and on Green (123); Psyduck's two moves split by the Speed DV; Dratini's goes over its fourth move; Rattata never gets one (1,000 battles); the clean games never show one |
| New York moves, gift | the Eevee ball in Celadon Mansion picked up 200 times by key presses, with a free party slot | Growth on 86 to 107 of 200 per game, in all 1,000 exactly when the Special DV is odd |
| New York moves, gift with a full party (re-check) | the gift Lapras taken 60 times per game with six Pokemon in the party, so it goes to the box | **fails**: 300 Lapras in the box, 139 with an odd Special DV (30, 28, 27, 28, 26), Bite on 0 of them |
| New York moves, wild catch with a full party (re-check) | a wild Pokemon with an odd Special DV and one with an even one caught per game with six Pokemon in the party | the boxed Pokemon has the same moves as in battle: the odd one keeps its New York move (1 of 1 per game), the even one has none |
| Trainer battles | 20 battles each against the second Youngster (Spearow) and the second Lass (Rattata, Nidoran male), started by writing the trainer class and number | 40 party Pokemon of a listed species per game (20 Spearow, 20 Nidoran), none with a New York move; all have the fixed DVs `98 88` (even Special); identical on the clean games |
| Saves | saved from the menu by key presses on one game, continued on the other, both directions, once in the bedroom and once inside the dock | party, bag, flags and position identical after loading, the player can walk; Japanese patched with Japanese clean, each translation with its plain translation |
| Dock save on the clean game | the dock save of the patched game continued on the clean game, A on the truck | an empty text box, no battle, the player can walk afterwards (all five) |
| Free space (Midori, Ao) | a copy of the clean ROM with every byte of the seven areas replaced (520 bytes in Midori, 654 in Ao), run through the six clean-game test programs (HMs, sailor and dock, truck, 800 wild battles and 200 gifts, departure, trainers) | every result line identical to the clean ROM's, including each DV and move set |

The 200 samples of a run all start from one saved moment and differ only in how many frames pass first, so they
are not independent draws; the count of odd DVs is whatever the game's own random numbers gave.

The three event flags: `tools/flagscan.py` lists every place the address bytes of `$D782` and `$D783` occur in the two
Japanese ROMs, as an instruction operand or as plain data (trainer flag pointers are plain data). `$D782` occurs 9
times in each ROM; `$D783` does not occur at all (`tests/results/flagscan.txt` of the build, not included in the Compendium). The clean game uses **bits 0 to 5**
of `$D782`. Bit 5 is used by the dock's own script in both clean ROMs: `bit 5,[hl]` at `0x1E562` (bytes `CB 6E`) and
`set 5,[hl]` at `0x1E56D` (bytes `CB EE`), with HL still holding `$D782`; in the pret source this flag is
`EVENT_WALKED_OUT_OF_DOCK`. `flagscan.txt` does not show these two: the tool reads straight on and does not follow
the jump that leads there, so its listing stops at bit 4. An earlier version of this text said "bits 0 to 4 only";
that was wrong. A second scan that follows the jumps, run on clean Midori and clean Ao, found bit operations on bits
0, 1, 2, 3, 4 and 5 of `$D782` and none on bits 6 and 7. The patch uses bits 6 and 7 of `$D782` and bit 0 of
`$D783`; no use of these three was found. In the pret source the same three flag numbers are a skipped gap right
after `EVENT_WALKED_OUT_OF_DOCK`. This is a search of the ROM bytes, not a proof: a flag reached through an address
computed at run time would not be found, and no run can show that nothing ever reads them.

## Known limits

- **A gift Pokemon sent to the PC box never gets a New York move.** When the party is full, a gift goes to the box,
  and the patch does not act on that path. Seen in the re-check on all five patched games: the gift Lapras taken 60
  times per game with a full party, 300 in total, 139 of them with an odd Special DV (the case that should carry
  Bite), Bite on 0. Why: the patch changes the move fill in two places, party Pokemon creation and the enemy Pokemon
  data used for battles. A boxed gift is built through the second one, but there the new routine only acts during a
  wild battle, so trainer Pokemon stay as they were; a gift is handed over outside battle and is skipped too. Until
  this is fixed, take gifts with a free slot in the party.
- A wild Pokemon caught with a full party is not affected: its moves are copied from the battle, New York move
  included (re-check: 1 odd-DV and 1 even-DV catch per game, five games, box moves equal to the battle moves each
  time). That is a small sample.
- **The English `gen1_rb` patch (USA Red and Blue) has the same gap.** Run on the patched USA Red and Blue: gift
  Lapras with a full party, 100 per game, all boxed, 90 with an odd Special DV, 0 with Bite; with a free slot, Bite
  on 55 of 55 odd-DV Lapras. In the source of the English Un-Nerf build tree: `GivePokemon` sends a gift with a full party through `LoadEnemyMonData` and
  `SendNewMonToBox`; the hook in `LoadEnemyMonData` (`UnNerfBattleMoves`) returns without adding a move unless
  `wIsInBattle` is 1 (wild battle); `SendNewMonToBox` is not changed. That is the same logic as here. `gen1_yellow` was not looked at.
- The scripts and logs behind the numbers in this section are not in this folder.

Not tested: real cartridges and flash cartridges (the Japanese-text ROMs are now plain 512 KB MBC1 like the
originals, but none was put on hardware); any emulator other than PyBoy; Super Game Boy borders and palettes; link
play and trades; Pokemon Stadium; a playthrough from the start to Vermilion City; Surfing to the truck (the tester was
placed on the walkway); using Surf or Fly in the field with Pikachu (only the learning was run); losing the Mew
battle; the gift Pokemon other than Eevee (and, with a full party, Lapras); in-game trades and Game Corner prizes; a Japanese save loaded in a translation or the other way round (the two
have different RAM layouts and are different games); Aka in any form. For trainers, the run shows that none got a
move; a trainer Pokemon with an odd Special DV does not exist in the game, so the second guard in the code (wild
battles only) was never the one that decided.

## Notes

- Found while testing, in the **unmodified** translation: with nothing but HMs or TMs on the visible page of the bag,
  choosing one right after a Pokemon has learned a move reads a garbage item name; in Blue the game runs off into
  garbage, in Red and Green it happened to survive. The original Japanese games do not do this. It is the
  translation's own change to the name lookup, it is not caused by these patches, and it was left alone. It matters
  here because teaching HM02 and HM03 is exactly where a player can meet it: keep an ordinary item on the same bag
  page.
- A legality checker will flag a Pikachu or Raichu that knows Fly, a truck Mew with your own trainer name, and most
  Pokemon carrying a New York move.
- The Japanese outputs keep the `.gb` name and the original header flags apart from the two bytes above; the
  translation outputs keep the translation's `.gbc` name.

## Untested post-game draft (2026-12-01)

`history/gen1_rgb_jp/postgame-untested/` (at the top of the Compendium) holds an **UNTESTED DRAFT**, written and built but never played. Un-Nerf build 9 for Midori, Ao and the Red/Green/Blue translations, with the post-game set (Oak battle, areas, items, Master Ball, legendaries and Snorlax, Glitch City and MissingNo.). An automated suite passed 485 of 486 runs (one known Ao glitch-battle stall); no person has played it. Nothing above in this README changes. Read `history/gen1_rgb_jp/postgame-untested/README.md` first and keep a backup of your save.
