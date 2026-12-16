# Gen 2 - Pokemon Crystal: Battle Tower rules removed and auto-level, Pikachu Surf and Fly, New York moves

## 2026-12-16: TMs never run out (emulator check below)

Teaching a TM no longer uses it up (`engine/items/tmhm.asm`: the ConsumeTM call is gone), and the 50 TMs carry the can't-toss attribute HMs have, so Toss and the mart's Sell refuse them. Three code bytes and 50 attribute bytes change; no address moves. Checked 2026-12-16 in PyBoy on every ROM of this folder: TM01 taught twice, count still 1 (the earlier build ends at 0). Toss and Sell were not run.
**UNTESTED BETA (build 4, 2026-11-23; no person has played a patched game yet).**

## 2026-12-08: one unified default patch (untested)

The default patch is now the only patch for this game. On top of everything it already held (take every choice,
trade with yourself, catch every Pokemon, the post-game, the event delivery man, the GS Ball) it now builds in:

- LEVEL255: levels go past 100 up to 255; experience follows each growth curve.
- REMATCH (LIVE): after the Elite Four every Gym Leader, the Elite Four, the Champion and Red offer a rematch with a
  team generated in the game. The level follows the leader's won rematches: 100, 100, 150, 200, 250, 255, then 255.
  Talking to a leader after the Elite Four opens the rematch offer first. Saying no runs the leader's own script
  (the post-game TM again); after a won rematch the reward item comes first and then the leader's own script runs
  too (g2verify checks both paths for Falkner and Jasmine).
- GYMTEAMS: the first battle with every Gym Leader, Elite Four member, the Champion and Red uses a type-themed
  hackmons team (MultiBot team builder, `block-sources/shared/gymteams/data/<game>/gym.json`), six Pokemon at level
  255 (100 if LEVEL255 is out) with item and four moves. The team is filled in by the REMATCH ReadTrainer hook from a
  table in the REMATCH bank; link battles and Battle Tower battles are left alone.
- FACILITY255 (room mode) and FACILITYHACKMONS (LIVE): in the Battle Tower your party is still set to the room's
  level, and the opponents are generated hackmons teams at the room's level.
- Gen 2 has no 510 EV total, so EVTOTAL does not apply.

Each block is one `DEF` line in `includes.asm` (`UNC_LEVEL255`, `UNC_REMATCH`, `UNC_REMATCH_LIVE`, `UNC_GYMTEAMS`,
`UNC_FACILITY255`, `UNC_FACILITY255_ROOM`, `UNC_FACILITYHACKMONS`, `UNC_FACILITYHACKMONS_LIVE`). With those lines
commented out the build is the previous default byte for byte. `block-sources/unified-g123/build.sh <out>` rebuilds
every Gen 1 and Gen 2 tree on the build PC (it reads the pret clones, rgbds 0.6.1 and the Gold/Silver livegen tables from local paths named at its top; the tables are not in the Compendium). The old post-game builds, caps and add-ons moved to `history/` (not in the catalog). The SHA-1 of every patch file, with its clean input and its result, is in `SHA1SUMS-unc-default.txt` at the top of the Compendium. Output hashes in the older sections below are the builds of their dates.


## 2026-12-08 update: the post-game is part of the default (untested)

After the Elite Four: TMs, vitamins and gifts come back on each map entry (the 80 rows of `postgame-untested`, phone gifts not included),
Lugia, Ho-Oh, the Vermilion Snorlax, the Red Gyarados and the Tin Tower Suicune come back, Raikou and Entei are
re-created when caught or defeated, Falkner, the Route 31 man and Jasmine give their TMs again, and the GS Ball repeats. This is the `variant-default` post-game tree merged into the take-all overlay
(`block-sources/gb-gen2/*/overlay`); every post-game change is inside `IF DEF(UNC_POSTGAME)`. Comment out
`DEF UNC_POSTGAME EQU 1` in `includes.asm` to leave it out: that build gives the previous default (2a25a1d6... / 12ffce88...) byte
for byte, which was checked.

| Game | Output SHA-1 |
|---|---|
| Crystal | `c102e9bbf0d3060fccde6cc6aecb084b1529de62` |
| Crystal 1.1 | `f26558c47e2055be56d42292ac88208635994e57` |

Checked (mGBA core): on Crystal and Gold, three item flags set before the Elite Four stay set on entering their map,
and are cleared on entering it after EVENT_BEAT_ELITE_FOUR (the build without the post-game leaves them set); the
Pokemon Center delivery proof passes every check on Crystal, Gold and Silver; the patches re-apply to the clean dumps.
Not checked: playing it, the legendaries, the roamers, the TM givers.

## 2026-12-08 update: Pokemon Center event delivery is part of the default (untested)

A delivery man (scientist) stands in every Pokemon Center 1F (22 maps). Each talk gives one random Pokemon Center New York event Pokemon this save has not received: 17 Pokemon and 117 eggs. A full party gets nothing and nothing is recorded.
This was the separate PCEVENTS layer of branch `local/20261208-takeall-delivery` (commit df59a7f41); it is now built
into the default patch. To leave it out, comment out `DEF UNC_PCEVENTS EQU 1` in `includes.asm` and rebuild: that build gives the previous default
(Crystal `2fce923c...`, Crystal 1.1 `1e87ee4e...`) byte for byte, which was checked.

| Game | Output SHA-1 |
|---|---|
| Crystal | `2a25a1d694c887528f751d8a49da765f8e59c0c5` |
| Crystal 1.1 | `12ffce8837e9554e9062797335d25beb3966df63` |

Checked: rgbds 1.0.3 builds of the block-source overlay with the switch on give these outputs, the same ROMs as the
delivery layer; every IPS and BPS here re-applies to its clean input and gives them. Not checked: playing it.

## 2026-12-08 update: the GS Ball event after the Elite Four (untested, owner waived testing)

The default Crystal 1.0 and 1.1 patches now carry the GS Ball gate (`UnNerfGSBallGate`, until now only in the
`all_optin` and `elm_everstone` variants). Once you have beaten the Elite Four, walking into the Goldenrod Pokemon
Center brings the receptionist with the GS BALL, as on the 3DS Virtual Console; give it to Kurt in Azalea Town, then
put it in the Ilex Forest shrine and CELEBI appears. The rest of the chain is the cartridge's own script, so the GS
BALL is given once. Before the Elite Four nothing changes.

| Game | Output SHA-1 | Output CRC32 |
|---|---|---|
| Crystal 1.0 | `2fce923c582468343f3ab7c778cec043f9e29032` | `55B8F68B` |
| Crystal 1.1 | `1e87ee4e80a1c1b55b9409bbaff66e93bf4218bc` | `DCAE4022` |

Checked: the block-source tree without the gate rebuilds the previous outputs byte for byte; with it, 36 (1.0) and 37
(1.1) bytes change: the gate routine, the call in `BattleTowerAction_GSBall`, and the header and Pokemon Stadium 2
checksums. Each patch applies to its clean input and gives the output above. Not checked: playing it.

## 2026-12-08 update: catch the Gold and Silver Pokemon Crystal lacks (untested, owner waived testing)

The default Crystal 1.0 and 1.1 patches now put the Pokemon that Gold or Silver has in the wild and Crystal has nowhere
(Mareep, Flaaffy, Girafarig, Mankey, Primeape, Vulpix) in the wild on the maps where Gold or Silver has them, in the
same times of day and at the Gold or Silver level. Ampharos, Primeape and Ninetales also come from evolving them. Only
wild encounter tables change; each Pokemon takes one slot from a Pokemon that is still found in the same time of day on
that map, except Mareep on Route 42 in the morning and day (marked *): it takes a Spearow slot, and Spearow is then no
longer on Route 42 but is still on many other routes. Crystal records where and at what level a Pokemon was caught but
not the game, so a caught Pokemon looks like one caught in Crystal on that map. The Pokemon that only come from a Gen 1
game are unchanged; Celebi comes from the GS Ball event, which the default patches now open (below).

The edited tables are in `block-sources/gb-gen2/crystal/pokecrystal/overlay/data/wild/`, written by
`block-sources/gb-gen2/tools/gen2_catch_all.py c <pokegold tree> <pokecrystal tree> <out>` from the pret tables.

| Map | Pokemon (level) and the slot it takes |
|---|---|
| Route 32 | morn Mareep Lv 6 for one Hoppip; day Mareep Lv 6 for one Hoppip; nite Mareep Lv 6 for one Gastly |
| Route 42 | morn Flaaffy Lv 15 for one Fearow; morn Mankey Lv 15 for one Fearow; morn Mareep Lv 13 for one Spearow*; day Flaaffy Lv 15 for one Fearow; day Mankey Lv 15 for one Fearow; day Mareep Lv 13 for one Spearow*; nite Flaaffy Lv 15 for one Golbat; nite Mankey Lv 15 for one Golbat; nite Mareep Lv 13 for one Golbat |
| Route 43 | morn Flaaffy Lv 15 for one Furret; morn Girafarig Lv 15 for one Furret; morn Mareep Lv 15 for one Furret; day Flaaffy Lv 15 for one Furret; day Girafarig Lv 15 for one Furret; day Mareep Lv 15 for one Furret; nite Flaaffy Lv 15 for one Venonat; nite Girafarig Lv 15 for one Raticate; nite Mareep Lv 15 for one Raticate |
| Route 36 | morn Vulpix Lv 13 for one Pidgey; day Vulpix Lv 13 for one Pidgey; nite Vulpix Lv 13 for one Hoothoot |
| Route 37 | morn Vulpix Lv 14 for one Growlithe; day Vulpix Lv 14 for one Growlithe; nite Vulpix Lv 14 for one Stantler |
| Route 9 | morn Mankey Lv 13 for one Fearow; morn Primeape Lv 15 for one Marowak; day Mankey Lv 13 for one Fearow; day Primeape Lv 15 for one Marowak; nite Mankey Lv 13 for one Raticate; nite Primeape Lv 15 for one Raticate |
| Route 7 | morn Vulpix Lv 18 for one Abra; day Vulpix Lv 18 for one Abra; nite Vulpix Lv 18 for one Abra |
| Route 8 | morn Vulpix Lv 18 for one Kadabra; day Vulpix Lv 18 for one Kadabra; nite Vulpix Lv 18 for one Kadabra |

| Game | Output SHA-1 | Output CRC32 |
|---|---|---|
| Crystal 1.0 | `3d2336a97e483a59f28db87e277ef83062486b1b` | `BD6C1AA6` |
| Crystal 1.1 | `023fa31bb585705cd81c6ad1ba6253b6755b144f` | `9B2957BD` |

Checked: the ROM assembles and links, each patch applies to its clean input and gives the output above, and only the
wild tables (bank 10), the header checksum and the Stadium checksums at the end of the ROM differ from the take-all
build below. Not checked: playing it.

## 2026-12-08 update: take-all and trading with yourself (untested, owner waived testing)

The default patches here are now rebuilt from `block-sources/gb-gen2/crystal/pokecrystal/overlay/` (LEVEL255,
REMATCH and the facility blocks left out) on the pret commit in its `UPSTREAM.txt`. They still contain everything
below, plus:

- **Every Elm's lab starter ball can be taken.** After your first pick the other two balls ask Elm's own question for that Pokemon (for example "TOTODILE, the water POKeMON?"; seen in an emulator 2026-12-09 on Crystal 1.0 and 1.1, all three taken). A full
  party sends the Pokemon to the PC box; a full box refuses and the ball stays.
- **Bill's EEVEE can be taken 5 times** (Goldenrod, Bill's family house), with the same party/box rule.
- **Trading with yourself.** Talk to the trade receptionist upstairs in any Pokemon Center. With a link cable and a
  second game it works as before. When no friend answers she asks "Trade by yourself?": pick a Pokemon, the normal
  trade animation plays, the same Pokemon comes back, and trade evolutions happen (KADABRA, MACHOKE, GRAVELER, HAUNTER,
  and ONIX, SCYTHER, SEADRA, POLIWHIRL, SLOWPOKE, PORYGON holding their item). Nothing else changes in the party. EGGS
  cannot be traded this way.
- **ODD EGG, all 7 kinds.** The Day-Care man (Route 34) gives the ODD EGG as before; talk to him again and he offers
  another, one PICHU, CLEFFA, IGGLYBUFF, SMOOCHUM, MAGBY, ELEKID and TYROGUE egg in that order, each with the game's own
  shiny chance for that species. Saying no gives the normal Day-Care talk. The egg needs a free party slot (a full
  party refuses and the offer stays; it does not go to the box).

| Game | Output SHA-1 | Output CRC32 |
|---|---|---|
| Crystal 1.0 | `40b1ed02e8153d743ac1c565c167844fbbf37104` | `62EB7D5A` |
| Crystal 1.1 | `283aa7d8cec34d84a7abd1e62bdd6de06bb54908` | `5CABA860` |

Checked: each patch applies to its clean input and gives the output above; the ROM assembles and links, and every
byte of the earlier build 4 patch is still in it (only the header checksums differ). Not checked: playing it. The
sizes, hashes and offsets further down describe build 4, except the tables in "Files" and "Input (exact), how to apply, output", which are the current patches. The `history/gen2_crystal/postgame-untested/` patches and the add-ons are unchanged
and are still built over build 4.


Status: **not yet played by a person**. These patches were built from the pret disassembly (pret/pokecrystal): the unmodified build
reproduces the clean dump byte for byte, the changes were made in the source, and the patch is the difference between
the two builds. What was checked: every patch re-applies to its stated input and gives the stated output byte for
byte; no existing code or data moved (new code sits in unused space at the end of a bank); the RAM and save layout are
identical to the clean game. An automated tester then played Gold and Crystal 1.0 in an emulator by key presses (Silver and Crystal 1.1 were only booted): saves both ways, Surf and Fly, the New York moves on wild Pokemon and hatched eggs, and in Crystal Battle Tower runs with legendaries, levelled to the room and restored after a win, a loss and quitting. Not played: link play. Keep a backup of your save before you try them, and please report what misbehaves.

- **Battle Tower, ban list removed**: Mewtwo, Mew, Lugia, Ho-Oh and Celebi may enter every room. (The clean game
  refuses the five in the level 10 to 60 rooms.)
- **Battle Tower, Species Clause and Item Clause removed**: two or three of the same Pokemon, or the same held item
  twice, are allowed.
- **Battle Tower, auto-level**: the level limit is gone, and for each battle your three Pokemon are set to the level
  of the room you chose (10 to 100) with their stats recalculated, up or down. The clean game already reloads your
  party from the save file after every Tower battle, so your Pokemon are back at their real levels afterwards and
  the changed levels are never saved. You no longer need Pokemon at exactly the room's level.
- Still as in the clean game: exactly three Pokemon, no eggs, and the rooms above level 40 appear after the Hall of
  Fame.
- **Pikachu and Raichu can learn Surf and Fly** from HM03 and HM02 (two bits in each one's TM/HM compatibility data).
  The clean game already shows the surfing Pikachu sprite when a Pikachu uses Surf.
- **Pokemon Center New York moves**: wild Pokemon and hatching eggs of the listed species have a 1 in 2 chance of
  knowing one of the moves that were only given out at the Pokemon Center New York (table below).

## Files

| File | For | What |
|---|---|---|
| `Crystal_UnNerf.ips` | Crystal 1.0 | everything above, IPS (154826 bytes, 1627 records) |
| `bps/Crystal_UnNerf.bps` | Crystal 1.0 | the same change as a BPS (checks the input CRC32) |
| `Crystal11_UnNerf.ips` | Crystal 1.1 | everything above, IPS (154827 bytes, 1627 records) |
| `bps/Crystal11_UnNerf.bps` | Crystal 1.1 | the same change as a BPS (checks the input CRC32) |

## Input (exact), how to apply, output

| Game | Clean input (No-Intro) | Input SHA-1 | Input CRC32 | Output SHA-1 | Output CRC32 |
|---|---|---|---|---|---|
| Crystal 1.0 | `Pokemon - Crystal Version (USA, Europe).gbc` | `f4cd194bdee0d04ca4eac29e09b8e4e9d818c133` | `ee6f5188` | `85956bf83125056e98ae37d451b9eb44f50559ec` | `90708e7b` |
| Crystal 1.1 | `Pokemon - Crystal Version (USA, Europe) (Rev 1).gbc` | `f2f52230b536214ef7c9924f483392993e226cfb` | `3358e30a` | `63b7a1f0ae3e5449d9b90ee59e63cc915327ed15` | `eeaaa6a5` |

Check your dump's SHA-1 first; other regions and revisions are not supported. The IPS files do not check the input; the
BPS files refuse a wrong input. Apply with Floating IPS, Lunar IPS, Rom Patcher JS or any IPS/BPS tool. The result must
have the output SHA-1 above. The ROM size is unchanged; the header checksums are already correct in the output.

Saves are compatible both ways with the clean game: nothing in the save file or in RAM was added or moved. 

## What each change does (ROM offsets; 1.0 = 1.1 unless both are given)

| Feature | Offset | Size | Where (pokecrystal) |
|---|---|---|---|
| Ban list | `0x119DD9` | 1 byte, `30` -> `18` | `BattleTower_UbersCheck`: the check is skipped for every room |
| Species Clause | `0x8B2E2` | 3 bytes | `CheckBTRule_PartySpeciesAreUnique` returns "fine" at once |
| Item Clause | `0x8B32A` | 3 bytes | `CheckBTRule_PartyItemsAreUnique` returns "fine" at once |
| Level limit | `0x118A28` | 3 bytes | the level picker no longer calls `BattleTower_LevelCheck` |
| Auto-level | `0x170263` | 6 bytes | `RunBattleTowerTrainer`: a call to an empty mobile stub becomes a call to the new routine |
| Auto-level | 1.0 `0x17367F` / 1.1 `0x17368C` (about 80 bytes) | new | free space at the end of bank `$5C`: sets the level and recalculates the stats of each party Pokemon |
| Surf and Fly | `0x51742`, `0x51762` | 1 byte each | TM/HM bits of Pikachu and Raichu in `BaseData` |
| New York moves | `0x3EAC0` | 5 bytes | `LoadEnemyMon.WildMoves`: the wild move fill goes through the new routine |
| New York moves | `0x3FE86` (about 320 bytes) | new | free space at the end of bank `$0F`: routine and table |
| New York moves | `0x17003` | 5 bytes | `HatchEggs`: the stat calculation goes through the new routine |
| New York moves | `0x174BA` (about 43 bytes) | new | free space at the end of bank 5: the hatch routine |
| Checksums | `0x14E`, `0x1FFDFE` to `0x1FFFFF` (about 14 bytes) | | header checksum and the Pokemon Stadium 2 checksums the build tool writes |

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
- The Battle Tower was never meant to see three of the same Pokemon or a level 5 Pokemon raised to level 100; a full
  seven-battle run with such a team has not been played yet.

## Untested post-game draft (2026-12-01)

`history/gen2_crystal/postgame-untested/` (at the top of the Compendium) holds an **UNTESTED DRAFT**, written and built but never played. Post-game for Crystal 1.0 and 1.1 (on top of build 4, from the clean dump): TMs, vitamins and gifts come back, Lugia/Ho-Oh and the roaming beasts come back, the GS Ball chain repeats, Tin Tower Suicune. Nothing above in this README changes. Read `history/gen2_crystal/postgame-untested/README.md` first and keep a backup of your save.
