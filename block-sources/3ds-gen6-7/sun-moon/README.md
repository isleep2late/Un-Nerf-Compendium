# Sun and Moon: block sources

Family: Nintendo 3DS, Gens 6-7 retail and hacks. Blocks: LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS (+POOL), REMATCH (+POOL), REMATCH+LEVEL255 layer.

These are the editable sources the block builders read, copied from the newest build folder (is2l v1.0.4, LEFT-FINAL 1.2). No game data is here: no ROM bytes, no extracted assets, no tables dumped from a game; see ../../LEFT-OUT.tsv for every file left out and why.

## Turn a block off

`builders/postgame/gen67/live-z1-l2/tools/post67.py` has one line per block in `ENABLED`; put `#` in front of a line to leave that block out. LEVEL255/EVTOTAL come from `builders/postgame/gen67/caps-c5`. The hacks: `builders/postgame/gen67/live-z1-l2/hack-r3/build-r3.sh` and its tools.

## Rebuild

Run `builders/postgame/gen67/live-z1-l2/build-post.sh` (hacks: `hack-r3/build-r3.sh`) against the player's own code.bin/exheader and RomFS.

The builders are in `../builders/` (paths there mirror the work folders under unc-gbjp/work). The shared team generator is in `../../shared/`. Every build reads the player's own dump; nothing here replaces it.

## Builder files that name this game

- `../builders/postgame/gen67/live-w4/live/harness.py`
- `../builders/postgame/gen67/live-w4/tools/addons67.py`
- `../builders/postgame/gen67/live-w4/tools/post67.py`
- `../builders/postgame/gen67/live-z1-l2/hack-r3/tools/addons_hack.py`
- `../builders/postgame/gen67/live-z1-l2/hack-z1/tools/addons_hack.py`
- `../builders/postgame/gen67/live-z1-l2/hack-z1/tools/finish_hack.py`
- `../builders/postgame/gen67/live-z1-l2/live/harness.py`
- `../builders/postgame/gen67/live-z1-l2/tools/addons67.py`
- `../builders/postgame/gen67/live-z1-l2/tools/post67.py`
- `../builders/postgame/gen67/live-z1-l2/z1/livez1.py`
- `../builders/postgame/gen67/live-z1/hack-r3/tools/addons_hack.py`
- `../builders/postgame/gen67/live-z1/hack-z1/tools/addons_hack.py`
- `../builders/postgame/gen67/live-z1/hack-z1/tools/finish_hack.py`
- `../builders/postgame/gen67/live-z1/live/harness.py`
- `../builders/postgame/gen67/live-z1/tools/addons67.py`

## Where each block is (files that name it most)

- LEVEL255: `postgame/gen67/live-z1/hack-r3/tools/addons_hack.py`, `postgame/gen67/live-z1-l2/hack-r3/tools/addons_hack.py`, `postgame/gen67/live-z1/tools/addons67.py`, `postgame/gen67/live-z1-l2/tools/addons67.py`, `postgame/gen67/post-e1/tools/addons67.py`, `postgame/gen67/live-z1/hack-r3/build-r3.sh`
- EVTOTAL: `postgame/gen67/live-z1/hack-r3/tools/addons_hack.py`, `postgame/gen67/live-z1-l2/hack-r3/tools/addons_hack.py`, `postgame/gen67/live-z1/tools/addons67.py`, `postgame/gen67/live-z1/hack-z1/tools/addons_hack.py`, `postgame/gen67/live-z1/hack-r3/build-r3.sh`, `postgame/gen67/live-z1-l2/tools/addons67.py`
- REMATCH: `postgame/gen67/live-z1/hack-r3/tools/addons_hack.py`, `postgame/gen67/live-z1-l2/hack-r3/tools/addons_hack.py`, `postgame/gen67/live-z1/tools/addons67.py`, `postgame/gen67/live-z1-l2/tools/addons67.py`, `postgame/gen67/live-z1/tools/post67.py`, `postgame/gen67/live-z1-l2/tools/post67.py`
- FACILITY255: `postgame/gen67/live-z1/hack-r3/tools/addons_hack.py`, `postgame/gen67/live-z1-l2/hack-r3/tools/addons_hack.py`, `postgame/gen67/post-e1/tools/post67.py`, `postgame/gen67/live-z1/tools/post67.py`, `postgame/gen67/live-z1-l2/tools/post67.py`, `postgame/gen67/live-w4/tools/post67.py`
- FACILITYHACKMONS: `postgame/gen67/live-z1/hack-r3/tools/addons_hack.py`, `postgame/gen67/live-z1-l2/hack-r3/tools/addons_hack.py`, `postgame/gen67/live-z1/tools/addons67.py`, `postgame/gen67/live-z1-l2/tools/addons67.py`, `postgame/gen67/live-z1/hack-z1/tools/addons_hack.py`, `postgame/gen67/live-z1-l2/hack-z1/tools/addons_hack.py`
