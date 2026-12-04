# LeafGreen: block sources

Family: Game Boy Advance, Gen 3 retail. Blocks: LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS (+POOL), REMATCH (+POOL).

These are the editable sources the block builders read, copied from the newest build folder (is2l v1.0.4, LEFT-FINAL 1.2). No game data is here: no ROM bytes, no extracted assets, no tables dumped from a game; see ../../LEFT-OUT.tsv for every file left out and why.

## Turn a block off

`build.sh` of the lane folder lists one `BLOCKS+=(NAME)` line per block (LEVEL255, EVTOTAL, REMATCH, FACILITY255, FACILITYHACKMONS). Comment a line out to leave that block out; `REMATCH_MODE` / `FACILITYHACKMONS_MODE` = LIVE or POOL. The block code is `src/blocks.c` and the site table is `q7.py`.

## Rebuild

Run the lane's `build.sh` (FireRed, LeafGreen, Ruby, Sapphire: `builders/postgame/gen3-live-k4-l2`; Emerald: `builders/postgame/gen3-live-r1-l2`) with devkitARM and agbcc against the player's own clean dump and Un-Nerf build; it writes the add-ons and the all-blocks build.

The builders are in `../builders/` (paths there mirror the work folders under unc-gbjp/work). The shared team generator is in `../../shared/`. Every build reads the player's own dump; nothing here replaces it.

## Builder files that name this game

- `../builders/postgame/gen3-caps/caps.py`
- `../builders/postgame/gen3-caps/gate.py`
- `../builders/postgame/gen3-live-k4-l2/gate.py`
- `../builders/postgame/gen3-live-k4-l2/q7.py`
- `../builders/postgame/gen3-live-k4-l2/tools/aiflags_negative.py`
- `../builders/postgame/gen3-live-k4-l2/tools/free.py`
- `../builders/postgame/gen3-live-k4-l2/tools/test_live.py`
- `../builders/postgame/gen3-live-k4/gate.py`
- `../builders/postgame/gen3-live-k4/q7.py`
- `../builders/postgame/gen3-live-k4/tools/aiflags_negative.py`
- `../builders/postgame/gen3-live-k4/tools/free.py`
- `../builders/postgame/gen3-live-k4/tools/test_live.py`
- `../builders/postgame/gen3-live-q13/q7.py`
- `../builders/postgame/gen3-live-q13/tools/aiflags_negative.py`
- `../builders/postgame/gen3-live-q13/tools/free.py`

## Where each block is (files that name it most)

- LEVEL255: `postgame/gen3-r8a/q7.py`, `postgame/gen3-live-z3/q7.py`, `postgame/gen3-live-r1/q7.py`, `postgame/gen3-live-r1-l2/q7.py`, `postgame/gen3-live-q13/q7.py`, `postgame/gen3-live-k4/q7.py`
- EVTOTAL: `postgame/gen3-caps/caps.py`, `postgame/gen3-r8a/q7.py`, `postgame/gen3-q7/q7.py`, `postgame/gen3-live-z3/q7.py`, `postgame/gen3-live-r1/q7.py`, `postgame/gen3-live-r1-l2/q7.py`
- REMATCH: `postgame/gen3-live-z3/q7.py`, `postgame/gen3-live-r1/q7.py`, `postgame/gen3-live-r1-l2/q7.py`, `postgame/gen3-live-q13/q7.py`, `postgame/gen3-live-k4/q7.py`, `postgame/gen3-live-k4-l2/q7.py`
- FACILITY255: `postgame/gen3-r8a/q7.py`, `postgame/gen3-q7/q7.py`, `postgame/gen3-live-z3/q7.py`, `postgame/gen3-live-r1/q7.py`, `postgame/gen3-live-r1-l2/q7.py`, `postgame/gen3-live-q13/q7.py`
- FACILITYHACKMONS: `postgame/gen3-live-z3/q7.py`, `postgame/gen3-live-r1/q7.py`, `postgame/gen3-live-r1-l2/q7.py`, `postgame/gen3-live-q13/q7.py`, `postgame/gen3-live-k4/q7.py`, `postgame/gen3-live-k4-l2/q7.py`
