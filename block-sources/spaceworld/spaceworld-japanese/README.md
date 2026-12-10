# Space World 1997 Gold/Silver (Japanese, debug and non-debug): block sources

Family: Space World 1997 Gold and Silver. Blocks: LEVEL255.

These are the editable sources the block builders read, copied from the newest build folder (is2l v1.0.4, LEFT-FINAL 1.2). No game data is here: no ROM bytes, no extracted assets, no tables dumped from a game; see ../../LEFT-OUT.tsv for every file left out and why.

## Turn a block off

One switch: `DEF UNC_LEVEL255 EQU 1` in `constants/battle_constants.asm` (English: `UNC_LEVEL255 EQU 1`). Comment it out and the build is the plain [Save] [Un-Nerf] build byte for byte.

## Rebuild

Clone the decomp in UPSTREAM.txt at that commit, copy the overlay over it, then `builders/spaceworld-level255-r1/build-jp.sh` or `build-en.sh` (adapt the paths). The English `engine/unnerf/level255_en.asm` is the Japanese level-255 code assembled and written out by `gen_en.py`; edit the Japanese source and run `gen_en.py` again.

The builders are in `../builders/` (paths there mirror the work folders under unc-gbjp/work). The shared team generator is in `../../shared/`. Every build reads the player's own dump; nothing here replaces it.

## Decomp overlay

- `pokegold-spaceworld/`: upstream https://github.com/pret/pokegold-spaceworld.git at 9b2dfc6397f7fb58543531e3ec67cbd0d48f7348. 24 files staged whole in `pokegold-spaceworld/overlay/`, 0 as minimal diffs in `pokegold-spaceworld/overlay-patches/`, 0 deleted upstream files listed in `pokegold-spaceworld/overlay-deleted/`, 1 left out.

## Builder files that name this game

- `../builders/spaceworld-level255-r1/build-jp.sh`
- `../builders/spaceworld-level255-r1/package.py`

## Where each block is (files that name it most)

- LEVEL255: `pokegold-spaceworld/overlay/engine/unnerf/level255.asm`
