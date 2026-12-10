# Crystal 1.0 and 1.1: block sources

Family: Game Boy Color, Gen 2. Blocks: LEVEL255, REMATCH, REMATCH_POOL, FACILITY255, FACILITYHACKMONS, FACILITYHACKMONS_POOL.

These are the editable sources the block builders read, copied from the newest build folder (is2l v1.0.4, LEFT-FINAL 1.2). No game data is here: no ROM bytes, no extracted assets, no tables dumped from a game; see ../../LEFT-OUT.tsv for every file left out and why.

## Turn a block off

The blocks are assembler switches in `includes.asm` of each tree: `DEF UNC_LEVEL255 EQU 1`, `DEF UNC_REMATCH EQU 1`, `DEF UNC_FACILITY255 EQU 1`, `DEF UNC_FACILITYHACKMONS EQU 1` (Crystal only for the facility pair), `DEF UNC_REMATCH_LIVE EQU 1` and `DEF UNC_FACILITYHACKMONS_LIVE EQU 1` (off = POOL). Put a `;` in front of a line to leave that block out. `builders/w1live-q15b/gsc/c7blocks/build.sh <letters>` sets them for you (n = none, L R F H, P = POOL).

## Rebuild

Clone the public decomp in UPSTREAM.txt at that commit, copy the overlay over it (apply any `*.patch`), edit `includes.asm`, then `make crystal crystal11` or `make gold silver` with rgbds. The variant trees are the same with one recipe change each (see the variant folder).

The builders are in `../builders/` (paths there mirror the work folders under unc-gbjp/work). The shared team generator is in `../../shared/`. Every build reads the player's own dump; nothing here replaces it.

## Decomp overlay

- `pokecrystal/`: upstream https://github.com/pret/pokecrystal.git at 9ce4c4e5068ffdf56e23ca3d8dc9178b2465d482. 99 files staged whole in `pokecrystal/overlay/`, 1 as minimal diffs in `pokecrystal/overlay-patches/`, 0 deleted upstream files listed in `pokecrystal/overlay-deleted/`, 3 left out.

## Builder files that name this game

- `../builders/w1live-q15b/gsc/c7blocks/tools/apply_hooks.py`
- `../builders/w1live-q15b/gsc/c7blocks/tools/pkg.py`
- `../builders/w1live-q15b/gsc/c7blocks/tools/pkg_w1.py`
- `../builders/w1live-q15b/gsc/c7variants/tools/pkgv_w1.py`

## Where each block is (files that name it most)

- LEVEL255: `pokecrystal/overlay/engine/unc/rematch.asm`, `pokecrystal/overlay/engine/unc/facility255.asm`, `pokecrystal/overlay/engine/unc/facility_hackmons.asm`
- REMATCH: `pokecrystal/overlay/ram/wram.asm`, `pokecrystal/overlay/maps/ViridianGym.asm`, `pokecrystal/overlay/maps/VioletGym.asm`, `pokecrystal/overlay/maps/VermilionGym.asm`, `pokecrystal/overlay/maps/SeafoamGym.asm`, `pokecrystal/overlay/maps/SaffronGym.asm`
- FACILITY255: `pokecrystal/overlay/engine/unc/facility_hackmons.asm`, `pokecrystal/overlay/engine/unc/facility255.asm`, `pokecrystal/overlay/engine/events/battle_tower/unnerf_auto_level.asm`
- FACILITYHACKMONS: `pokecrystal/overlay/engine/unc/facility_hackmons.asm`
