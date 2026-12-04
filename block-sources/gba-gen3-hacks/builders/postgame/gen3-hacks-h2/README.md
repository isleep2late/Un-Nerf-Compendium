UNTESTED DRAFT: built and applied only (BUILD GATE). Nothing here was booted, played or emulated.

# H2: Gen 3 FireRed-family hacks, Un-Nerf blocks PIECES, REMATCH, FACILITY255, FACILITYHACKMONS (v1.0.4, round 9)

Hacks (read in place from `/mnt/hdd2/Pokemon_ROM_Hacks_Ready/Plain`, never written, none downloaded): Unbound 2.1.1.1,
Unbound 2.1.1.1 + Z-A Megas 1.2, Radical Red 4.1, Gaia 3.2, Odyssey 4.1, Vega Fairy Edition EX 1.4, Ghost Grey 1.03.
No other FireRed-based hack is on this machine. These blocks stack with lane R8b's LEVEL255 / EVTOTAL add-ons
(`../gen3-hacks-r8b`).

## Switch (UNC source)
`build.sh` has one line per block, all on by default: `BLOCKS+=(PIECES)`, `(REMATCH)`, `(FACILITY255)`,
`(FACILITYHACKMONS)`. Comment a line out to drop that block. With no blocks the build is the plain hack byte for byte.
REMATCH settings (ladder 100,100,150,200,250,255 then 255; 8 teams per leader; AI flags; prompt text) sit at the top
of `tools/h2.py`.

## How things are found (in each hack, never by retail address alone)
- Maps: the hack's map table (Unbound stores its group pointers XOR a key; read from its own replacement of
  `Overworld_GetMapHeaderByGroupAndId`), every object/coord/sign/map script, a script walker with the FireRed command
  lengths (from pokefirered `event.inc`) plus CFRU trainerbattle types 10-16; reachability from the start map, warps,
  connections, script warps and every heal location.
- Rosters (`tools/rosters_h2.py` -> `build/rosters.json`): Gym Leaders = talk scripts that give a badge
  (`setflag 0x820-0x827`) after a trainerbattle (Unbound: its difficulty native picks trainer 719+3k..721+3k);
  Elite Four / Champion = Elite Four / Champion class trainerbattles in the league rooms; theme type = the hack's own
  party species types. The shared generator (`../../rematch/rematch_teams.py`, imported unchanged) runs per hack with
  a new rosters entry (`tools/gen_teams.py` -> `out/teams/<hack>.json`).
- Functions are called at their retail addresses only where the hack keeps the retail entry bytes or rewrote the entry
  as a jump (CFRU); hooks need the retail prologue in the hack (checked). New code only in 0xFF space free in the plain
  hack, its Un-Nerf build and R8b's all-blocks ROM, with no ROM word pointing into it (`tools/prof.py`).

## Blocks
- **PIECES**: battled legendaries come back after the Champion: `ClearTempFieldEventData` is wrapped; after game clear
  (FLAG_SYS_GAME_CLEAR 0x82C) it clears the hide flag of every reachable object whose talk script starts a legendary
  battle (special StartLegendaryBattle or setwildbattle of a legendary). Plus the retail FireRed choice events (all
  starters, both Mt. Moon fossils, both revived, both Hitmons; `../gen3-choices`) where the hack runs those retail
  scripts unchanged on a reachable map.
- **REMATCH**: after game clear, talking to a Gym Leader (wrapper at the start of the leader's talk script) or meeting
  an Elite Four member / the Champion (wrapper at the trainerbattle; the League goes on as won) asks "Up for a rematch
  against my hacked team?". Yes: the team is built right after the hack's own party builder (hook in
  `CB2_InitBattleInternal` at 0x0800FF98, where both the retail and the CFRU builder return), one of 8 generated teams at
  the ladder level (above 100 only with LEVEL255), IVs 31 / EVs 255; AI flags of the leader plus 0x12F. A win adds the
  leader's TM again with the game's own giveitem (bag full: the game's own message). Counters 3 bits per leader in free
  saved vars.
- **FACILITY255 / FACILITYHACKMONS**: Radical Red and Ghost Grey keep the reachable Trainer Tower (retail code): level
  rule 255 / per-trainer pool teams, as lane D3. Unbound (and + Z-A): CFRU Battle Frontier (Battle Tower, Battle Sands,
  Battle Circus), solo only: re-level to 255 through the game's own CreateMon / replace with pool sets, hooks at
  0x0800FFA0 / 0x0800FFBC. Gaia, Odyssey, Vega: no reachable facility (said per hack in addons.json).

## Outputs (`out/hacks/<hack>/`)
`addons/<hack>.<BLOCK>.ips` (stackable) and `.bps` (plain hack only), `addons/addons.json` (lists R8b's add-ons too),
`<hack>.allblocks-h2+r8b.ips`, the all-blocks ROM, `sites.json`, `caps-signatures.json`, `gate.json`.
Merged: `out/hacks/caps-signatures.json` (60 rows), `out/hacks/addons-index.json`, `out/SHA1SUMS`.

## Gate (`gate.sh` through slot2; `gate.out` sha1 74745c20)
575 checks, 0 failed: H2 pre-images also hold in the Un-Nerf build; every block pair (H2 and R8b) writes disjoint
bytes; no blocks = plain hack; each single, every pair in both orders and the full set in two orders, on a copy of the
plain hack and of its Un-Nerf build, equal the direct build; size and header kept; the all-blocks IPS rebuilds the
full ROM.
