# Gen 1 - Pokemon Yellow: Pikachu Surf and Fly, the starter evolves and still follows, the truck, New York moves, battle Professor Oak, Route 1 side grass, post-game areas, regenerating items, Glitch City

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
**UNTESTED DRAFT, now the default Yellow patch (2026-12-07, owner approved).** Build 16. No person has played it yet; keep a backup of your save.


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



## 2026-12-08 update: Pokemon Center event delivery is part of the default (untested)

A delivery man (scientist) stands in the 11 Pokemon Centers. Each talk gives one random real event Pokemon the save has not had yet: the 11 tour Mews PKHeX accepts for Yellow and the 9 Pokemon Stadium gifts. A full party gets nothing and nothing is recorded.
This was the separate PCEVENTS layer of branch `local/20261208-takeall-delivery` (commit df59a7f41); it is now built
into the default patch. To leave it out, comment out `DEF UNC_PCEVENTS EQU 1` in `data/maps/unnerf_switches.asm` and rebuild: that build gives the previous default
(Yellow `66c1ecc9...`) byte for byte, which was checked.

| Game | Output SHA-1 |
|---|---|
| Yellow | `74022c8eb607e84c14e02efdabb22af6a12733b8` |

Checked: rgbds 1.0.3 builds of the block-source overlay with the switch on give these outputs, the same ROMs as the
delivery layer; every IPS and BPS here re-applies to its clean input and gives them. Not checked: playing it.

## 2026-12-08 update: catch every Pokemon (untested, owner waived testing)

The default Yellow patch now has the Pokemon Yellow lacks, on the maps where Red or Blue has them, so the Pokedex can
be completed in one game (Mew stays an event Pokemon; the starters, fossils and trade evolutions come from take-all
and trading with yourself). Each one takes one wild slot, at the Red or Blue level, from a Pokemon that is still found
elsewhere on that map. JYNX, which Red and Blue only give in a trade, comes from the same place: a man in Melanie's
house in Cerulean City (the Red / Blue trade house) trades his JYNX "LOLA" for a POLIWHIRL, once, as in Red and Blue.
Melanie and her BULBASAUR are unchanged. Gen 1 records no origin game. Rebuilt from
`block-sources/gb-gen1/yellow/pokeyellow/overlay/` (changed: `data/wild/maps/`, `data/events/trades.asm`, the
house's object and script files, `constants/script_constants.asm`) on pret pokeyellow `b452f2ab`.

| Map | Yellow |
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

Every species except Mew is now wild, a gift, a fossil, an in-game trade, a trade evolution or an evolution.

| Game | Output SHA-1 | Output CRC32 |
|---|---|---|
| Yellow | `66c1ecc998655312b269c576efbb73d4a332cf73` | `1395A10B` |

Checked: the ROM assembles and links and the patch applies to the clean input and gives the output above. Not
checked: playing it, including the new trade.

## 2026-12-08 update: take-all and trading with yourself (untested, owner waived testing)

The default patches here are now build 16 plus two changes, rebuilt from `block-sources/gb-gen1/yellow/pokeyellow/overlay/`
(LEVEL255, REMATCH and PC events left out) on pret pokeyellow `b452f2ab`:

- **The Celadon Mansion EEVEE ball can be taken 3 times.** A full party sends it to the PC box; a full box refuses
  and the ball stays. (The build 16 default shipped on 2026-12-07 did not contain this.)
- **Trading with yourself.** Talk to the Cable Club receptionist upstairs in any Pokemon Center. With a link cable and
  a second game it works as before. With nobody linked she asks "Trade by yourself?": pick a Pokemon, the normal trade
  animation plays, the same Pokemon comes back, and KADABRA, MACHOKE, GRAVELER and HAUNTER evolve as after a real
  trade. Nothing is added to or removed from the party.

Already in build 16: the EEVEE and CLEFAIRY lab balls, both Mt. Moon fossils and both Fighting Dojo balls can be taken.

| Game | Output SHA-1 | Output CRC32 |
|---|---|---|
| Yellow | `4453b6c80118ae99b60913d31ff54753b0f7b51c` | `5C7DC43A` |

Checked: each patch applies to its clean input and gives the output above; the ROM assembles and links. Not checked:
playing it. The LEVEL255 / REMATCH add-ons in `history/addons/` are still built over build 16 (`bf24678b...`) and
do not apply over this ROM until they are rebuilt; the build 16 patches in `history/gen1_yellow/postgame-untested/b16/` are unchanged.
Older hashes and sizes further down describe earlier builds.

## Default since 2026-12-07: build 16 replaces build 4

Until 2026-12-07 this folder held build 4 (880-byte IPS, output `e504570d...`). Build 16, which was the newest draft in
`history/gen1_yellow/postgame-untested/b16/`, is now the default: it is build 4 plus everything in builds 5 to 16 below, including the
EEVEE and CLEFAIRY balls in Professor Oak's lab. The patch here and `history/gen1_yellow/postgame-untested/b16/` give the same ROM byte for
byte (output SHA-1 `bf24678b...`). It was rebuilt from the Compendium's own source overlay
(`block-sources/gb-gen1/yellow/pokeyellow/overlay/` with the LEVEL255, REMATCH and PC events add-ons left out) on pret
pokeyellow `b452f2ab`, whose unmodified build reproduces the clean dump. The Yellow add-on blocks in
`history/addons/pokemon-yellow-usa-europe-1-0-bf24678b/` are built over this same ROM.

**The lab balls, checked on an emulator core (libmgx, by key presses) on 2026-12-07** from a new game on the patched
ROM: Oak's intro, the rival takes EEVEE, the player gets PIKACHU; both balls stay on the table. Pressing A on the
CLEFAIRY ball shows CLEFAIRY's Pokedex page and gives CLEFAIRY at level 5; the ball is gone afterwards. After the rival
battle, the EEVEE ball gives EEVEE at level 5 and is gone for good (its object flag is set). Final party PIKACHU,
CLEFAIRY, EEVEE; 9 of 9 checks passed. On a save made on an older build the CLEFAIRY ball also works (checked); the
EEVEE ball does not come back there, because the older build's rival scene already removed it from the save.
Not checked: real cartridges, and playing the rest of the game to the end on this build.
Status: **not yet played by a person** (build 16 is an untested draft; see "Build 16", "Build 15", "Build 14", "Build 13" and then "Builds 11 and 12" first). These patches were built from the pret disassembly (pret/pokeyellow): the unmodified build
reproduces the clean dump byte for byte, the changes were made in the source, and the patch is the difference between
the two builds. What was checked: every patch re-applies to its stated input and gives the stated output byte for
byte; no existing code or data moved (new code sits in unused space at the end of a bank); the RAM and save layout are
identical to the clean game. An automated tester then played Red, Blue and Yellow in an emulator by key presses: Surf and Fly on Pikachu and Raichu, the starter Raichu and its follower, the sailor, the dock without the ship, the truck Mew (running away, fainting it and catching it), the Pikachu's Beach minigame, the New York moves in wild battles and on gift Pokemon, and saves moved between the patched and the clean game, including a save made inside the dock (a save made there after the ship left shows the ship again on the clean game, but it cannot be boarded). Build 5 adds the Professor Oak battle and was tested the same way (see "Build 5 tests" below). Build 6 gives Oak the game's own lines instead of new ones and opens the Route 1 side grass after the Hall of Fame (see "Build 6 tests"). Build 7 opens the sealed lakes, ponds and pockets, Lance's side room and the S.S. ANNE after the Hall of Fame (see "Post-game areas" and "Build 7 tests"). Build 8 brings the one-copy TMs, RARE CANDY and vitamin balls and the TM givers back after the Hall of Fame (see "Regenerating items" and "Build 8 tests"). Build 9 lets BILL's PC send you to a Glitch City with safe glitch Pokemon after the Hall of Fame (see "Glitch City" and "Build 9 tests"). Build 10 fixes what two independent checks found in builds 7 to 9: Lance's side room can now be reached in the rematch, Route 18's field can be entered, three edge spots that let the player Surf or step off the map are closed, the Route 16 pond that could not be surfed is no longer opened, and fishing in Glitch City no longer gives ordinary Pokemon (see "Build 10 fixes and tests"). Not played: link play and trades. Keep a backup of your save before you try them, and please report what misbehaves.

- **Pikachu and Raichu can learn Surf and Fly** from HM03 and HM02 (two bits in each one's TM/HM compatibility data).
  The clean game already shows the surfing Pikachu sprite for any Pikachu that knows Surf and already opens the
  Pikachu's Beach minigame for it; with HM03 this no longer needs a Pokemon Stadium Pikachu.
- **The starter Pikachu can evolve**: the Thunder Stone is no longer refused. A Raichu with your trainer ID and name
  counts as the starter: it keeps walking behind you (drawn as Pikachu, as the game has no other follower picture), keeps
  its friendship, mood, voice and face screens, walks up to Nurse Joy, and still cannot be released. The surfing sprite
  and the beach minigame stay Pikachu-only.
- **The truck**: after the S.S. Anne has left, the sailor in Vermilion City still says so but lets you through, so
  you can return to the dock. The ship is gone: there is open water where it was, and the way onto it is closed.
  Surf to the walkway on the right, use STRENGTH from the party menu, then face the truck and press A: a
  **level 5 Mew** jumps out as a wild battle. If it faints or you run, it is there again the next time; once caught it
  is gone until the Hall of Fame; after it, MEW is back each time you enter the dock (build 12). Without STRENGTH the truck only shows a hint. The truck does not move.
- **Pokemon Center New York moves**: wild and gift Pokemon of the listed species have a 1 in 2 chance of knowing a
  move that was only ever given out at the Pokemon Center New York (table below).
- **Battle Professor Oak** (new in build 5): the game has a PROF.OAK trainer with his own team, but no way to fight him.
  Now you can, once you are in the Hall of Fame. See below.
- **Route 1 side grass** (new in build 6): after the Hall of Fame, a small patch of tall grass beside Route 1 opens,
  with level 100 fully evolved Pokemon that have top DVs, maximum stat experience and competitive moves. See below.
- **Post-game areas** (new in build 7): after the Hall of Fame the sealed lakes and ponds, a grass strip on Route 2,
  fenced pockets in towns and routes, Lance's side room and the S.S. ANNE (with a sixth cabin) open, using the game's
  own map blocks; grass and water there have the same level 100 encounters. See "Post-game areas".
- **Regenerating items** (new in build 8): after the Hall of Fame the one-copy TMs, RARE CANDY and vitamin balls come
  back each time you enter their map, gym leaders and the other TM givers give their TM again, and Lance's side room
  and the sixth cabin each hold a ball. See "Regenerating items".
- **Glitch City** (new in build 9): after the Hall of Fame, with a Pokemon that knows FLY, the capsules in BILL's
  room offer the teleporter (build 11; builds 9 and 10 used his PC) and sends you to Route 14's Glitch City, the only place with glitch Pokemon, and only safe ones. See
  "Glitch City".

## Build 16 (2026-12-02): what changed since build 15

**UNTESTED DRAFT (2026-12-02): written and built, never played. Do not use on a save you care about; keep a backup.**

Nothing in build 16 has been played by a person or run in an emulator. It was built and checked by script only:
the patches re-apply to the clean dumps and refuse a wrong input (BPS), the header and global checksums are right,
and a fresh pret clone plus the full diffs rebuilds the same ROMs.

**Gift Pokemon are given again after the Champion** (owner rulings: "ALL events should be a yes after championship",
and gifts recur in every other generation). It is quiet and optional: nothing is announced, nobody pushes a
gift on you, and the giver behaves exactly as the first time. It starts once you are in the Hall of Fame, and a
gift comes back each time you enter its map again (leave and come back; a battle on the map does not count).
- **Magikarp salesman** (Mt. Moon Pokemon Center): offers MAGIKARP for 500 again.
- **EEVEE** (Celadon Mansion roof house): the Poke Ball is back on the table.
- **LAPRAS** (Silph Co. 7F): the worker gives LAPRAS again.
- **HITMONLEE and HITMONCHAN** (Fighting Dojo): both balls are back; each can be taken (both, as since build 14).
- **Mt. Moon fossils**: both the DOME FOSSIL and the HELIX FOSSIL are back on Mt. Moon B2F; the Super Nerd does
  not walk over again after the Champion. The fossils can be revived at the Cinnabar lab as usual.
- **OLD AMBER** (Pewter Museum back room): the scientist gives it again.
- **The Kanto starters** (Yellow): BULBASAUR from Melanie in Cerulean (her usual PIKACHU friendship check),
  CHARMANDER from Damian on Route 24 and SQUIRTLE from Officer Jenny in Vermilion are offered again.
- **Refused when full**: the game's own gift code is used, so a full party sends the Pokemon to the PC box and a
  full box refuses it (the ball or the offer stays); a full bag refuses a fossil or the OLD AMBER as before.
- How: rows in `data/maps/unnerf_regen.asm` clear the gift's event flag and show its Poke Ball again on map
  entry after the Hall of Fame, the same way the TMs and legendaries come back; LAPRAS is a status bit
  (BIT_GOT_LAPRAS) cleared on entering Silph Co. 7F. No save fields are added.

**Files and fingerprints of build 16** (SHA-1):

| Game | Output ROM | IPS | BPS |
|---|---|---|---|
| Yellow | `bf24678b7198b9141d67be4252d05c74b52a80b0` (CRC32 `4b57d6fd`) | `Yellow_UnNerf.ips` 18895 bytes, 781 records, `d3f03b8dfddfc37e7cd9e92a56a28bf47cb72592` | `bps/Yellow_UnNerf.bps` 16307 bytes, `dae1a9844762e996a6220da77e5158b0b1309a33` |


## Build 15 (2026-12-02): what changed since build 14

**UNTESTED DRAFT (2026-12-02): written and built, never played. Do not use on a save you care about; keep a backup.**

Nothing in build 15 has been played by a person or run in an emulator. It was built and checked by script only:
the patches re-apply to the clean dump and refuse a wrong input (BPS), the header and global checksums are right,
and a fresh pret clone plus the full diff rebuilds the same ROM. Red and Blue are unchanged from build 14.

**A third Poke Ball in Professor Oak's lab, with CLEFAIRY** (owner answer 18b: in the manga CLEFAIRY was the third
starter). It sits on the table to the left of the EEVEE ball, where Red and Blue have their third ball, so nothing
you walk past is blocked. Like the EEVEE ball it is optional and quiet:
- Before you have PIKACHU it is just a Poke Ball ("That's a POKe BALL"), and pressing A on it never starts the
  rival's scene; during the rival's scene and the walk to Oak it does nothing.
- After you have PIKACHU, pressing A on it shows CLEFAIRY's Pokedex page and asks "So! You want CLEFAIRY?"; YES gives
  CLEFAIRY at level 5 and the ball disappears for good. NO leaves it there. This works before or after the rival
  battle and on any later visit.
- A full party sends CLEFAIRY to the PC box; with the box full too the game refuses, as it does for gifts, and the
  ball stays.
- So PIKACHU, EEVEE and CLEFAIRY can all be had in the lab; your rival's EEVEE, his team and the story are unchanged.
- Save: the ball uses one more spare bit at the end of the game's own object-flag array (after the two used by the
  Lance and S.S. ANNE room balls), which the clean game never reads.

**Files and fingerprints of build 15** (SHA-1):

| Game | Output ROM | IPS | BPS |
|---|---|---|---|
| Yellow | `78edcfb1b4756fadf41fc0cd488040aa0a0533fe` (CRC32 `94d4130b`) | `Yellow_UnNerf.ips` 18783 bytes, 745 records, `e02ed210f899158caae59ba442c5adc4891c2e9e` | `bps/Yellow_UnNerf.bps` 16306 bytes, `c81b755f11fbaae979e535a8be5345832b224f66` |


## Build 14 (2026-12-02): what changed since build 13

**UNTESTED DRAFT (2026-12-02): written and built, never played. Do not use on a save you care about; keep a backup.**

Nothing in build 14 has been played by a person or run in an emulator. It was built and checked by script only:
the patches re-apply to the clean dumps and refuse a wrong input (BPS), the header and global checksums are right,
and a fresh pret clone plus the full diffs rebuilds the same ROMs. Unlike the post-game parts, this change is there
from the start of a new game (it does not wait for the Hall of Fame).

**Both Poke Balls in Professor Oak's lab, both fossils and both Fighting Dojo Pokemon can be taken** (owner answer
18). Nothing is announced and nothing is forced; the game plays as before, the extra Poke Balls simply stay:
- **Professor Oak's lab.** Your rival still snatches the EEVEE ball and you still get PIKACHU; his team and the
  rival battle are unchanged. The EEVEE ball now stays on the table: after you have PIKACHU, pressing A on it shows
  EEVEE's Pokedex page and asks "So! You want EEVEE?"; YES gives EEVEE at level 5 and the ball disappears. This
  works before or after the rival battle and on any later visit. A full party sends it to the PC box; a full box too
  refuses as gifts do. The three Kanto starters stay the game's own gifts (BULBASAUR from Melanie in Cerulean City,
  CHARMANDER on Route 24, SQUIRTLE from Officer Jenny in Vermilion City) with their own conditions; the owner's
  separate request for an extra CLEFAIRY ball in the lab is in build 15 (see above).
- **Mt. Moon fossils.** You take one fossil, the Super Nerd walks over and says the other one is his, as before; the
  fossil he claims no longer disappears. Press A on it to take it too (a full bag refuses it as before). Taking the
  second one does not make him walk again. Both fossils can be revived at the Cinnabar lab.
- **Fighting Dojo.** Taking HITMONLEE no longer locks HITMONCHAN (or the other way round); each ball can be taken once.

**Legendaries after the Champion (owner answer 5), checked for this game:** Mewtwo, Articuno, Zapdos, Moltres, both
Snorlax, the eight Power Plant Voltorb and Electrode and the truck MEW all come back on map entry after the Hall of
Fame, whether they were caught, defeated or run from (rows in `data/maps/unnerf_regen.asm`). Nothing is missing.
Gift Pokemon are not re-given in this build (build 16 adds that).

**Files and fingerprints of build 14** (SHA-1):

| Game | Output ROM | IPS | BPS |
|---|---|---|---|
| Yellow | `2cf866d55c21782d342f195f2cd775ac885ca229` (CRC32 `db7a4219`) | `Yellow_UnNerf.ips` 18665 bytes, 721 records, `269f57373aac5a0f86a97b7a8322b0385b68ae0f` | `bps/Yellow_UnNerf.bps` 16222 bytes, `c8efdbc06c6395c3fdcd20292e559497b1150401` |


## Build 13 (2026-12-01): what changed since build 12

**UNTESTED DRAFT (2026-12-01): written and built, never played. Do not use on a save you care about; keep a backup.**

Nothing in build 13 has been played by a person or run in an emulator. It was built and checked by script only:
the patches re-apply to the clean dumps and refuse a wrong input (BPS), the header and global checksums are right,
a fresh pret clone plus the full diffs rebuilds the same ROMs, the byte audit against build 12 passes, the static
area model passes with no new walk-off, and the ROM block table equals the recipes byte for byte. Before the Hall of
Fame the game plays as build 12: every change below waits for the first Hall of Fame entry.

**The Route 4 east end and the Route 6 and Route 11 corners are open again** (ruling 2, "give access to all of
these areas"). Builds 7 to 9 reached them from Cerulean City's south-west yard and Vermilion City's north-east
yard; build 10 walled them because, right after you crossed into the next map, the game still judged your next
step, SURF and CUT by the previous map's picture for one step (that is how SURF could carry you off the map).
Build 13 fixes the cause instead of walling the spots:
- right after a map crossing (only after the Hall of Fame), the game rebuilds its picture of the new map at once,
  so the first step, SURF and CUT on the new map see the new map;
- the strip of the next map that each map shows past its edge now carries the next map's post-game blocks too, so
  both sides of every crossing agree (48 strip rows on 15 maps).

**Owner choices are written but switched off** (nothing changes unless the owner picks them):
- the Route 16 pond with a SURF exception on Cycling Road (`UNNERF_R16_SURF=1`): after the Hall of Fame, SURF is
  allowed on Route 16 next to the pond even while the game keeps you on the bicycle; getting off the water puts you
  back on the bicycle. The pond, its level-100 water encounters and the exception come together. The other choice
  the owner was offered, a path through the trees, is not written (it needs its own map study);
- the south-edge sea (`UNNERF_SOUTH_SEA=1`): Route 19 east and west, Route 21 north-east and south and the
  Vermilion south cove, with level-100 water encounters;
- `UNNERF_EDGE_POCKETS=0` gives build 12's walls back.
Build with these set in the environment of `areas/mkareas.py` and then `build13.sh` (work-folder tools, not included in the Compendium).

**Files and fingerprints of build 13** (SHA-1):

| Game | Output ROM | IPS | BPS |
|---|---|---|---|
| Yellow | `0a1c946804906a30e12be58c7ebd459db04fad30` (CRC32 `7e64c670`) | `Yellow_UnNerf.ips` 6310 bytes, 258 records, `cd89e37c731f34ae38a813fd81d9594e1cc8e88c` | `bps/Yellow_UnNerf.bps` 5565 bytes, `9d721f5e0dde062105e386dd99ad9b217815ae53` |


## Builds 11 and 12 (2026-12-01): what changed since build 10

**UNTESTED DRAFT (2026-12-01): written and built, never played. Do not use on a save you care about; keep a backup.**

Nothing below has been played by a person. Build 11 passed the automated emulator suite (with three expected byte-audit
rows that build 12 rewrites); build 12 was only built and checked by script: the patches re-apply to the clean dumps, the
header checksums are right, a fresh pret clone plus the diffs gives the same ROMs, and the static table, area and byte
checks pass. Everything here happens only after your first Hall of Fame entry; before it the game plays as build 10.

**Glitch City is now entered through the two capsules in BILL's room** (build 11), not through his PC. Walk up to a
capsule and press A while facing it (any side works). With the Hall of Fame done, BILL helped and a party Pokemon that
knows FLY (fainted is fine), the game shows its own line "TELEPORTER is displayed on the PC monitor." with YES/NO. YES
plays the game's own Cell Separator text and sounds and sends you to Route 14's Glitch City; NO or any missing condition
does nothing, exactly like a capsule in the clean game. BILL's PC is the clean game's PC again at every point.

**MissingNo. is in Glitch City** (build 11). It is always one of the possible encounters, even when you own none of the
other species. What happens:
- On encounter: a level 100 MissingNo. with PAY DAY, WATER GUN, BIND. Its picture is garbled but stays inside the
  picture buffers. Your sixth bag item does not gain 128 and no Pokedex flag changes.
- On catch: it goes to the party or the box, no new Pokedex page opens, the sixth item and the Pokedex are unchanged,
  and the Hall of Fame records in the save stay byte-identical (checked by script with a pattern-filled record area).
- Not checked: a real Hall of Fame entry with MissingNo. in the party, the Day Care, a box round trip that recomputes
  its level (its growth-rate byte is invalid), and link trades. Do not trade it.
- After the Hall of Fame the same guards also protect the MissingNo. met through the old man / Cinnabar trick.
- Build 12: in Yellow the picture-size guard now runs before the Hall of Fame too. Yellow's MissingNo. picture is read
  from the first bytes of the ROM, where the Un-Nerf code has lived since build 6, so before Champion it could not be
  identical to the clean game anyway; the guard keeps any invalid picture size inside the buffers at all times. Every
  real picture is 7x7 or smaller and is not changed.

**Gifts and one-time Pokemon come back after the Hall of Fame** each time you enter their map again:
- the Master Ball: the Silph Co. president gives it again with his own text (build 11); with a full bag he says his own
  no-room line and gives nothing;
- Giovanni's TM27 and every gym leader's TM (since build 8);
- Mewtwo, Articuno, Zapdos, Moltres and both Snorlax (build 11), caught or defeated. Snorlax blocks the road again on
  every visit, so bring the POKe FLUTE. A legendary is not brought back while you stand on its square;
- new in build 12: the truck MEW. Once caught it used to be gone for good; after the Hall of Fame it is behind the truck
  again each time you enter the dock (STRENGTH still needed);
- new in build 12: the eight Voltorb and Electrode "items" in the Power Plant, caught or defeated.

**Hidden RARE CANDY and vitamins come back** (new in build 12), like the visible balls since build 8: RARE CANDY (Pokemon Mansion B1F), CALCIUM (Route 13), RARE CANDY (Route 17 (Cycling Road)), RARE CANDY (Cerulean City).
They are found again with the ITEMFINDER or by pressing A on the spot each time you re-enter the map. Other hidden
items (PP UP, NUGGET and so on) do not come back.

**Route 23's bottom-left pocket opens** (new in build 12) with the fix the Japanese builds use: its bottom square is
walled with the game's own block, so the pocket no longer lets you step into Route 22's tree line.

**Still not opened**: the south-edge sea strips (owner undecided), the Route 16 pond (it lies on Cycling Road, where
the game refuses Surf; it needs the owner's choice between a Surf exception and a path), the east end of Route 4 and
the corners of Route 11 and Route 6 (the screen-edge crossing problem described under build 10).

**Files and fingerprints of build 12** (SHA-1):

| Game | Output ROM | IPS | BPS |
|---|---|---|---|
| Yellow | `7f8997b190edea67d9e9466984e04aef045bcf98` (CRC32 `d8b3bb8d`) | `Yellow_UnNerf.ips` 6157 bytes, 257 records, `0009e4a7c03d4dd6283761268e3fd675cb77882f` | `bps/Yellow_UnNerf.bps` 5416 bytes, `509a7bb21672555d0d55b4842d2d412856a3b502` |

The sections below are kept from build 10 and describe the older builds; where they disagree with this section,
this section is right (for example "How to go" under Glitch City now means the capsules).

## Battle Professor Oak

- Where: Professor Oak in his lab in Pallet Town. Talk to him as usual.
- When: after you have entered the Hall of Fame at least once. The game counts your Hall of Fame entries and keeps the
  count in the save. Before your first entry, Oak is exactly as in the clean game.
- His talk is unchanged. He looks at your POKeDEX and gives his rating. With a complete POKeDEX he gives his full
  congratulation, as in the clean game. Nothing is skipped.
- Only after his last line does he ask: "Ho ho! <your name>, care to battle me?" with a YES/NO box. This question
  is the one line written for the patch: the game has no line in which Oak offers a battle.
- NO (or B) ends the talk as usual.
- YES starts the battle at once: a trainer battle with the game's own PROF.OAK trainer: his own picture, name and team, level 66 to 70.
  His team: TAUROS 66, EXEGGUTOR 67, ARCANINE 68, one fully evolved starter 69, GYARADOS 70.
- Yellow has no starter choice, so his starter follows your rival's Eevee, the same way the Champion's team does:
  rival JOLTEON, Oak has BLASTOISE; rival FLAREON, Oak has VENUSAUR; rival VAPOREON, Oak has CHARIZARD. His starter
  never shares a type with the rival's Eevee form.
- If you win, Oak uses his own words from the game. In battle he says his top POKeDEX rating line: "I have nothing
  left to say! You're the authority now!". Then you get the prize the game data gives him (6930). Back in the lab he
  gives his Champion's-room congratulation: "OAK: So, you won! Congratulations! You're the new POKeMON LEAGUE
  champion! You've grown up so much since you first left with <your starter>! <your name>, you have come of age!".
  He says it once after each win. You can talk to him again and battle again as often as you like.
- If you lose, it is a normal loss: you black out, lose half your money and wake up at the last Pokemon Center.
- The battle does not change the story, your rival, the Hall of Fame or the diploma.

## Route 1 side grass

- Where: Route 1, on the left (west) edge, a little north of the middle: a 2 by 4 patch of tall grass cut into the
  tree line (squares x 2-3, y 14-17). Walk in from the open ground on its right. Trees and posts close it on the other three sides.
- When: only after you have entered the Hall of Fame (the Hall of Fame count in the save is 1 or more). Before that,
  Route 1 is exactly the clean map and the patch cannot be entered.
- What lives there: one of 81 fully evolved or single-stage Pokemon, every one at **level 100**, at Route 1's own
  encounter rate. Each species is equally likely. The list includes the five legendaries (Articuno, Zapdos, Moltres,
  Mewtwo, Mew).
- Hidden stats: half of them have the best DVs (all 15), the other half have Attack 15 and Defense, Speed and Special
  10, which is the best spread that is shiny when the Pokemon is moved to Gold, Silver or Crystal. Their stat
  experience is already at the maximum (65535 in every stat), so there is nothing left to train: the stats you see in
  battle are the final ones, and a caught one keeps them, in the party or in the PC box.
- Moves: each species knows a fixed competitive set (table below), with full PP. All moves are ones the species can
  learn in this game. The New York move of this patch is never added here.
- Repel does not keep them away (a Repel only blocks wild Pokemon below your lead's level).
- Catching: the species' own catch rate applies; a Master Ball always works. Some of them can use Explosion or
  Selfdestruct (Exeggutor, Gengar, Golem, Muk, Cloyster, Electrode, Weezing, Onix, Snorlax), which ends the battle.
- Saves: a save made standing in the patch loads fine on the patched game. Do not load such a save in the clean game:
  there the patch is a gap behind the trees, and walking left from it leads off the map and breaks the game. A save
  made anywhere else is not affected.

| Species | Moves |
|---|---|
| RHYDON | EARTHQUAKE, ROCK SLIDE, BODY SLAM, SUBSTITUTE |
| NIDOKING | EARTHQUAKE, BLIZZARD, THUNDERBOLT, BODY SLAM |
| SLOWBRO | AMNESIA, SURF, THUNDER WAVE, REST |
| EXEGGUTOR | SLEEP POWDER, PSYCHIC, STUN SPORE, EXPLOSION |
| GENGAR | HYPNOSIS, THUNDERBOLT, NIGHT SHADE, EXPLOSION |
| NIDOQUEEN | EARTHQUAKE, BLIZZARD, THUNDERBOLT, BODY SLAM |
| ARCANINE | FIRE BLAST, BODY SLAM, HYPER BEAM, AGILITY |
| GYARADOS | BLIZZARD, THUNDERBOLT, BODY SLAM, HYPER BEAM |
| BLASTOISE | SURF, BLIZZARD, BODY SLAM, REST |
| FEAROW | DRILL PECK, DOUBLE-EDGE, HYPER BEAM, AGILITY |
| ARBOK | GLARE, EARTHQUAKE, BODY SLAM, HYPER BEAM |
| PARASECT | SPORE, SLASH, SWORDS DANCE, HYPER BEAM |
| GOLEM | EARTHQUAKE, ROCK SLIDE, BODY SLAM, EXPLOSION |
| MAGNETON | THUNDERBOLT, THUNDER WAVE, HYPER BEAM, REST |
| DRAGONITE | AGILITY, WRAP, BLIZZARD, HYPER BEAM |
| NINETALES | FIRE BLAST, BODY SLAM, CONFUSE RAY, HYPER BEAM |
| RAICHU | THUNDERBOLT, THUNDER WAVE, BODY SLAM, SEISMIC TOSS |
| KABUTOPS | SWORDS DANCE, SLASH, SURF, HYPER BEAM |
| SEADRA | SURF, BLIZZARD, AGILITY, HYPER BEAM |
| SANDSLASH | SWORDS DANCE, EARTHQUAKE, ROCK SLIDE, BODY SLAM |
| OMASTAR | SURF, BLIZZARD, SEISMIC TOSS, REST |
| WIGGLYTUFF | SING, BODY SLAM, BLIZZARD, THUNDER WAVE |
| FLAREON | FIRE BLAST, BODY SLAM, QUICK ATTACK, HYPER BEAM |
| JOLTEON | THUNDERBOLT, THUNDER WAVE, DOUBLE KICK, PIN MISSILE |
| VAPOREON | SURF, BLIZZARD, ACID ARMOR, REST |
| POLIWRATH | AMNESIA, HYPNOSIS, SURF, PSYCHIC |
| BEEDRILL | SWORDS DANCE, TWINEEDLE, AGILITY, HYPER BEAM |
| DODRIO | DRILL PECK, BODY SLAM, AGILITY, HYPER BEAM |
| PRIMEAPE | SUBMISSION, ROCK SLIDE, BODY SLAM, HYPER BEAM |
| DUGTRIO | EARTHQUAKE, SLASH, ROCK SLIDE, SUBSTITUTE |
| VENOMOTH | PSYCHIC, SLEEP POWDER, STUN SPORE, MEGA DRAIN |
| DEWGONG | SURF, BLIZZARD, BODY SLAM, REST |
| BUTTERFREE | PSYCHIC, SLEEP POWDER, STUN SPORE, MEGA DRAIN |
| MACHAMP | SUBMISSION, EARTHQUAKE, ROCK SLIDE, BODY SLAM |
| GOLDUCK | SURF, BLIZZARD, SEISMIC TOSS, REST |
| HYPNO | PSYCHIC, HYPNOSIS, THUNDER WAVE, REST |
| GOLBAT | CONFUSE RAY, DOUBLE-EDGE, MEGA DRAIN, HYPER BEAM |
| MUK | SLUDGE, BODY SLAM, THUNDERBOLT, EXPLOSION |
| KINGLER | CRABHAMMER, SWORDS DANCE, BODY SLAM, HYPER BEAM |
| CLOYSTER | CLAMP, BLIZZARD, EXPLOSION, HYPER BEAM |
| ELECTRODE | THUNDERBOLT, THUNDER WAVE, SCREECH, EXPLOSION |
| CLEFABLE | BLIZZARD, THUNDERBOLT, BODY SLAM, THUNDER WAVE |
| WEEZING | SLUDGE, THUNDERBOLT, FIRE BLAST, EXPLOSION |
| PERSIAN | SLASH, BUBBLEBEAM, THUNDERBOLT, HYPER BEAM |
| MAROWAK | EARTHQUAKE, BLIZZARD, BODY SLAM, SEISMIC TOSS |
| ALAKAZAM | PSYCHIC, SEISMIC TOSS, THUNDER WAVE, RECOVER |
| PIDGEOT | DOUBLE-EDGE, HYPER BEAM, AGILITY, SKY ATTACK |
| STARMIE | PSYCHIC, BLIZZARD, THUNDER WAVE, RECOVER |
| VENUSAUR | RAZOR LEAF, SLEEP POWDER, BODY SLAM, SWORDS DANCE |
| TENTACRUEL | WRAP, SWORDS DANCE, BLIZZARD, HYPER BEAM |
| SEAKING | SURF, BLIZZARD, AGILITY, DOUBLE-EDGE |
| RAPIDASH | FIRE BLAST, BODY SLAM, AGILITY, HYPER BEAM |
| RATICATE | SUPER FANG, BODY SLAM, BLIZZARD, HYPER BEAM |
| CHARIZARD | FIRE BLAST, EARTHQUAKE, SWORDS DANCE, HYPER BEAM |
| VILEPLUME | SLEEP POWDER, STUN SPORE, MEGA DRAIN, SWORDS DANCE |
| VICTREEBEL | RAZOR LEAF, WRAP, SLEEP POWDER, HYPER BEAM |
| KANGASKHAN | BODY SLAM, HYPER BEAM, EARTHQUAKE, ROCK SLIDE |
| LICKITUNG | SWORDS DANCE, BODY SLAM, HYPER BEAM, EARTHQUAKE |
| LAPRAS | BLIZZARD, THUNDERBOLT, BODY SLAM, CONFUSE RAY |
| SCYTHER | SWORDS DANCE, SLASH, AGILITY, HYPER BEAM |
| PINSIR | SWORDS DANCE, BODY SLAM, HYPER BEAM, SEISMIC TOSS |
| TANGELA | SLEEP POWDER, SWORDS DANCE, BODY SLAM, HYPER BEAM |
| ONIX | EARTHQUAKE, ROCK SLIDE, EXPLOSION, BODY SLAM |
| CHANSEY | ICE BEAM, THUNDERBOLT, THUNDER WAVE, SOFTBOILED |
| MR.MIME | PSYCHIC, THUNDERBOLT, THUNDER WAVE, SEISMIC TOSS |
| HITMONLEE | HI JUMP KICK, BODY SLAM, SEISMIC TOSS, MEDITATE |
| HITMONCHAN | SUBMISSION, BODY SLAM, SEISMIC TOSS, AGILITY |
| MAGMAR | FIRE BLAST, PSYCHIC, CONFUSE RAY, HYPER BEAM |
| ELECTABUZZ | THUNDERBOLT, PSYCHIC, THUNDER WAVE, SEISMIC TOSS |
| TAUROS | BODY SLAM, HYPER BEAM, BLIZZARD, EARTHQUAKE |
| FARFETCH'D | SWORDS DANCE, SLASH, AGILITY, BODY SLAM |
| JYNX | LOVELY KISS, BLIZZARD, PSYCHIC, REST |
| DITTO | TRANSFORM |
| SNORLAX | BODY SLAM, HYPER BEAM, EARTHQUAKE, SELFDESTRUCT |
| PORYGON | PSYCHIC, ICE BEAM, THUNDER WAVE, RECOVER |
| AERODACTYL | DOUBLE-EDGE, FIRE BLAST, AGILITY, HYPER BEAM |
| MEW | PSYCHIC, BLIZZARD, THUNDER WAVE, SOFTBOILED |
| MOLTRES | FIRE BLAST, FIRE SPIN, AGILITY, HYPER BEAM |
| ARTICUNO | BLIZZARD, AGILITY, REST, HYPER BEAM |
| ZAPDOS | THUNDERBOLT, DRILL PECK, THUNDER WAVE, AGILITY |
| MEWTWO | PSYCHIC, AMNESIA, RECOVER, BLIZZARD |

## Post-game areas (build 7)

After the Hall of Fame (the saved Hall of Fame count is not 0) these sealed spots open. Before that the game plays as
in build 6: the only new data that exists before the Hall of Fame are the three warps of the sixth S.S. ANNE cabin,
which sit in a wall and inside the sealed cabin, where no one can reach them.

How it works: a table of the game's own map blocks is written into the map in memory each time a map loads (warp,
door, connection, Fly, continue, return from battle), only when the Hall of Fame count is not 0. The map data in the
ROM is unchanged, and no new graphics or text were added. The Route 1 bay of build 6 is now the first row of this
table and behaves exactly as before.

**Grass and water with level 100 encounters** (about 1 in 10 steps, 25/256, the same 81 sets as the Route 1 bay:
level 100, DVs all 15 or shiny with Attack 15, maximum stat experience, competitive moves; Repel does not stop them):

| Where | What opens | Encounters |
|---|---|---|
| Route 1 | the bay beside the west tree line (build 6) | grass x2-3 y14-17 |
| Route 2 | the sealed strip west of the road, with 12 tall grass squares | grass x0-7 y20-21 |
| Route 25 | the lake behind the north-east tree line (Surf) | water x56-59 y2-13 and x36-59 y14-17 |
| Route 24 | the pond east of the Nugget Bridge (Surf) | water x16-19 y22-34 |
| Route 6 | the south-west pond (Surf) | water x0-6 y32-35 |
| Route 12 | the small pond in the north (Surf) | water x16-18 y4-7 |
| Fuchsia City | the LAPRAS pond in the south-west (Surf; the LAPRAS sprite stays on it) | water x5-11 y16-18 |
| Route 13 | the channel along the south edge (Surf) | water x4-34 y14-16 |
| Route 14 | the water along the east edge (Surf) | water x16-18 y20-49 |

Fishing in the opened water gives the normal rod results.

**Ground only, no encounters**: Route 18's east field (two ways in: beside the lower BIRD KEEPER, who stands in the
first one, and one square further down, added in build 10); Route 2's north and south pockets; four pockets on Route 23;
Saffron City's top-left and top-right corners; Viridian City's south-west and south-east yards; Pewter City's
south-east and south-west yards; Cerulean City's south-west yard; Route 1's two top strips
with Viridian City's two middle pockets; Vermilion City's north-east yard.

**Lance's side room**: in the Elite Four rematch the game no longer walks you down the hall to LANCE (build 10; in
builds 7 to 9 that walk took you past the chamber and locked the door behind you, so the chamber could not be reached).
You arrive on the stairs from AGATHA's room with control, the closed chamber to the right is open, and the door to
LANCE still closes behind you at the usual place when you walk on to him. Until then you can also go back down the
stairs to AGATHA's room. The game's own hidden MAX ELIXER, which sat on an unused map, is now in the chamber at
(22,1). Before the Hall of Fame the walk plays as always.

**The S.S. ANNE returns**: after the Hall of Fame the sailor in Vermilion City checks your ticket again with his own
lines ("flashed the S.S.TICKET! ... Welcome to S.S.ANNE!"), the gambler asks "Did you see S.S. ANNE moored in the
harbor?", and the ship is at the dock and can be boarded. Trainers give their after-battle lines and the rival stays
gone. The S.S.TICKET must be in the bag (not in the PC). The departure scene is not played again. If you left the ship
by Dig, Escape Rope or Teleport before it sailed, the departure is marked as seen the first time you reach the dock
after the Hall of Fame. The truck MEW is unchanged.

**The sixth cabin**: B1F has a sixth cabin door at the right end of the corridor; the cabin is the same room as the
sixth cabin on 2F. Build 8 puts a PP UP ball in it (see "Regenerating items").

**Not opened**: the south-edge sea strips (owner's choice); the Route 16 pond (it lies on Cycling Road,
where the game itself refuses Surf, so builds 7 to 9 opened only its shore; build 10 drops it and its encounter row);
the east end of Route 4 and the corners of Route 11 and Route 6 that builds 7 to 9 reached from Cerulean and
Vermilion (right after crossing into them the screen still shows the previous map for one step, which let the
player Surf off the map, step off the map or step into a wall; build 10 walls those crossings with the same blocks
the yards already use).

**Saves**: a save made after the Hall of Fame inside an opened area, in Lance's side room, on the S.S. ANNE or at the
dock must be continued on build 7 or later. On the clean game or an older build the player can stand in a wall, and
leaving the ship can put the player on water at the dock. A save made on build 7, 8 or 9 on one of the squares
build 10 closes (above) loads standing in a wall: step out, or use FLY (tested on every such square).

## Regenerating items (build 8)

After the Hall of Fame (the saved Hall of Fame count is not 0) the game's one-copy items come back. Before that the
game plays as in build 7. Everything uses the game's own items, objects, texts and routines; no text was added.

**Item balls** (46 balls): every ball that holds one of the 18 TMs that exist only once (TM03, 04, 08, 10, 12, 14, 16,
19, 20, 22, 25, 26, 30, 40, 43, 44, 45 and 47), every RARE CANDY ball (11) and every vitamin ball (HP UP, PROTEIN, IRON,
CARBOS, CALCIUM) is there again each time you enter its map: by a door or warp, across a map edge, by Fly, Teleport,
Dig or Escape Rope, after a black-out, and on Continue. Coming back from a battle on the same map is not a new entry,
so a ball you took stays gone until you leave. TM08 and TM44 are on the S.S. ANNE, which is back at the dock after the
Hall of Fame (build 7). Hidden items do not come back.

| Map | Balls that come back |
|---|---|
| Route 2 | HP UP (13,45) |
| Route 4 | TM04 (57,3) |
| Route 9 | TM30 (10,15) |
| Route 12 | TM16 (14,35), IRON (5,89) |
| Route 15 | TM20 (18,5) |
| Route 24 | TM45 (10,5) |
| Route 25 | TM19 (22,2) |
| Cerulean Cave 1F | RARE CANDY (29,16) |
| Pokemon Tower 4F | HP UP (12,16) |
| Pokemon Tower 6F | RARE CANDY (6,8) |
| Wardens House | RARE CANDY (8,3) |
| Pokemon Mansion 1F | CARBOS (18,21) |
| Power Plant | CARBOS (7,25), HP UP (28,3), RARE CANDY (34,3), TM25 (26,32) |
| Mt Moon 1F | RARE CANDY (35,31), TM12 (5,32) |
| Mt Moon B2F | HP UP (25,21) |
| Ss Anne 1F Rooms | TM08 (12,15) |
| Ss Anne 2F Rooms | RARE CANDY (0,12) |
| Ss Anne B1F Rooms | TM44 (10,2) |
| Victory Road 3F | TM47 (7,7) |
| Rocket Hideout B3F | TM10 (26,17), RARE CANDY (20,14) |
| Rocket Hideout B4F | HP UP (10,12), IRON (12,20) |
| Silph Co 5F | PROTEIN (4,6) |
| Silph Co 6F | HP UP (3,12) |
| Silph Co 7F | CALCIUM (1,9), TM03 (24,11) |
| Silph Co 10F | TM26 (2,12), RARE CANDY (4,14), CARBOS (5,11) |
| Pokemon Mansion 2F | CALCIUM (28,7) |
| Pokemon Mansion 3F | IRON (25,5) |
| Pokemon Mansion B1F | RARE CANDY (10,2), TM14 (19,25), TM22 (5,4) |
| Safari Zone East | CARBOS (20,13) |
| Safari Zone North | PROTEIN (25,1), TM40 (19,7) |
| Cerulean Cave 2F | RARE CANDY (0,11) |
| Victory Road 1F | TM43 (11,0), RARE CANDY (9,2) |

**Gym leaders and other givers**: their "got the TM" flag is cleared each time you enter their map, so the game's
own "here, take this" path runs again: Brock (TM34), Misty (TM11), Lt. Surge (TM24), Erika (TM21), Koga (TM06),
Sabrina (TM46), Blaine (TM38) and Giovanni (TM27, he is back in his gym each visit and fades out after his advice as
before), the Viridian City sleepy man (TM42), the Celadon City old man (TM41), the Celadon 3F clerk (TM18), the Celadon
roof girl (TM13, TM48, TM49, still for a drink each), the COPYCAT (TM31, still for a POKe DOLL), Mr. PSYCHIC (TM29), the
Route 12 gate girl (TM39), the Cinnabar Lab scientist (TM35), the Silph Co. 2F worker (TM36) and the Cerulean thief
(TM28, back in the yard each visit; he hides again after giving it). The leaders do not battle again. Talk once for
the TM, again for the usual advice; leave and come back for another. With a full bag the game's own "no room" line
shows and the next talk tries again.

After Giovanni gives TM27 again, the game's own code marks the Route 22 rival for a battle; the next time you enter
Route 22 that mark is cleared again before anything is drawn, so no rival battle starts.

**Lance's side room** holds a RARE CANDY ball at (19,3). It comes back each time you enter the INDIGO PLATEAU lobby,
so it is one per Elite Four run (saving in Lance's room and pressing Continue does not bring it back).

**The sixth S.S. ANNE cabin** holds a PP UP ball at (22,11) that comes back each time you enter the B1F cabins.

Before the Hall of Fame both new balls are hidden and cannot be taken, also on a save from an older build.

**Celadon roof girl, full bag**: in the original game she takes the drink before trying to give the TM, so with a
full bag the drink is lost. After the Hall of Fame (where she can now be asked again and again) she gives the drink
back in that case. Before the Hall of Fame this is unchanged.

**Limits and notes**: a black-out is a new entry, so a black-out destination counts; standing on a ball's square
when you save, the ball is drawn under you after Continue until you step off. A save made after the Hall of Fame loads
on the clean game or an older build; there the taken balls simply stay taken.

## Glitch City (build 9)

After the Hall of Fame, BILL's PC can send you to a Glitch City, where the wild Pokemon are glitch Pokemon. Before the
Hall of Fame, and whenever the conditions below are not all met, BILL's PC is exactly as before.

**How to go** (build 11 and later): in BILL's house on Route 25, walk up to one of the two capsules and press A while facing it. The teleporter is offered when
you have helped BILL (the game's own flag), you are in the Hall of Fame, and a Pokemon in your party knows FLY (it may
be fainted). FLY is required on purpose: it is an HM, so it cannot be forgotten, and it is your way back.

- The PC shows the game's own line "TELEPORTER is displayed on the PC monitor." with YES/NO. No new text.
- NO (or B): nothing happens, as with a capsule in the clean game. BILL's PC always shows his list, as in the clean game.
- YES: the game's own "initiated TELEPORTER's Cell Separator!" with its sounds, and you arrive in Route 14's Glitch City.
  This is the same place the old Safari Zone timer trick reaches from Route 14, reached with the game's own warp code.

**The place**: 43 squares on foot, 56 with Surf. It has no exit, no map edge, nothing to cut and no PC. Leave by FLY or TELEPORT, or by blacking out.
Saving there is safe: Continue puts you back on the same square and you can fly away.

**The Pokemon there** (and nowhere else in the game): glitch Pokemon, about 1 in 17 steps (Route 14's own rate, $0F).

- Only glitch Pokemon that the Pokedex files under a species you already own appear. So a catch never adds a Pokedex
  entry, and with none of those species owned there are no encounters at all.
- Each is level 100 with the side-grass rules: DVs all 15 or shiny with Attack 15, maximum stat experience. Its stats
  come from the base stats of the species it is filed under, and it knows that species' own level 100 moves (not the
  glitch move list). Repel does not stop them. They can be caught to the party or the box.
- Fishing there gives only the rods' own no-catch answers ("Not even a nibble!"; the SUPER ROD may say "Looks like
  there's nothing here.") and no battle (build 10; build 9 gave ordinary rod Pokemon there).
- Their names show as garbage characters, and CB's cry is the TINK sound effect instead of a cry: that is the glitch.

| Game | In Glitch City | Left out by the sound check |
|---|---|---|
| Yellow | CB (filed under MAGNEMITE), E8 (SEAKING), E9 (NIDORINO), EF (WIGGLYTUFF), F0 (CHARIZARD), F5 (SNORLAX) | F1, FC, FE |

**What safe means here**: each one's picture fits the game's picture buffers (no Hall of Fame damage), its Pokedex
number is a real one (no item duplication), its name has no harmful text control codes, it cannot evolve, and its cry starts
a real sound in every audio bank of the game. Tested: caught to party and box, viewed in the party, the PC and the
Pokedex, left at the Day Care and taken back, used in battle, a field move used, then the Hall of Fame entered and its
records checked, then the Hall of Fame PC.

**Left out**: every glitch Pokemon other than MissingNo. (added in build 11 with its side effects guarded; see "Builds 11 and 12") with a known side effect (item duplication, Hall of Fame
damage, text control codes in the name, evolution into another glitch). The ones in the right-hand column passed every
other test but their cry starts in the middle of a sound in at least one audio bank, so they stay out.

**Before the Hall of Fame** the Safari timer trick still reaches the same Glitch City with the same encounters as
build 8 (none were found there). After the Hall of Fame that Glitch City has the glitch Pokemon too.

**Do not trade glitch Pokemon** to another version or to Gold, Silver or Crystal.

## Files

| File | For | What |
|---|---|---|
| `Yellow_UnNerf.ips` | Yellow | everything above, IPS (61461 bytes, 412 records) |
| `bps/Yellow_UnNerf.bps` | Yellow | the same change as a BPS (checks the input CRC32) |

## Input (exact), how to apply, output

| Game | Clean input (No-Intro) | Input SHA-1 | Input CRC32 | Output SHA-1 | Output CRC32 |
|---|---|---|---|---|---|
| Yellow | `Pokemon - Yellow Version - Special Pikachu Edition (USA, Europe) (CGB+SGB Enhanced).gb` | `cc7d03262ebfaf2f06772c1a480c7d9d5f4a38e1` | `7d527d62` | `1f214a5582cb3b23d842a2f3a99177dde7229e22` | `063a7dba` |

Check your dump's SHA-1 first; other regions and revisions are not supported. The IPS files do not check the input; the
BPS files refuse a wrong input. Apply with Floating IPS, Lunar IPS, Rom Patcher JS or any IPS/BPS tool. The result must
have the output SHA-1 above. The ROM size is unchanged; the header checksums are already correct in the output.
Apply the patch to the clean dump, not to an older build's ROM.

Saves are compatible both ways with the clean game: nothing in the save file or in RAM was added or moved. The truck Mew uses three event flags the clean game never reads. The Oak battle uses one more such flag, and only while the battle runs, so it is never set in a save. A save made inside the dock loads in the clean game too (which then shows the ship again). In the clean game a starter Raichu is an ordinary Raichu and does not follow. On the clean game Oak just gives his rating, as always. The side grass needs nothing in the save either: the patched game opens it whenever Route 1 is loaded and the Hall of Fame count is not 0 (but see the note above about saving inside it). The post-game areas likewise need nothing in the save (but see "Saves" under "Post-game areas"). The regenerating items use the game's own item and event flags; the three new room balls (Lance's room, the S.S. ANNE cabin and the CLEFAIRY ball) use three spare bits at the end of the game's own object-flag array, which the clean game never reads. Glitch City needs nothing in the save; a save made there loads on the clean game in the same Glitch City (it exists in the original game too), where FLY still works.

## What each change does (ROM offsets)

| Feature | Offset | Size | Where (pokeyellow) |
|---|---|---|---|
| Surf and Fly | `0x38698`, `0x386B4` | 1 byte each | TM/HM bits of Pikachu and Raichu in `BaseStats` |
| Starter evolves | `0xD809` | 1 byte | `ItemUseEvoStone`: the refusal branch is never taken |
| Starter Raichu | `0xFCDC5`, `0xFCE27`, `0xFD0DF` | 16 bytes | `IsStarterPikachuAliveInOurParty`, `IsThisMonStarterPikachu`, `IsPlayerPikachuAsleepInParty`: the species test accepts Pikachu or Raichu |
| Starter Raichu | `0xFF26F` | 12 bytes, new | free space at the end of bank `$3F`: the shared species test |
| Sailor | `0x198BF` | 2 bytes | `VermilionCityDefaultScript`: `jr nz, .ship_departed` becomes `ret nz` |
| Sailor | `0x19976`, `0x199AA` | 1 and 16 bytes | `VermilionCitySailor1Text`: the "ship set sail" branch also lets you pass, like the ticket branch |
| Dock | `0x1D458` | 5 bytes | `VermilionDock_h` points at the new object data; the first instruction of `VermilionDock_Script` becomes a jump to the new script (the script and text addresses the game stores in the save stay the clean ones) |
| Dock | `0x1D5C7` | 2 bytes | the dock's one text entry (an unused text) now points at the truck text |
| Dock | `0x1E698` (346 bytes in build 6, 370 in build 7) | new | free space at the end of bank 7: the map script (removes the ship and its entrance once it has left, checks whether Mew was caught), the truck text and its script, the dock's object data with two sign events on the truck |
| Oak battle | `0x1C392` | 3 bytes | the first instruction of `OaksLab_Script` becomes a jump to the new map script, which then runs the clean script |
| Oak battle | `0x1C9E9` | 3 bytes | `OaksLabOak1Text`: the jump after `DisplayDexRating` goes to the new routine instead of straight to the end |
| Oak battle | `0x1E80A` (192 bytes; `0x1E7F2` in build 6) | new | free space in bank 7, right after the dock code: the question, the battle set-up, and (build 6) two short stubs that show Oak's own lines from the game instead of written ones |
| Oak battle | `0x440` | 3 bytes | `OverworldLoopLessDelay`: the lab's "no black-out in Oak's lab" jump goes through a new check |
| Oak battle | `0x3FEF` (11 bytes) | new | free space at the end of bank 0: during an Oak battle a loss in the lab blacks out like anywhere else; otherwise the lab rule is the clean one |
| New York moves | `0xF29D`, `0x3ED4B` | 5 bytes each | `_AddPartyMon` and `LoadEnemyMonData` go through the new routines |
| New York moves | `0xFAD8`, `0x3FBAB` (157 and 172 bytes) | new | free space at the end of banks 3 and `$0F` (build 5: the bank `$0F` routine is one instruction longer, so gifts sent to the PC box get the move too; build 6: 9 bytes longer for the side-grass call) |
| Side grass | `0x1`, `0x9` | 7 and 6 bytes | the unused gaps after the `rst $00` and `rst $08` vectors (the vectors themselves are unchanged): a stub that loads the map blocks and then calls the opener |
| Side grass | `0x6E6`, `0xF0C`, `0xF46` | 3 bytes each | `CheckMapConnections`, `LoadScreenRelatedData` (used by `LoadMapData`) and `ReloadMapAfterPrinter`: the block load goes through the stub |
| Side grass | `0x138BD` | 18 bytes | `TryDoWildEncounter`: the Repel check goes through the new routine, which first picks the side-grass Pokemon |
| Side grass | `0xF2C7` | 8 bytes | `_AddPartyMon`: the stat-experience fill goes through the new routine (maximum plus the move set for a side-grass catch, 0 as before otherwise) |
| Side grass | `0xE7E0` | 8 bytes | `SendNewMonToBox`: the same for a catch that goes to the PC box |
| Side grass | `0x1E8CA` (part of the 1321 bytes below; `0x1E8B2`, 715 bytes, in build 6) | new | free space in bank 7 after the Oak code: the opener (6 map blocks), the encounter pick, the battle set-up (moves, DVs, stats) and the 81 sets |
| Side grass | `0x3FBB0` | 9 bytes | the bank `$0F` New York routine first calls the side-grass battle set-up (the rest of that routine moved by 9 bytes) |
| Post-game areas | `0x13868` | 21 bytes | `TryDoWildEncounter`: the grass/water rate test becomes a far call that also checks the area table (13 bytes plus 8 unused) |
| Post-game areas | `0x1E8CA` (1321 bytes) | new | bank 7, after the Oak code: the block table writer, the area lookup, the rate and pick hooks, the battle test, the 81 sets, the block table (122 blocks on 19 maps) and the area table (11 rows) |
| Post-game areas | `0xA`, `0xE7E1`, `0xF2C8`, `0x138BE`, `0x1C393`, `0x1C9EA`, `0x1D458`, `0x1D5C7`, `0x3FBB1` | 1-2 bytes each | addresses of the moved bank 7 code (the dock code grew by 24 bytes) |
| S.S. ANNE return | `0x1E698` (370 bytes) | new | the dock code of build 6 with the Hall of Fame branch (keeps the ship, marks the departure as seen) |
| S.S. ANNE return | `0x198BA`, `0x1994D`, `0x19970` | 5 bytes each | `VermilionCityDefaultScript`, `VermilionCityGambler1Text`, `VermilionCitySailor1Text`: the "ship has left" test goes through a new routine that answers "not left" after the Hall of Fame |
| S.S. ANNE return | `0x1A8A3` (14 bytes) | new | free space in bank 6: that routine |
| Sixth cabin | `0x6165A`, `0x61D6A` | 2 bytes each | `SSAnneB1F_h`, `SSAnneB1FRooms_h` point at the new object data |
| Sixth cabin | `0x62702` (241 bytes) | new | free space in bank `$18`: the two maps' object data with the cabin's three warps added |
| Lance's side room | `0xF26A8`, `0xF27D2`, `0x75FBF` | 1, 2 and 3 bytes | the hidden MAX ELIXER's map and square in `HiddenEventMaps`, its event list and `HiddenItemCoords` (same flag) |
| Regenerating items | `0xDAE` | 2 bytes | `LoadMapHeader`: its first far call goes to the new map-entry routine (same bank), which first runs the native toggle loader |
| Regenerating items | `0xFB75` (332 bytes) | new | bank 3, right after the New York routine: the map-entry routine, the toggle table (46 balls, Giovanni, the thief, the two room balls), the event table (17 givers and Route 22) and the room-ball list |
| Regenerating items | `0x5A242`, `0x5A247` | 2 bytes each | `LancesRoom_h`: text and object pointers to the new data |
| Regenerating items | `0x5A556` (47 bytes) | new | free space in bank `$16`: Lance's room text pointers and object data with the RARE CANDY ball |
| Regenerating items | `0x62702` (248 bytes) | grown | the bank `$18` cabin object data gets the PP UP ball (7 bytes) |
| Regenerating items | `0x483E6` | 2 bytes | `CeladonMartRoofScript_GiveDrinkToGirl`: the no-room line goes through the new routine |
| Regenerating items | `0x4A540` (20 bytes) | new | free space in bank `$12`: after the Hall of Fame, give the drink back, then print the native no-room line |
| Glitch City | `0xF28EA` | 2 bytes | Bill's House PC hidden event (`HiddenEventsFor_BILLS_HOUSE`): the routine address points at the new Bill's PC routine (bank 7, as before) |
| Glitch City | `0x1EEEF` (146 bytes) | new | free space in bank 7 after the Un-Nerf code: the Bill's PC routine (Champion, helped-Bill and FLY checks, the native monitor line with YES/NO, the native Cell Separator, the warp) |
| Glitch City | `0x1E698` (2135 bytes) | grown | the bank 7 Un-Nerf code: the glitch pick (owned species only), the wild-battle test, the real-species moves, two area rows and the glitch list |
| Glitch City | `0xF602B` | 3 bytes | `InitBattleCommon`: `ld a, [wEnemyMonSpecies2]` becomes a call that answers "wild" for a glitch Pokemon in Glitch City |
| Glitch City | `0xF6946` (14 bytes) | new | free space in bank `$3D`: that routine |
| Glitch City | `0xE7E1`, `0xF2C8`, `0x1E8D4`, `0x1E902`, `0x3FBB1` | 1-2 bytes each | addresses of the moved bank 7 code |
| Build 10 fixes | `0xE15B` | 3 bytes | `RodResponse`: `ld [wRodResponse], a` becomes a call to the routine below |
| Build 10 fixes | `0xFCC1` (20 bytes) | new | bank 3, after the map-entry routine: after the Hall of Fame, in a Glitch City area row, the rod's answer becomes the native "no bite" |
| Build 10 fixes | `0x5A2F6` | 5 bytes | `WalkToLance`: its first two instructions become a call to the routine below plus 2 unused bytes |
| Build 10 fixes | `0x5A585` (14 bytes) | new | bank `$16`, after Lance's room data: after the Hall of Fame, return without the walk; otherwise the two native instructions |
| Build 10 fixes | `0x1E698` (2141 bytes) | grown | the bank 7 Un-Nerf code: the block table now has 125 blocks on 18 maps (Route 16 dropped; a second Route 18 entrance; Cerulean's west column and Vermilion's top row and east column walled) and the area table 10 rows plus the 2 Glitch City rows; the Glitch City position test is split out for the rod routine |
| Build 10 fixes | `0xF28EA`, `0x1EEF5` (146 bytes) | 1 byte; moved | Bill's PC routine moved by 6 bytes, and its hidden-event address with it |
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
showed in battle. Gift Pokemon (Eevee, Lapras, the fossils, the Magikarp) are decided when they are handed over. This
now also works when the party is full and the gift goes to the PC box (fixed in build 5; build 4 never gave the move
there). Nothing is decided when the save file is created: save in front of Snorlax and each attempt is a fresh roll.
Trainers' Pokemon are never affected, and Professor Oak's team is the game's own.

Source: Bulbapedia, "List of PCNY event Pokemon distributions in Generation II".

## Build 5 tests (2026-11-29)

All runs used PyBoy 2.7.0 and key presses held across frames. RAM writes only set up the starting state: the
party, money, POKeDEX flags, the Hall of Fame count, the rival's Eevee form, the lab's story flags and the player's
spot in front of Oak. Talking, YES/NO, the battle and saving were all key presses.

Tested:

- Before the Hall of Fame (count 0): talking to Oak gives the same text boxes as the clean game, no question, no
  battle, no flag changed.
- After the Hall of Fame, with 151 owned and with 40 owned: Oak's talk is the same as the clean game's, box for box,
  including the full congratulation at 151. Then the question comes. NO ends the talk and all event flags are the same
  as after the clean talk. B also ends it, with no battle.
- A real Hall of Fame entry (reached by warping into the Hall of Fame room): the count went from 0 to 1, the game saved
  itself, and after a reload the patched game asked the question while the clean game, with the same save, did not.
- YES, win: PROF.OAK class, his own name and picture, party TAUROS 66, EXEGGUTOR 67, ARCANINE 68, starter 69,
  GYARADOS 70; prize 6930 each time; Oak's line in the lab after the battle; a second battle and then NO all worked.
  No event flag, the Hall of Fame count, the rival's Eevee form or the lab script changed.
- Party choice: rival JOLTEON gave party 1 (BLASTOISE), FLAREON party 2 (VENUSAUR), VAPOREON party 3 (CHARIZARD).
  The values 0 and 9, which the game never stores, gave party 1.
- YES, lose: black out, money 100000 became 50000, woke up at the last Pokemon Center town. This matches a loss to the
  same trainer outside the lab. Five losses in a row; the game's stack stayed at the same depth every time.
- After a lost Oak battle the screen goes straight to the black-out, with no frame of the lab in between (0 frames, the
  same as a loss outside the lab). An earlier draft of build 5 showed the lab for 26 to 29 frames first; that is fixed.
- The lab's own rule is unchanged at all other times: losing the first rival battle in the lab still does not black you
  out, and a battle lost in the lab without the Oak question also does not. Clean and patched gave the same result.
- Saves: a save made on the patched game after an Oak battle loaded on the clean game with the same party, money, Hall
  of Fame count, place and event flags. A save made on the clean game loaded on the patched game and Oak asked the
  question.
- Everything from build 4 is still there: all build 4 bytes are unchanged except the New York move routine in bank `$0F`
  (one instruction) and the checksum. The existing move tests give the same results as build 4. Lapras gift with a
  free party slot: 30 of 30 odd-DV Lapras had Bite (same as build 4). Lapras gift with a full party, sent to the box:
  48 of 48 odd-DV Lapras had Bite (build 4: 0 of 48). Catching with a full party: the boxed Pokemon kept its battle
  moves (10 of 10).
- More checks (re-check of 2026-12-01): talking to Oak from his left side, from his right side (the player was
  placed there; the test found no way to walk onto that tile) and from behind gives the same talk and the question.
  A Pokemon that levels up during the Oak battle learns its move or evolves as usual (Dragonair into DRAGONITE),
  then Oak's line and a later question follow as normal. A save made right after a lost Oak battle holds no new
  flag and loads in the clean game with the same event flags. With the Hall of Fame count at 255 Oak still asks.
- The starter Pikachu following you: the Oak battle won and lost with Pikachu in the party; Pikachu is shown
  behind you before and after the battle and follows you again.

## Build 6 tests (2026-12-01)

Same method as build 5 (PyBoy 2.7.0, key presses; RAM writes only set up the start: party, bag, Hall of Fame count,
place). 293 checks over Red, Blue and Yellow, all passed. Tested:

- Oak's lines: the in-battle line is box for box the clean game's own rating line for 140 to 149 owned, it waits for A
  with the arrow, then the prize text comes. The lab line is box for box the clean Champion's-room congratulation, with
  each starter's name (Red/Blue: all three; Yellow: PIKACHU). It shows once per win: not after walking out and back
  in, not after a loss. None of the old written lines is left in the ROM; the patch adds no new text.
- All build 5 Oak tests again (talk before and after the Hall of Fame, wins, losses, party choice, saves, a real Hall
  of Fame entry): same results as build 5.
- Side grass closed: with the Hall of Fame count at 0 the Route 1 map in memory is byte for byte the clean one when
  entering from Pallet Town, from Viridian City, after a continue and after a battle, and the patch cannot be entered.
- Side grass open: with the count at 1 and at 255 exactly the 6 map blocks of the patch differ, in all those cases,
  after the real Hall of Fame and credits, after a continue inside the patch and after a battle inside it. Every time
  the game drew the Route 1 view the patch was already open (no frame of trees).
- Walls: the patch cannot be left except to the right; the two youngsters never come near it.
- 2000 encounters in the patch per game: all 81 species, all level 100, evenly spread (chi-square), DVs only the two
  spreads (about half each), every battle stat equal to the formula with maximum stat experience (Mewtwo 415 HP),
  the set's four moves with full PP, full HP. 2000 encounters in Route 1's normal grass, patched and clean: the clean
  table and odds, no stat experience. Repel: the patch still gives encounters with a level 100 or 50 lead.
- Catches into the party (8 per game, 3 after Dragon Rage damage) and into the box (6 per game, then withdrawn at a
  Pokemon Center): DVs as in battle, stat experience all maximum, full stats, the set, full PP, POKeDEX owned, HP as in
  battle. After Growl, Screech and paralysis, and after Growl, Screech and a burn: the caught Pokemon still has full
  stats. A Ditto that used Transform and was then caught: Ditto, Transform only, its own DVs, full Ditto stats.
- Unchanged: catches in Route 1's normal grass and gifts to the party and the box get no stat experience; New York
  moves, trainers and the Oak battle as before. Yellow: the following Pikachu walks into the patch, comes back after a
  battle there and follows you out.
- Yellow, Game Boy Printer: choosing PRNT in the POKeDEX (no printer connected) while standing in the patch reloads the
  Route 1 map through the same opener; the patch stays open in every later view and you can walk out. With the Hall
  of Fame count at 0 the same reload leaves the clean trees.
- Every move of the 81 sets is learnable in the ROM's own level-up, start-move and TM/HM data (pre-evolutions included).
- Every byte that changed from build 5 is in the patch's own code areas, the hook sites or the checksum; every new
  byte sits in space that is unused in the clean game; all remaining free space still holds the clean filler.

Not tested:

- A person playing it, real cartridges, flash carts, other emulators, Super Game Boy, the Game Boy Color palettes in
  the Oak battle (screens were checked only as tile data and a few screenshots).
- Beating the real Elite Four before the Oak battle (the Hall of Fame entry was reached by a warp).
- Long battles where Oak uses items or switches.
- Link play and trades.
- The side grass after beating the real Elite Four (the Hall of Fame was reached by a warp), and the old man's
  catching demo in Viridian City (the side-grass code only acts on Route 1).
- Printing to a real Game Boy Printer (only the no-printer path was run).

## Build 7 tests (2026-12-01)

Same method (PyBoy, key presses; RAM writes only set up the start). The whole suite: 909 checks, all passed (131 parallel test jobs plus 5 scripts, all exit 0). The post-game area checks
(616 of them: 573 from the 39 emulator runs of test_areas.py and 43 build checks of areas_check.py) were, for Red, Blue and Yellow:

- Build checks on all opened areas together: every changed block's old value equals the map data; no natively
  reachable square is lost or redrawn; no new walk-off; every new square has a way back; nothing becomes reachable
  earlier without Cut or Surf; every encounter rectangle holds no natively reachable grass or water; no connection
  strip square changes passability next to a reachable square; the ROM tables equal the recipes byte for byte.
- Walking: from every reached opened square, on foot, by bike and with Surf (used from the menu), in every
  direction: no step leaves the studied squares, reaches map $FF or leaves the controls locked; every studied square is
  reached; every crossing into a neighbouring map is crossed back. Cut was used next to every Cut tree on the way.
- Before the Hall of Fame: on every changed map the map in memory, warps (S.S. ANNE B1F: plus the sealed cabin warp),
  toggles, event flags and sprites equal build 6; no opened square can be entered from next to it; with the random
  bytes pinned, encounters on the native grass of every changed map equal build 6 (also after the Hall of Fame).
- 300 encounters in every encounter rectangle: only the 81 sets, level 100, DVs FFFF or FAAA about half each, formula
  stats with maximum stat experience, the set's moves and full PP, evenly spread; 25/256 per step.
- Catches to the party and to the box (full party) in grass and water areas; save and continue inside every area
  (including the cabin and Lance's room), then a step out and Fly out; the Old Rod gives its normal MAGIKARP.
- The S.S. ANNE: the sailor, gambler, dock, boarding, the cabin both ways, leaving the ship onto the dock, for a game
  that saw the departure and one that skipped it, in both orders (Vermilion first, or leaving the ship first); without
  the ticket the sailor refuses; before the Hall of Fame everything is as in build 6; the truck MEW still appears.
- Lance: the MAX ELIXER is found once at (22,1); the chamber is sealed before the Hall of Fame and the ITEMFINDER cannot
  sense it there. Route 13's JR.TRAINER never engages a player in the opened channel. The Fuchsia LAPRAS sprite stays on
  its pond and never blocks its entrance; the youngster never enters.

Not tested: a person playing it, real hardware, the real Elite Four run, link play and trades.

## Build 8 tests (2026-12-01)

Same method (PyBoy, key presses; RAM writes only set up the start). The whole suite: 1463 checks, 1463 pass, 0 fail (180 emulator jobs plus 5 scripts, all exit 0). The regenerating-item checks
(554 checks) were, for Red, Blue and Yellow:

- Build checks read from the ROM: every ball row names the toggle of an item ball on that map holding a one-copy TM, a
  RARE CANDY or a vitamin; the other rows are exactly Giovanni, the thief and the two room balls; the event rows are
  the 17 givers and Route 22 (mask on the two rival flags only); the room balls are where they should be.
- Every listed ball: taken, stays gone on the map, back after leaving and re-entering, taken again; before the Hall
  of Fame it stays gone. Across a map edge and back on Routes 4, 9, 12, 15, 24 and 25.
- After a wild battle on a ball map the taken ball stays gone; after a black-out it is back on the next entry.
- Every giver twice: on entry the TM with the native text, then the usual line and no TM, then after re-entering the
  TM again; Giovanni fades out and is back next time; the thief hides and is back next time; the roof girl for each
  drink; the COPYCAT needs a POKe DOLL and keeps it when she cannot give. Before the Hall of Fame no TM is given again
  and texts and flags equal build 7.
- Full bag (20 items): every giver shows its native no-room line and loses nothing; after making room the next talk
  gives the TM. The roof girl gives the drink back after the Hall of Fame; before it the drink is lost as in build 7.
- Giovanni then Route 22: rival 2 hidden, both rival flags clear, no battle on (29,4) or (29,5).
- Lance's ball: hidden before the Hall of Fame (also on a build 7 save), shown after entering the lobby, taken; a save
  in Lance's room and Continue does not bring it back; the next lobby entry does. The cabin ball likewise per cabin
  entry, also after a save in the cabin and Continue.
- A tour of every map from a late save (all balls taken, all givers done): after the Hall of Fame each map differs
  from build 7 only by its own rows; before it every map's flags equal build 7 except the two new hidden room-ball
  bits, and the sprites equal except the hidden room balls.
- Saves: mid-map after taking a ball (HoF 1 and 255), moved between this build and build 7 both ways, and onto the
  clean game. Yellow: PIKACHU keeps following on a ball map across leaving and re-entering.

Not tested: a person playing it, real hardware, the real Elite Four run, link play and trades, the Yellow surfing
minigame (it does not load a map header, so it cannot run the new code).

## Build 9 tests (2026-12-01)

Same method (PyBoy, key presses; RAM writes only set up the start). The whole suite: 1788 checks, 1788 pass, 0 fail (210 emulator jobs plus 7 scripts, all exit 0). The Glitch City checks
(325 checks) were, for Red, Blue and Yellow:

- Build checks read from the ROM: the glitch list is exactly the game's list, each entry's Pokedex number is its
  real species'; only the two Route 14 rows outside the map carry the glitch mark; Bill's PC event points at the new
  routine and the native routine is unchanged; Route 14's map data and the scenery bank equal the clean game; the
  corrected cry check (every audio bank) and the glitch-Pokemon checker pass every listed entry; no MissingNo.
- Bill's PC: before helping Bill, before the Hall of Fame, without FLY, and from the side: exactly as build 8 (same
  texts, screen and position). With FLY (also on a fainted sixth Pokemon): the native line and YES/NO; NO gives the
  list; YES gives the Cell Separator and lands at (119,119) with view pointer $7777; no event flag changes.
- Walking: a flood with real key presses on foot and by bike reaches exactly the studied squares; Cut, Strength and
  Surf used facing every direction on every square; Surf starts in two places and a surfing flood reaches 56 squares;
  no map change, no map $FF, no locked controls, no map block written; FLY works from land and water.
- 300 encounters: only the list, level 100, DVs FFFF/FAAA about half each, formula stats, the real species' own
  moves with full PP, evenly spread, always a wild battle; $0F/256 per step; only owned species; none when none owned.
- Each entry caught to the party and to the box (full party); the Pokedex flags do not change; the STATS pages, BILL's
  PC deposit and withdraw, the Pokedex page of its species, the Day Care both ways, a STRENGTH field move and a
  battle as lead, all with its cry and no hang; then a real Hall of Fame entry with only glitch Pokemon: every cry
  played, the new record holds them, the earlier record and the other slots are unchanged; the Hall of Fame PC pages
  through both records.
- Leaving: FLY, TELEPORT (back to the last Pokemon Center town), blacking out; save there and Continue, also on build 8
  and on the clean game (same square, FLY works). Yellow: the following PIKACHU comes along.
- The Safari timer trick on Route 14: before the Hall of Fame it lands in the same place on clean, build 8 and build 9,
  and a 400-step walk with pinned random bytes equals build 8; after it the glitch list appears there.
- Every opened grass and water area and native grass on four routes with every species owned: no glitch Pokemon. An
  old-man style glitch index in the grass slots of a normal map still starts the same trainer battle as build 8.

Not tested: a person playing it, real hardware, the real Elite Four run, link play and trades.

## Build 10 fixes and tests (2026-12-01)

Two independent checks (one re-reading every byte, one replaying the game in its own emulator harness) went over builds
7 to 9. Build 10 fixes every game defect they found; each was first reproduced on build 9:

- **Lance's side room could not be reached.** After the Hall of Fame the game clears "beat Lance", so every rematch
  walked the player from the stairs to LANCE and locked the door behind them, past the chamber. Now the walk is skipped
  after the Hall of Fame (the native lock and battle stay); before it, the walk is the same as build 9.
- **Surfing off the map from Vermilion's north-east yard** (into Route 11's or Route 6's corner, then SURF toward the
  map edge) froze the game. Right after a map crossing the screen still shows the previous map for one step, so SURF
  saw water where there is none. Vermilion's top row and east column of the yard are now walled with the blocks the
  yard already uses, so neither corner is reached.
- **Yellow: a step off Route 4's east end** landed out of bounds on Route 3, and in Red and Blue a step there could end
  in a wall square of Cerulean (same screen effect). Cerulean's west column is now walled, so the east end of Route 4 is
  not reached.
- **Route 18's field could not be entered**: its only entrance was the square of a BIRD KEEPER who never moves. A
  second entrance one square below, with the same block, is added.
- **Route 16's pond** lies on Cycling Road, where the game refuses Surf, so it and its encounter row are dropped (the
  owner can still choose to allow Surf there).
- **Fishing in Glitch City** gave the ordinary rod Pokemon. After the Hall of Fame the rods there now get the game's own
  no-catch answer.
- Tools and text: the cry check now computes the sound ID the way the game does (the kept and left-out lists do not
  change), the README's Blue offset for the hidden MAX ELIXER is corrected, and the glitch-name note says that Red and
  Blue's CD shows the TRAINER word.

The whole suite: 1789 checks, 1789 pass, 0 fail (225 emulator jobs plus 7 scripts). New in build 10 (all three games):

- A real crossing test: every map-edge square that is opened or next to a changed block is stepped off the edge with
  key presses; right after each crossing found, a step, SURF and CUT in every direction must leave the player idle on
  a known reachable square of a known map. (On build 9 this finds the Route 11 and Route 6 freezes and the Route 4
  problems; on build 10 it passes.)
- A real walking test: starting only from native squares next to the opened areas, with key presses (and SURF from the
  menu onto opened water), every opened outdoor square is reached.
- Lance: the real warp from AGATHA's room; before the Hall of Fame the walk matches build 9 square for square; after
  it the player keeps control on the stairs, a real-input flood reaches every walkable chamber square, the MAX ELIXER
  and the RARE CANDY ball are picked up there, the door still locks only at (5,11)/(6,11), LANCE still battles, and
  the stairs lead to AGATHA's room and back.
- Glitch City fishing: OLD, GOOD and SUPER ROD at every water-facing square give no battle after the Hall of Fame; with
  the Hall of Fame count at 0 the OLD ROD still gives its level 5 MAGIKARP.
- Old saves: on every one of the 130 squares that builds 7 to 9 opened and build 10 closes, the player can step out or
  FLY away.
- The byte audit now compares build 10 with build 9: the only changed native bytes are the `RodResponse` call, the
  first instruction of `WalkToLance` and Bill's PC hidden-event address; new code sits only in space that was empty in
  build 9 and in the clean game; no new text.

Group counts: oak suite 33, gift suite 9, patch 5, unit 2, audit 19, oak line 23, side grass 202, areas 573, areas static 41, items 554, glitch 328.

Not tested: a person playing it, real hardware, the real Elite Four run (the tests enter LANCE's room through its own
warp), link play and trades.

## Notes

- A legality checker will flag a Pikachu or Raichu that knows Fly, a truck Mew with your own trainer name, and most Pokemon carrying a New York move. Surf on
  Pikachu is accepted only where the checker allows Pokemon Stadium moves.
- Link trades with a clean game work; the clean game treats these Pokemon as ordinary data. Do not trade glitch
  Pokemon from Glitch City to another version or to Gold, Silver or Crystal.
- Not checked: real cartridges, link cable play, Pokemon Stadium.

## Post-game drafts folder

`history/gen1_yellow/postgame-untested/` (at the top of the Compendium) keeps the earlier drafts (build 11 at its top, builds 14, 15 and 16 in their own folders) for
reference. Build 16 there is the build the default patch in this folder was built on; the default has had blocks added since (see the dated sections above).
