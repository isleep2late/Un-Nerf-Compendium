# Unbound: block sources

Family: Game Boy Advance, Gen 3 hacks. Blocks: LEVEL255, EVTOTAL, REMATCH (+POOL), CHOICES, PIECES, facility blocks where present.

These are the editable sources the block builders read, copied from the newest build folder (is2l v1.0.4, LEFT-FINAL 1.2). No game data is here: no ROM bytes, no extracted assets, no tables dumped from a game; see ../../LEFT-OUT.tsv for every file left out and why.

## Turn a block off

Each family folder has a `build.sh` with one `BLOCKS+=(NAME)` line per block (`builders/postgame/gen3-hacks-live-l2/{fr,em,x3}/build.sh`: PIECES, REMATCH, FACILITY255, FACILITYHACKMONS, CHOICES) and LIVE/POOL mode lines; LEVEL255 and EVTOTAL come from `gen3-hacks-h1` (TRE Johto: `gen3-hacks-h1-r1`; Unbound EVTOTAL: `gen3-hacks-h1-q13`; Elite Redux and SoulGold: `gen3-hacks-k1`). Comment a line out to leave the block out.

## Rebuild

Run the family `build.sh` (Heart & Soul: `builders/postgame/gen3-hacks-live-p2-l2/gate.sh`) against the player's own hack ROM and its Un-Nerf build.

The builders are in `../builders/` (paths there mirror the work folders under unc-gbjp/work). The shared team generator is in `../../shared/`. Every build reads the player's own dump; nothing here replaces it.

## Builder files that name this game

- `../builders/postgame/gen3-hacks-h1-q13/tools/ev_editor.py`
- `../builders/postgame/gen3-hacks-h1-r1/tools/hacklist.py`
- `../builders/postgame/gen3-hacks-h1/tools/hacklist.py`
- `../builders/postgame/gen3-hacks-h2/tools/h2.py`
- `../builders/postgame/gen3-hacks-h2/tools/rosters_h2.py`
- `../builders/postgame/gen3-hacks-k1/h1fix/hacklist.py`
- `../builders/postgame/gen3-hacks-live-l2/fr/tools/choices_x1.py`
- `../builders/postgame/gen3-hacks-live-l2/fr/tools/h2.py`
- `../builders/postgame/gen3-hacks-live-l2/fr/tools/rosters_h2.py`
- `../builders/postgame/gen3-hacks-live-l2/tools/make_tables.py`
- `../builders/postgame/gen3-hacks-live-l2/tools/pkg_live.py`
- `../builders/postgame/gen3-hacks-live-p2-l2/tools/pkg_live.py`
- `../builders/postgame/gen3-hacks-live-p2/tools/pkg_live.py`
- `../builders/postgame/gen3-hacks-live-q13/fr/tools/choices_x1.py`
- `../builders/postgame/gen3-hacks-live-q13/fr/tools/h2.py`

## Where each block is (files that name it most)

- LEVEL255: `postgame/gen3-hacks-live/x3/h1fix/exp_hack.py`, `postgame/gen3-hacks-k1/h1fix/exp_hack.py`, `postgame/gen3-hacks-h1/tools/exp_hack.py`, `postgame/gen3-hacks-h1-r1/tools/exp_hack.py`, `postgame/gen3-hacks-h1-r1/tools/r8b.py`, `postgame/gen3-hacks-live/x3/h1fix/r8b.py`
- EVTOTAL: `postgame/gen3-hacks-h1-q13/tools/ev_editor.py`, `postgame/gen3-hacks-r8b/tools/r8b.py`, `postgame/gen3-hacks-live/x3/h1fix/r8b.py`, `postgame/gen3-hacks-k1/h1fix/r8b.py`, `postgame/gen3-hacks-h1/tools/r8b.py`, `postgame/gen3-hacks-h1-r1/tools/r8b.py`
- REMATCH: `postgame/gen3-hacks-live/fr/tools/h2.py`, `postgame/gen3-hacks-live-r1/fr/tools/h2.py`, `postgame/gen3-hacks-live-q13/fr/tools/h2.py`, `postgame/gen3-hacks-live-l2/fr/tools/h2.py`, `postgame/gen3-hacks-live/em/tools/x2.py`, `postgame/gen3-hacks-live-r1/em/tools/x2.py`
- FACILITY255: `postgame/gen3-hacks-h3/tools/h3.py`, `postgame/gen3-hacks-live/x3/tools/k1.py`, `postgame/gen3-hacks-live-q13/x3/tools/k1.py`, `postgame/gen3-hacks-live-p2/x3/tools/k1.py`, `postgame/gen3-hacks-live-p2-l2/x3/tools/k1.py`, `postgame/gen3-hacks-live-l2/x3/tools/k1.py`
- FACILITYHACKMONS: `postgame/gen3-hacks-live-p2/x3/tools/k1.py`, `postgame/gen3-hacks-live-p2-l2/x3/tools/k1.py`, `postgame/gen3-hacks-live/x3/tools/k1.py`, `postgame/gen3-hacks-live/em/tools/x2.py`, `postgame/gen3-hacks-live-r1/em/tools/x2.py`, `postgame/gen3-hacks-live-q13/x3/tools/k1.py`
- CHOICES: `postgame/gen3-hacks-live/x3/tools/k1.py`, `postgame/gen3-hacks-live-q13/x3/tools/k1.py`, `postgame/gen3-hacks-live-p2/x3/tools/k1.py`, `postgame/gen3-hacks-live-p2-l2/x3/tools/k1.py`, `postgame/gen3-hacks-live-l2/x3/tools/k1.py`, `postgame/gen3-hacks-k1/tools/k1.py`
- PIECES: `postgame/gen3-hacks-live/fr/tools/h2.py`, `postgame/gen3-hacks-live-r1/fr/tools/h2.py`, `postgame/gen3-hacks-live-q13/fr/tools/h2.py`, `postgame/gen3-hacks-live-l2/fr/tools/h2.py`, `postgame/gen3-hacks-x1/tools/h2.py`, `postgame/gen3-hacks-live/x3/tools/k1.py`
- LEGENDS: `postgame/gen3-hacks-x2/tools/pieces.py`, `postgame/gen3-hacks-live/em/tools/pieces.py`, `postgame/gen3-hacks-live-r1/em/tools/pieces.py`, `postgame/gen3-hacks-live-q13/em/tools/pieces.py`, `postgame/gen3-hacks-live-l2/em/tools/pieces.py`, `postgame/gen3-hacks-k2/tools/pieces.py`
- ARCEUS: `postgame/gen3-hacks-x2/tools/pieces.py`, `postgame/gen3-hacks-live/x3/tools/x3pieces.py`, `postgame/gen3-hacks-live/em/tools/pieces.py`, `postgame/gen3-hacks-live-r1/em/tools/pieces.py`, `postgame/gen3-hacks-live-q13/x3/tools/x3pieces.py`, `postgame/gen3-hacks-live-q13/em/tools/pieces.py`
