# Legends: Arceus (1.1.1, title 01001F5010DFA000, main build id AEE8F150DDA1B5A838806E1A5EA6827AD9F3C51E)

**UNTESTED: built and gate-checked on gyarados (every patch re-applied to a copy of the clean 1.1.1 files); nothing here has been booted in an emulator or on a Switch.**

## The unified default: `unified/01001F5010DFA000/`

- `exefs/is2l-unc.pchtxt` (emulators) and `ips/AEE8F150DDA1B5A838806E1A5EA6827AD9F3C51E.ips` (Atmosphere `exefs_patches`, IPS32): the code blocks.
- `exefs/subsdk9`: the FACILITYHACKMONS LIVE module.
- RomFS: every changed RomFS file is a BPS against the clean 1.1.1 file, inside the recipe `switch-recipes/unify-20261209/is2l-legends-arceus-1.1.1-unify-20261209.recipe.zip` (`is2l-delta/deltas.json` lists target, source SHA-1 and result SHA-1). The 2026-12-08 recipe (`switch-recipes/unify-20261208/`) is kept.
- `MANIFEST.json`: blocks, SHA-1s, and under `trainers` the team written into each trainer file.

Build: `block-sources/switch/builders/postgame/switch-gen89/pla-unify/build.sh <new out folder>` (one `BLOCKS+=` line per block; comment a line out to leave a block out), check with `verify.py`.

## Blocks

| Block | What it does | Where |
|---|---|---|
| B3 | Both other lab starters, legendaries back after the story, Dialga/Palkia/Arceus after a won rematch, Regigigas once per visit | RomFS (scripts, triggers, field archive) |
| LEVEL255 | Maximum level 255 | ExeFS |
| EFFORT (new 2026-12-09) | Effort levels: every Grit item (Dust, Gravel, Pebble, Rock) raises any stat that is below 10 by one level. Retail only lets Dust work below 3, Gravel 3-5, Pebble 6-8 and Rock at 9. The level 10 maximum is retail (PKHeX checks 0-10). Patched: the "can this Grit be used" check, the per-stat apply and the stat-picker mask (13 rows) | ExeFS, source `pla-v106/effort/effort.py` |
| FACILITY255 | Eternal Battle Reverie foes at Lv 255 (needs LEVEL255) | RomFS `poke_event_encount.bin` |
| FACILITYHACKMONS | Reverie foes are MultiBot Hackmons teams (POOL in RomFS, LIVE module in ExeFS) | RomFS + ExeFS |
| TEAMS (new 2026-12-09, needs LEVEL255) | The trainer-team equivalent of GYMTEAMS: every story and character trainer battle (`trdata_trainerNN_*`, 59 files: Volo, the wardens' and clan battles, the rival, the Galaxy members) gets a full six-Pokemon MultiBot Hackmons team at Lv 255. Noble battles are not trainer battles and stay retail. The 242 one-Pokemon `single_*` battles and the Volo/Giratina file stay retail | RomFS `bin/trainer/`, source `pla-v106/teams/teams.py` |
| REMATCH (new 2026-12-09, needs LEVEL255) | The game's own repeatable ladders (`trainer01/02/03_11`-`_20`, the post-game `trainer30`-`38` `_01`-`_05`, 75 files) get six-Pokemon MultiBot Hackmons teams with the ladder 100 / 150 / 200 / 250 / 255 (then 255) by step | RomFS `bin/trainer/` |
| RANKFILTER | Optional, off, not in the recipe: every Reverie challenge regardless of rank | RomFS optional BPS |

Teams come from `pla-v106/teams/pool64.json` (the 64 MultiBot Hackmons teams built for the Reverie, Legends: Arceus species and moves only, effort level 10 on every stat). Trainer files are rebuilt with `pla-v106/tools/latr` (pkNX `TrainerData` FlatBuffers schema; every file re-read after writing); they are content-equal to retail except the team, not byte-equal.

## Open (needs a run on the game)
- That six-Pokemon teams load in battles whose retail team is smaller.
- That the Grit menu shows every Grit item as usable for a stat below 10.
