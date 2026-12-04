# Aka, Midori, Ao (Japanese text, form A byte patches): block sources

Family: Game Boy, Gen 1. Blocks: LEVEL255, REMATCH (LIVE), REMATCH_POOL.

These are the editable sources the block builders read, copied from the newest build folder (is2l v1.0.4, LEFT-FINAL 1.2). No game data is here: no ROM bytes, no extracted assets, no tables dumped from a game; see ../../LEFT-OUT.tsv for every file left out and why.

## Turn a block off

The blocks are assembler switches in the decomp tree: `DEF UNC_LEVEL255 EQU 1`, `DEF UNC_REMATCH EQU 1` and `DEF UNC_REMATCH_LIVE EQU 1` (constants.asm, or the file the overlay lists that holds them). Put a `;` in front of a line to leave that block out (`UNC_REMATCH_LIVE` off = the baked POOL teams). `builders/w1live-q15b/gen1/c7tools/c7build.py cfg_<tree>.py` rewrites the same lines for each variant it builds.

These three are not rebuilt from a decomp: `builders/w1live-q15b/gen1/formA/build.sh` applies `formA_rematch.py` with the switch file `unc_rematch_switch.asm` (the `DEF UNC_REMATCH_LIVE EQU 1` line; `sw_pool.asm` is the same with it commented out) to the player's own built Un-Nerf ROM.

## Rebuild

Clone the public decomp named in UPSTREAM.txt at that commit, copy the overlay files over it (and apply any `*.patch` with `git apply`), edit the switches, then `make` with rgbds 0.6.1. The shared generator the LIVE form links is in `shared/generator/livegen-q15`.

The builders are in `../builders/` (paths there mirror the work folders under unc-gbjp/work). The shared team generator is in `../../shared/`. Every build reads the player's own dump; nothing here replaces it.

## Builder files that name this game

- `../builders/oak/c7tools/formA_dispatch.asm`
- `../builders/oak/c7tools/formA_rematch.py`
- `../builders/w1live-q15b/gen1/c7tools/formA_dispatch.asm`
- `../builders/w1live-q15b/gen1/c7tools/formA_rematch.py`

## Where each block is (files that name it most)

- LEVEL255: `w1live-q15b/gen1/c7tools/w1pkg.py`, `w1live-q15b/gen1/c7tools/mkreadme_c7.py`, `oak/c7tools/mkreadme_c7.py`, `w1live-q15b/gen1/c7tools/c7pkg.py`, `oak/c7tools/c7pkg.py`, `w1live-q15b/gen1/c7tools/unc_rematch_core.asm`
- EVTOTAL: `w1live-q15b/gen1/c7tools/w1pkg.py`, `w1live-q15b/gen1/c7tools/mkreadme_c7.py`, `w1live-q15b/gen1/c7tools/c7pkg.py`, `oak/c7tools/mkreadme_c7.py`, `oak/c7tools/c7pkg.py`
- REMATCH: `w1live-q15b/gen1/c7tools/w1pkg.py`, `w1live-q15b/gen1/c7tools/c7pkg.py`, `oak/c7tools/c7pkg.py`, `w1live-q15b/gen1/c7tools/mkreadme_c7.py`, `oak/c7tools/mkreadme_c7.py`, `w1live-q15b/gen1/c7tools/formA_rematch.py`
- FACILITY255: `w1live-q15b/gen1/c7tools/w1pkg.py`, `w1live-q15b/gen1/c7tools/mkreadme_c7.py`, `w1live-q15b/gen1/c7tools/c7pkg.py`, `oak/c7tools/mkreadme_c7.py`, `oak/c7tools/c7pkg.py`
- FACILITYHACKMONS: `w1live-q15b/lg/w1_sm83_gen2.py`, `w1live-q15b/lg/w1_sm83.py`, `w1live-q15b/gen1/c7tools/w1pkg.py`, `w1live-q15b/gen1/c7tools/mkreadme_c7.py`, `w1live-q15b/gen1/c7tools/c7pkg.py`, `oak/c7tools/mkreadme_c7.py`
