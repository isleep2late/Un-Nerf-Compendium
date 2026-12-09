# Scarlet and Violet: block sources

Family: Nintendo Switch. Blocks: LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS (+POOL), REMATCH (+POOL), PCEVENTS.

These are the editable sources the block builders read, copied from the newest build folder (is2l v1.0.4, LEFT-FINAL 1.2). No game data is here: no ROM bytes, no extracted assets, no tables dumped from a game; see ../../LEFT-OUT.tsv for every file left out and why.

## Turn a block off

`builders/postgame/switch-gen89/q7blocks/build_q7.sh` (Sword/Shield, BDSP, Let's Go, Legends: Arceus, Scarlet/Violet), `bdsp-q14/build_q14.sh` (BDSP extra blocks) and `za-q14/build_za.sh` (Z-A) have one `BLOCKS+=(NAME)` line per block; comment a line out. LIVE/POOL: `REMATCH_VARIANT` / `FACILITYHACKMONS_VARIANT` in `w5-live-l2/build_w5.sh`, `IS2L_GEN_MODE` in `z2-live-l2/run_z2.sh` and `w6-livelua/run_w6.sh`. LEVEL255/EVTOTAL: `caps/build_caps.sh`.

## Rebuild

Run the build script for the game with the player's own ExeFS/RomFS extracted (hactool or the app's own reader) and devkitA64 for the subsdk9 module.

The builders are in `../builders/` (paths there mirror the work folders under unc-gbjp/work). The shared team generator is in `../../shared/`. Every build reads the player's own dump; nothing here replaces it.

## Builder files that name this game

- `../builders/postgame/switch-gen89/caps/pkg_blocks.py`
- `../builders/postgame/switch-gen89/caps/tools/capsbuild.py`
- `../builders/postgame/switch-gen89/caps/tools/games.py`
- `../builders/postgame/switch-gen89/caps/tools/spec_sv.py`
- `../builders/postgame/switch-gen89/q7blocks/tools/q7addons.py`
- `../builders/postgame/switch-gen89/q7blocks/tools/q7build.py`
- `../builders/postgame/switch-gen89/q7blocks/tools/q7finalize.py`
- `../builders/postgame/switch-gen89/w6-livelua/tools/fix_ruin.py`
- `../builders/postgame/switch-gen89/w6-livelua/tools/q7addons.py`
- `../builders/postgame/switch-gen89/w6-livelua/tools/q7build.py`
- `../builders/postgame/switch-gen89/w6-livelua/tools/q7finalize.py`
- `../builders/postgame/switch-gen89/z2-live-l2/run_z2.sh`
- `../builders/postgame/switch-gen89/z2-live-l2/tools/build_z2.py`
- `../builders/postgame/switch-gen89/z2-live-l2/tools/emu_z2.py`
- `../builders/postgame/switch-gen89/z2-live-l2/tools/q7addons.py`

## Where each block is (files that name it most)

- LEVEL255: `postgame/switch-gen89/z2-live-l2/tools/q7addons.py`, `postgame/switch-gen89/w6-livelua/tools/q7addons.py`, `postgame/switch-gen89/q7blocks/tools/q7addons.py`, `postgame/switch-gen89/lgpe-q8/tools/q8build.py`, `postgame/switch-gen89/z2-live-l2/tools/q7build.py`, `postgame/switch-gen89/w6-livelua/tools/q7build.py`
- EVTOTAL: `postgame/switch-gen89/z2-live-l2/tools/q7addons.py`, `postgame/switch-gen89/w6-livelua/tools/q7addons.py`, `postgame/switch-gen89/q7blocks/tools/q7addons.py`, `postgame/switch-gen89/z2-live-l2/tools/q7build.py`, `postgame/switch-gen89/w6-livelua/tools/q7build.py`, `postgame/switch-gen89/q7blocks/tools/q7build.py`
- REMATCH: `postgame/switch-gen89/w5-live-l2/tools/build_layers.py`, `postgame/switch-gen89/z2-live-l2/tools/q7addons.py`, `postgame/switch-gen89/w6-livelua/tools/q7addons.py`, `postgame/switch-gen89/q7blocks/tools/q7addons.py`, `postgame/switch-gen89/lgpe-q8/src/lgpe_blocks.py`, `postgame/switch-gen89/bdsp-q8/src/bdsp_blocks.py`
- FACILITY255: `postgame/switch-gen89/z2-live-l2/tools/q7addons.py`, `postgame/switch-gen89/w6-livelua/tools/q7addons.py`, `postgame/switch-gen89/q7blocks/tools/q7addons.py`, `postgame/switch-gen89/z2-live-l2/tools/q7build.py`, `postgame/switch-gen89/w6-livelua/tools/q7build.py`, `postgame/switch-gen89/q7blocks/tools/q7build.py`
- FACILITYHACKMONS: `postgame/switch-gen89/w5-live-l2/tools/build_layers.py`, `postgame/switch-gen89/z2-live-l2/tools/q7addons.py`, `postgame/switch-gen89/w6-livelua/tools/q7addons.py`, `postgame/switch-gen89/q7blocks/tools/q7addons.py`, `postgame/switch-gen89/z2-live-l2/tools/q7build.py`, `postgame/switch-gen89/w6-livelua/tools/q7finalize.py`
- STARTERS: `postgame/switch-gen89/bdsp-q8/tools/q8build.py`, `postgame/switch-gen89/bdsp-q8/src/bdsp_blocks.py`, `postgame/switch-gen89/bdsp-q14/tools/q14build.py`, `postgame/switch-gen89/bdsp-q14/src/bdsp_blocks.py`, `postgame/switch-gen89/bdsp-q14-l2/tools/q14build.py`, `postgame/switch-gen89/bdsp-q14-l2/src/bdsp_blocks.py`
- BOTHOPTIONS: `postgame/switch-gen89/bdsp-q8/src/bdsp_blocks.py`, `postgame/switch-gen89/bdsp-q14/src/bdsp_blocks.py`, `postgame/switch-gen89/bdsp-q14-l2/src/bdsp_blocks.py`, `postgame/switch-gen89/bdsp-q8/build_q8.sh`, `postgame/switch-gen89/bdsp-q14/build_q14.sh`
- LEGENDS: `postgame/switch-gen89/bdsp-q8/src/bdsp_blocks.py`, `postgame/switch-gen89/bdsp-q14/src/bdsp_blocks.py`, `postgame/switch-gen89/bdsp-q14-l2/src/bdsp_blocks.py`, `postgame/switch-gen89/bdsp-q8/tools/q8build.py`, `postgame/switch-gen89/bdsp-q8/build_q8.sh`, `postgame/switch-gen89/bdsp-q14/tools/q14build.py`
- ARCEUS: `postgame/switch-gen89/bdsp-q14/tools/compose_w5.py`, `postgame/switch-gen89/bdsp-q14/src/bdsp_blocks.py`, `postgame/switch-gen89/bdsp-q14-l2/tools/compose_w5.py`, `postgame/switch-gen89/bdsp-q14-l2/src/bdsp_blocks.py`, `postgame/switch-gen89/bdsp-q14/tools/q14build.py`, `postgame/switch-gen89/bdsp-q14/build_q14.sh`
- ROAMERS: `postgame/switch-gen89/bdsp-q14/tools/compose_w5.py`, `postgame/switch-gen89/bdsp-q14/src/bdsp_blocks.py`, `postgame/switch-gen89/bdsp-q14-l2/tools/compose_w5.py`, `postgame/switch-gen89/bdsp-q14-l2/src/bdsp_blocks.py`, `postgame/switch-gen89/bdsp-q14/build_q14.sh`, `postgame/switch-gen89/bdsp-q14/tools/q14build.py`
- GIFTS: `postgame/switch-gen89/bdsp-q14/tools/compose_w5.py`, `postgame/switch-gen89/bdsp-q14/src/bdsp_blocks.py`, `postgame/switch-gen89/bdsp-q14-l2/tools/compose_w5.py`, `postgame/switch-gen89/bdsp-q14-l2/src/bdsp_blocks.py`, `postgame/switch-gen89/swsh-mod/tools/p_starters.py`, `postgame/switch-gen89/bdsp-q14/tools/q14build.py`
- GIFTSBOTH: `postgame/switch-gen89/lgpe-q8/src/lgpe_blocks.py`, `postgame/switch-gen89/lgpe-q8/tools/q8build.py`, `postgame/switch-gen89/lgpe-q8/build_q8.sh`
- PCEVENTS: `postgame/switch-gen89/sv-pcevents/` (README, sources, card tables, tests), wired in by `postgame/switch-gen89/sv-unify/unify.py` (`b_pcevents`); UNTESTED on a device
- RETURNS: `postgame/switch-gen89/swsh-q8/tools/q8build.py`, `postgame/switch-gen89/swsh-q8/src/swsh_returns.py`, `postgame/switch-gen89/swsh-q8/build_q8.sh`
