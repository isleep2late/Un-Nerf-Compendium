# Yellow (English): block sources

Family: Game Boy, Gen 1. Blocks: LEVEL255, REMATCH (LIVE), REMATCH_POOL.

These are the editable sources the block builders read, copied from the newest build folder (is2l v1.0.4, LEFT-FINAL 1.2). No game data is here: no ROM bytes, no extracted assets, no tables dumped from a game; see ../../LEFT-OUT.tsv for every file left out and why.

## Turn a block off

The blocks are assembler switches in the decomp tree: `DEF UNC_LEVEL255 EQU 1`, `DEF UNC_REMATCH EQU 1` and `DEF UNC_REMATCH_LIVE EQU 1` (constants.asm, or the file the overlay lists that holds them). Put a `;` in front of a line to leave that block out (`UNC_REMATCH_LIVE` off = the baked POOL teams). `builders/w1live-q15b/gen1/c7tools/c7build.py cfg_<tree>.py` rewrites the same lines for each variant it builds.

## Rebuild

Clone the public decomp named in UPSTREAM.txt at that commit, copy the overlay files over it (and apply any `*.patch` with `git apply`), edit the switches, then `make` with rgbds 0.6.1. The shared generator the LIVE form links is in `shared/generator/livegen-q15`.

The builders are in `../builders/` (paths there mirror the work folders under unc-gbjp/work). The shared team generator is in `../../shared/`. Every build reads the player's own dump; nothing here replaces it.

## Decomp overlay

- `pokeyellow/`: upstream https://github.com/pret/pokeyellow.git at b452f2ab07185075140061c5084ab866d5e4a794. 90 files staged whole in `pokeyellow/overlay/`, 0 as minimal diffs in `pokeyellow/overlay-patches/`, 0 deleted upstream files listed in `pokeyellow/overlay-deleted/`, 1 left out.

## Builder files that name this game

- `../builders/oak/c7tools/c7build.py`
- `../builders/oak/c7tools/c7build_en.py`
- `../builders/oak/c7tools/cfg_en.py`
- `../builders/oak/c7tools/cfg_yjp.py`
- `../builders/w1live-q15b/gen1/c7tools/c7build.py`
- `../builders/w1live-q15b/gen1/c7tools/c7build_en.py`
- `../builders/w1live-q15b/gen1/c7tools/cfg_en.py`
- `../builders/w1live-q15b/gen1/c7tools/cfg_yjp.py`

## Where each block is (files that name it most)

- LEVEL255: `pokeyellow/overlay/engine/unc_rematch_core.asm`, `pokeyellow/overlay/engine/unc_level255_balance.asm`, `pokeyellow/overlay/engine/unc_rematch_tree.asm`, `pokeyellow/overlay/engine/unc_rematch_layout.inc`
- REMATCH: `pokeyellow/overlay/engine/unc_rematch_stubs.asm`, `pokeyellow/overlay/engine/unc_rematch_core.asm`, `pokeyellow/overlay/data/maps/unnerf_switches.asm`, `pokeyellow/overlay/engine/unc_rematch_tree.asm`
