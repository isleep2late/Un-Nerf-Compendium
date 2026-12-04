# Diamond and Pearl: block sources

Family: Nintendo DS, Gens 4-5 retail and hacks. Blocks: LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS (+POOL), REMATCH (+POOL).

These are the editable sources the block builders read, copied from the newest build folder (is2l v1.0.4, LEFT-FINAL 1.2). No game data is here: no ROM bytes, no extracted assets, no tables dumped from a game; see ../../LEFT-OUT.tsv for every file left out and why.

## Turn a block off

The BLOCKS lists are one line per block in `builders/postgame/e2-gen45/gen4/blocks_gen4.py` and `gen5/blocks_gen5.py` (retail) and `builders/postgame/hacks-gen45-live/h1_gen4.py` / `h1_gen5.py` (hacks); comment a line out to drop a block. LIVE or POOL: `SOURCE` in `builders/postgame/w3-live45/gen4/live_gen4.py`, `gen5/live_gen5.py` (hacks: `hacks-gen45-live/live_hack4.py`, `live_hack5.py`). The REMATCH post-create step: `POSTCREATE` in `builders/postgame/r2-rematch-g45-l2/pc45.py`. PIECES: `builders/postgame/r8c-hacks45`.

## Rebuild

Run the gates `builders/postgame/r2-rematch-g45-l2/{gen4/gate_pc4.py,gen5/gate_pc5.py,hacks/gate_pc_hack4.py,hacks/gate_pc_hack5.py} LIVE|POOL [games]` with ndspy and devkitARM against the player's own ROM and Un-Nerf build.

The builders are in `../builders/` (paths there mirror the work folders under unc-gbjp/work). The shared team generator is in `../../shared/`. Every build reads the player's own dump; nothing here replaces it.

## Builder files that name this game

- `../builders/postgame/blocks7-gen4/blocks7_gen4.py`
- `../builders/postgame/blocks7-gen4/gate_gen4.py`
- `../builders/postgame/caps-gen4/tools/verify_caps.py`
- `../builders/postgame/e2-gen45/gen4/blocks_gen4.py`
- `../builders/postgame/e2-gen45/gen4/gate_gen4.py`
- `../builders/postgame/r2-rematch-g45-l2/tools/p2.py`
- `../builders/postgame/r2-rematch-g45/tools/p2.py`
- `../builders/postgame/r8a-display/gen4/gate_r8a_gen4.py`
- `../builders/postgame/w3-live45/gen4/gate_live_gen4.py`
- `../builders/postgame/w3-live45/tools/find_tail.py`
- `../builders/postgame/w3-live45/tools/find_wrap.py`
- `../builders/postgame/w3-live45/tools/probe4.py`
- `../builders/postgame/w3-live45/tools/probe4b.py`

## Where each block is (files that name it most)

- LEVEL255: `postgame/caps-gen4/tools/findsites.py`, `postgame/blocks7-gen4/blocks7_gen4.py`, `postgame/e2-gen45/gen4/blocks_gen4.py`, `postgame/e2-gen45/gen5/blocks_gen5.py`, `postgame/r8a-display/gen5/display_gen5.py`, `postgame/hacks-gen45-live/gen5/display_gen5.py`
- EVTOTAL: `postgame/e2-gen45/gen5/blocks_gen5.py`, `postgame/blocks7-gen4/blocks7_gen4.py`, `postgame/e2-gen45/gen4/blocks_gen4.py`, `postgame/caps-gen4/tools/findsites.py`, `postgame/caps-gen4/build-caps.sh`, `postgame/r8c-hacks45/r8c_gen5.py`
- REMATCH: `postgame/r2-rematch-g45/pc45.py`, `postgame/r2-rematch-g45-l2/pc45.py`, `postgame/w3-live45/gen5/live_gen5.py`, `postgame/blocks7-gen4/blocks7_gen4.py`, `postgame/e2-gen45/gen4/blocks_gen4.py`, `postgame/w3-live45/gen4/live_gen4.py`
- FACILITY255: `postgame/e2-gen45/gen4/blocks_gen4.py`, `postgame/e2-gen45/gen5/blocks_gen5.py`, `postgame/e2-gen45/gen4/e2gen4.py`, `postgame/blocks7-gen4/blocks7_gen4.py`, `postgame/r8c-hacks45/r8c_gen4.py`, `postgame/r8a-display/gen5/display_gen5.py`
- FACILITYHACKMONS: `postgame/w3-live45/gen5/live_gen5.py`, `postgame/w3-live45/gen4/live_gen4.py`, `postgame/hacks-gen45-live/gen5/live_hack5.py`, `postgame/hacks-gen45-live/gen4/live_hack4.py`, `postgame/e2-gen45/gen4/blocks_gen4.py`, `postgame/r2-rematch-g45/pc45.py`
- CHOICES: `postgame/r8c-hacks45/r8c_base5.py`
- PIECES: `postgame/r8c-hacks45/r8c_base5.py`, `postgame/r8c-hacks45/r8c_base4.py`
- STARTERS: `postgame/r8c-hacks45/r8c_base4.py`
