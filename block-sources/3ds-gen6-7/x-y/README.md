# X and Y: block sources

Family: Nintendo 3DS, Gens 6-7 retail and hacks. Blocks: LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS (+POOL), REMATCH (+POOL), REMATCH+LEVEL255 layer.

These are the editable sources the block builders read, copied from the newest build folder (is2l v1.0.4, LEFT-FINAL 1.2). No game data is here: no ROM bytes, no extracted assets, no tables dumped from a game; see ../../LEFT-OUT.tsv for every file left out and why.

## Turn a block off

`builders/postgame/gen67/live-z1-l2/tools/post67.py` has one line per block in `ENABLED`; put `#` in front of a line to leave that block out. LEVEL255/EVTOTAL come from `builders/postgame/gen67/caps-c5`. The hacks: `builders/postgame/gen67/live-z1-l2/hack-r3/build-r3.sh` and its tools.

## Rebuild

Run `builders/postgame/gen67/live-z1-l2/build-post.sh` (hacks: `hack-r3/build-r3.sh`) against the player's own code.bin/exheader and RomFS.

The builders are in `../builders/` (paths there mirror the work folders under unc-gbjp/work). The shared team generator is in `../../shared/`. Every build reads the player's own dump; nothing here replaces it.

## Builder files that name this game

- `../builders/postgame/gen67/caps-c5/tools/extract_cro.py`
- `../builders/postgame/gen67/live-w4/tools/find_text.py`
- `../builders/postgame/gen67/live-z1-l2/build-extra.sh`
- `../builders/postgame/gen67/live-z1-l2/tools/find_text.py`
- `../builders/postgame/gen67/live-z1-l2/z1/exh.py`
- `../builders/postgame/gen67/live-z1/build-extra.sh`
- `../builders/postgame/gen67/live-z1/tools/find_text.py`
- `../builders/postgame/gen67/live-z1/z1/exh.py`
- `../builders/postgame/gen67/post-e1/tools/find_text.py`
- `../builders/postgame/gen67/tools-q7/amx3ds.py`
- `../builders/postgame/gen67/tools-q7/extract_code.py`
- `../builders/postgame/gen67/tools-q7/extract_inputs.py`
- `../builders/postgame/gen67/tools-q7/extract_romfs.py`
- `../builders/postgame/gen67/tools-q7/extract_text.py`
- `../builders/postgame/gen67/tools-q7/text67.py`

## Where each block is (files that name it most)

- LEVEL255: `postgame/gen67/live-z1/hack-r3/tools/addons_hack.py`, `postgame/gen67/live-z1-l2/hack-r3/tools/addons_hack.py`, `postgame/gen67/live-z1/tools/addons67.py`, `postgame/gen67/live-z1-l2/tools/addons67.py`, `postgame/gen67/post-e1/tools/addons67.py`, `postgame/gen67/live-z1/hack-r3/build-r3.sh`
- EVTOTAL: `postgame/gen67/live-z1/hack-r3/tools/addons_hack.py`, `postgame/gen67/live-z1-l2/hack-r3/tools/addons_hack.py`, `postgame/gen67/live-z1/tools/addons67.py`, `postgame/gen67/live-z1/hack-z1/tools/addons_hack.py`, `postgame/gen67/live-z1/hack-r3/build-r3.sh`, `postgame/gen67/live-z1-l2/tools/addons67.py`
- REMATCH: `postgame/gen67/live-z1/hack-r3/tools/addons_hack.py`, `postgame/gen67/live-z1-l2/hack-r3/tools/addons_hack.py`, `postgame/gen67/live-z1/tools/addons67.py`, `postgame/gen67/live-z1-l2/tools/addons67.py`, `postgame/gen67/live-z1/tools/post67.py`, `postgame/gen67/live-z1-l2/tools/post67.py`
- FACILITY255: `postgame/gen67/live-z1/hack-r3/tools/addons_hack.py`, `postgame/gen67/live-z1-l2/hack-r3/tools/addons_hack.py`, `postgame/gen67/post-e1/tools/post67.py`, `postgame/gen67/live-z1/tools/post67.py`, `postgame/gen67/live-z1-l2/tools/post67.py`, `postgame/gen67/live-w4/tools/post67.py`
- FACILITYHACKMONS: `postgame/gen67/live-z1/hack-r3/tools/addons_hack.py`, `postgame/gen67/live-z1-l2/hack-r3/tools/addons_hack.py`, `postgame/gen67/live-z1/tools/addons67.py`, `postgame/gen67/live-z1-l2/tools/addons67.py`, `postgame/gen67/live-z1/hack-z1/tools/addons_hack.py`, `postgame/gen67/live-z1-l2/hack-z1/tools/addons_hack.py`

## PCEVENTS (event delivery person, 2026-12-09)

`../builders/pcevents-xy/`: `cards6.py` (Wonder Card list from `PKHaX/PKHeX.Core/Resources/legality/mgdb`), `pcevents6.s`, `pce6.py`, `unify6_pce.py` (runs `../builders/unify-gen6/unify6.py` with the block added), `ut_pce6.py`, `events-x.tsv`, `events-y.tsv`. Turn it off by running `unify6.py` instead of `unify6_pce.py`.
