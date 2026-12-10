# Red and Blue (English): block sources

Family: Game Boy, Gen 1. Blocks: LEVEL255, REMATCH (LIVE), REMATCH_POOL.

These are the editable sources the block builders read, copied from the newest build folder (is2l v1.0.4, LEFT-FINAL 1.2). No game data is here: no ROM bytes, no extracted assets, no tables dumped from a game; see ../../LEFT-OUT.tsv for every file left out and why.

## Turn a block off

The blocks are assembler switches in the decomp tree: `DEF UNC_LEVEL255 EQU 1`, `DEF UNC_REMATCH EQU 1` and `DEF UNC_REMATCH_LIVE EQU 1` (constants.asm, or the file the overlay lists that holds them). Put a `;` in front of a line to leave that block out (`UNC_REMATCH_LIVE` off = the baked POOL teams). `builders/w1live-q15b/gen1/c7tools/c7build.py cfg_<tree>.py` rewrites the same lines for each variant it builds.

## Rebuild

Clone the public decomp named in UPSTREAM.txt at that commit, copy the overlay files over it (and apply any `*.patch` with `git apply`), edit the switches, then `make` with rgbds 0.6.1. The shared generator the LIVE form links is in `shared/generator/livegen-q15`.

The builders are in `../builders/` (paths there mirror the work folders under unc-gbjp/work). The shared team generator is in `../../shared/`. Every build reads the player's own dump; nothing here replaces it.

## Decomp overlay

- `pokered/`: upstream https://github.com/pret/pokered.git at ba9c0568f64ae602fadda577a08c66639f93082a. 144 files staged whole in `pokered/overlay/`, 0 as minimal diffs in `pokered/overlay-patches/`, 0 deleted upstream files listed in `pokered/overlay-deleted/`, 2 left out.

## Builder files that name this game

- `../builders/oak/c7tools/c7build.py`
- `../builders/oak/c7tools/c7build_en.py`
- `../builders/oak/c7tools/cfg_en.py`
- `../builders/w1live-q15b/gen1/c7tools/c7build.py`
- `../builders/w1live-q15b/gen1/c7tools/c7build_en.py`
- `../builders/w1live-q15b/gen1/c7tools/cfg_en.py`

## Where each block is (files that name it most)

- LEVEL255: `pokered/overlay/engine/unc_rematch_core.asm`, `pokered/overlay/engine/unc_level255_balance.asm`, `pokered/overlay/engine/unc_rematch_tree.asm`, `pokered/overlay/engine/unc_rematch_layout.inc`
- REMATCH: `pokered/overlay/engine/unc_rematch_stubs.asm`, `pokered/overlay/engine/unc_rematch_core.asm`, `pokered/overlay/data/maps/unnerf_switches.asm`, `pokered/overlay/engine/unc_rematch_tree.asm`

## PC_EVENTS (v1.0.5, untested beta)

A delivery man (scientist sprite, tile 12,4) stands in each of the 11 Pokemon Centers. Each talk gives one random real event Pokemon the save has not had yet, from UE-1's confirmed International Gen 1 list: the 13 tour Mews whose OT PKHeX accepts (OT, level 5, Pound, the fixed DVs A1C5, random ID) and the 9 Pokemon Stadium gifts (OT STADIUM, ID 2000, the gift's level and moves, Gorgeous Box catch rate). Red and Blue have 22; Yellow has 20 (the MARIO and EUROPE D-J Mews were Red/Blue only). The record is 3 bytes at wGameProgressFlagsEnd + 8 (saved, unused before, zero in every old save, outside what PKHeX reads; the rematch block uses + 32). Party full: nothing is given and nothing is recorded. All given: he says so.

Files: `engine/events/unc_pc_events.asm`, `data/events/unc_pc_events.asm` (made by `../builders/ue1a12-pc-events/gen_table.py`), the 11 `data/maps/objects/*Pokecenter.asm` and `scripts/*Pokecenter.asm`, and the last INCLUDE in `main.asm`. To leave it out, drop that INCLUDE and the delivery lines from the 22 map files (or rebuild from the overlay without `../builders/ue1a12-pc-events/apply.py`).
