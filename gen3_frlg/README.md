# Gen 3 - Pokemon FireRed / LeafGreen

## 2026-12-16: TMs never run out (emulator check below)

A last in-place step (`../block-sources/gba-gen3/builders/infinite-tms/g3_infinite_tms.py <in.gba> <out.gba> <sites>`) turns the "is this a TM" branch before every RemoveBagItem call of the teach code into an always-taken branch (Emerald, Ruby and Sapphire 1 site, FireRed and LeafGreen 3), and sets the importance byte of the 50 TM items to 1 as HMs have, so they cannot be tossed or given to hold. Selling is decided by the price in Gen 3, so a TM can still be sold. The tool finds the sites by pattern and refuses a ROM where the count differs. Nothing moves. Checked 2026-12-16 on an mGBA core, on every ROM of this folder: one TM10 set to a count of 1 was taught through the game's menus to two party members, both learned Hidden Power and the count stayed 1; the earlier build ends at 0 after the first teach. Nobody has played it through.

## 2026-12-08: one unified default patch (untested)

The default patch is now the only patch for this game: `1_FireRed_UnNerf.ips` / `1_LeafGreen_UnNerf.ips` (IPS from the clean dump) and its `bps/` form. On top of
everything it already held (take every choice, trade with yourself, catch every Pokemon, the post-game, the event
delivery) it now builds in:

- LEVEL255: levels go past 100 up to 255 (experience table with 256 levels per curve).
- EVTOTAL: the 510 EV total is raised to 1536, so every stat can reach 255 EVs.
- REMATCH (LIVE): after the Champion every Gym Leader, the Elite Four and the Champion offer a rematch with a team
  generated in the game. The level follows the leader's won rematches: 100, 100, 150, 200, 250, 255, then 255.
- FACILITY255 and FACILITYHACKMONS (LIVE): the battle facility runs at level 255 with generated hackmons opponents.
- GYMTEAMS: the first battle with every Gym Leader, Elite Four member and the Champion uses a type-themed hackmons
  team (MultiBot team builder, `block-sources/shared/gymteams/data/<game>/gym.json`), six Pokemon at level 255 with
  item, four moves and IVs 31, written into `gTrainers` by `block-sources/shared/gymteams/apply.py`.

Build: `q7.py` from `block-sources/gba-gen3/builders/postgame/gen3-live-k4-l2` with
`--blocks "LEVEL255 EVTOTAL REMATCH FACILITY255 FACILITYHACKMONS"` over the previous default, then `apply.py <game>`.
Each block is one word in `--blocks`; with none of them and without `apply.py` the result is the previous default
byte for byte. The live-safe and step IPS (`2_*_live.ips`) no longer match the default and moved to `history/` with the old
post-game builds, caps and add-ons (not in the catalog).

The dated sections below are earlier steps of these patches: an output SHA-1 named in one of them is the output of that step, not of the patch published now (that one is in `SHA1SUMS-unc-default.txt`).



`1_FireRed_UnNerf.ips` and `1_LeafGreen_UnNerf.ips` (and their `bps/` forms; the older `2_*_live.ips` are in `history/gen3_frlg/`) are untested Un-Nerf patches for rev 0. FireRed hacks are in `../hacks/gen3_frlg/`.


## 2026-12-08 update: post-game and Pokemon Center events in the default (untested)

- **After the Champion, the post-game draft is part of the default.** The 79 item and TM flags (Giovanni and the
  Silph president's Master Ball included), Mewtwo, the birds, Lugia, Ho-Oh, Deoxys, the Snorlax, the Electrodes and
  the roamer come back (details in `history/gen3_frlg/postgame-untested/README.md`; Trainer Tower's unused floors too).
- **The Mystery Gift man** first gives the MYSTIC and AURORA TICKET (the earlier default), then on every further talk
  moves Altering Cave to its next native set. The Surf Pichu egg is left out: PKHeX reports it as illegal.
- **A delivery man in every Pokemon Center 1F** gives one random real event Pokemon the save has not had yet (67).

| Game | Output SHA-1 |
|---|---|
| FireRed | `e5f12bf44a4cf703e3269c2384e841d0eb5a133e` |
| LeafGreen | `6ac3b31db288be6047c2c7baad7ce8b7d7e5ca2e` |

Rebuild: `block-sources/gba-gen3/builders/default/build_default.sh <game> <previous default output> <clean dump> <out> <work>`.
It runs two lines, each of which can be commented out to leave that part out: the PC events layer
(`builders/pcevents`) and the post-game layer (`builders/default/postgame_layer.py`, which applies `history/gen3_frlg/postgame-untested/<game>_Postgame_over_UnNerf.ips` and joins its
Mystery Gift man to the ticket man). The previous default output is the one named in the update below this one.

Checked (mGBA core, scripts injected into a save): the delivery man proof passes every check on each game, every
delivered Pokemon passes PKHeX; the Mystery Gift man gives the tickets on the first talk and moves Altering Cave on
the next ones (Emerald, FireRed, LeafGreen); the patches re-apply to the clean dumps. Not checked: playing it, the
regeneration and legendaries on this build, the Ruby/Sapphire Hall of Fame ticket. Previous default output: ba92a4a0... / 90f68422....

## Untested post-game draft

`history/gen3_frlg/postgame-untested/` holds an **UNTESTED DRAFT (2026-12-01)**: the Un-Nerf in-place features plus post-game
regeneration (TMs, vitamins, legendaries, statics, the roamer), the Mystery Gift man handing out the native event
tickets, and the unused Trainer Tower floors, for FireRed and LeafGreen rev 0. Built, never played; it boots on the mGBA core and its regeneration fires after the Champion (2026-12-08). Read
`history/gen3_frlg/postgame-untested/README.md` first and keep a backup of your save.

## Take-all choices and trading with yourself (2026-12-08, untested)

`1_FireRed_UnNerf.ips`, `1_LeafGreen_UnNerf.ips` and `bps/` now also carry: all three starters in Oak's lab (the rival still takes his; the other balls stay), both Mt. Moon fossils (Miguel's stays; the Cinnabar Lab revives both), both Fighting Dojo balls, and the Celadon Condominiums EEVEE 5 times, one for each Gen 3 evolution (counter in VAR 0x407A). The `2_*_live.ips` files (now in `history/gen3_frlg/`) are unchanged.

| Game | Output SHA-1 | Output CRC32 |
|---|---|---|
| FireRed | `25b57c71311524779961d976d6e0a9ce56f881dc` | `49855BCB` |
| LeafGreen | `5ce1affb4d9beed3187b6fb0dd2dfee69f88c478` | `8D5D5273` |

Every one-of-N choice can be taken in full: the gift is added, never swapped (a full party sends a Pokemon to the PC box; a full box or a full bag pocket refuses and the offer stays).

Trading with yourself: at the Cable Club trade counter, if no other game answers (press B while it waits), the receptionist asks whether to trade with yourself. Pick a Pokemon; the same Pokemon comes back through the in-game trade scene, so a trade evolution (Kadabra, Machoke, Graveler, Haunter, and the held-item ones such as Onix with METAL COAT or Clamperl with a DEEPSEA item) happens. Its friendship becomes 70, as after any trade. A Pokemon holding MAIL is refused. A real link partner still works as before.

Builder: `block-sources/gba-gen3/builders/takeall/` (`build_unc.py`, `choices.py`, `src/`).

## Catch every Pokemon (2026-12-08, untested)

The default patches (`1_*_UnNerf.ips` and `bps/*_UnNerf.bps`) now also put each version exclusive on the maps where the other version has it, at the other version's levels, in one wild slot whose species is still found elsewhere (no species leaves the wild). It is caught as the other version's Pokemon (met game set by a 12-byte hook at the start of `GenerateWildMon`; met location, ball, PID, IVs and nature are the game's own; Safari Zone catches keep the SAFARI BALL), so PKHeX reads it as a legal wild Pokemon of that game.

| FireRed gains (caught as LeafGreen) | LeafGreen gains (caught as FireRed) |
|---|---|
| SANDSHREW, SANDSLASH | EKANS, ARBOK |
| VULPIX | GROWLITHE |
| BELLSPROUT, WEEPINBELL | ODDISH, GLOOM |
| SLOWPOKE, SLOWBRO | PSYDUCK, GOLDUCK |
| MUK | WEEZING |
| KINGLER | SEADRA |
| STARYU | SHELLDER |
| MAGMAR (Mt. Ember) | ELECTABUZZ (Power Plant) |
| PINSIR (Safari Zone) | SCYTHER (Safari Zone) |
| MARILL | WOOPER |
| MISDREAVUS (Lost Cave) | MURKROW (Lost Cave) |
| SNEASEL (Icefall Cave) | DELIBIRD (Icefall Cave) |
| REMORAID (Five Isle Meadow) | QWILFISH (Five Isle Meadow) |
| MANTINE (Tanoby Ruins, Trainer Tower) | SKARMORY (Sevault Canyon) |

| Game | Output SHA-1 | Output CRC32 |
|---|---|---|
| FireRed | `bb94ff918d7f0d93030f36d3e366a8c4c557d9eb` | `0F59B66D` |
| LeafGreen | `153b01f30a574dde29131633e14b9e404986be53` | `CD50C7D9` |

Checked: each patch applies to its clean dump and gives the output above; the hook was run on the patched ROM code in an ARM emulator for every added species and the Pokemon it made passed PKHeX legality. Not checked: playing it. The `2_*_live.ips` patches (now in `history/gen3_frlg/`) and the add-on rows keyed to the older default output are unchanged.

Builder: `block-sources/gba-gen3/builders/exclusives/`.

## Event islands (2026-12-08, untested)

`1_FireRed_UnNerf.ips`, `1_LeafGreen_UnNerf.ips` and their BPS files now also open Navel Rock and Birth Island. After the Hall of Fame the Mystery Gift man stands upstairs in every Pokemon Center while a ticket is still to give; talk to him and he gives the MYSTIC TICKET (Navel Rock: LUGIA and HO-OH) and the AURORA TICKET (Birth Island: DEOXYS), each once. They are added to the bag, nothing is taken away; if the bag is full he stops and the ticket stays for the next talk. Show them to the SEAGALLOP sailor at Vermilion City's harbor once the Rainbow Pass is yours, as with the real distributions. With a Wonder Card saved he still delivers it once both tickets are given.

The island Pokemon are made by the game's own event code (`CreateEnemyEventMon`), so they carry the fateful-encounter flag as on the real events.

| Game | Output SHA-1 | Output CRC32 |
|---|---|---|
| FireRed | `ba92a4a09bc847a6f719810b58547e75bff78f81` | `B011A033` |
| LeafGreen | `90f68422d39b108c6ef46fa6bca3a560ff5d9fa1` | `1BC891C0` |

Checked: each patch applies to the clean dump and gives that output; the event-Pokemon code of each patched ROM was run in an ARM emulator (8 RNG seeds each for DEOXYS, LUGIA and HO-OH) and PKHeX legality passed all 48. Not checked: playing it.

Builder: `block-sources/gba-gen3/builders/events/` (`events.py`, `src/frlg.s`).
