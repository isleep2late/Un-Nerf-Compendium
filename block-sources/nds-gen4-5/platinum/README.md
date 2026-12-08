# Platinum: block sources

Family: Nintendo DS, Gens 4-5 retail and hacks. Blocks: the five blocks, LIVE and POOL.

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

## Route 201 all-starters script (Un-Nerf Full q4c and every build on it)

The q4c build adds two hooks to the Route 201 script file (script archive member 427): the briefcase stays after the first pick and gives each starter you do not have yet, and the map's on-entry script shows the briefcase again while a starter is left. The on-entry part must not use the script-local variables (`VAR_0x8000` and up): they live in the running script task, and an on-entry script runs with no script task, so the write lands in unrelated memory. The 2026-12-02 build used `VAR_0x8004` there and the game froze one step onto Route 201 (found 2026-12-04, repaired 2026-12-05). The repaired source of that part, as it is assembled into the builds here:

```
UncStarters_Reveal:
    GetPlayerStarterSpecies VAR_MAP_LOCAL_0x00
    GoToIfEq VAR_MAP_LOCAL_0x00, 0, UncStarters_RevealEnd
    GoToIfUnset FLAG_UNUSED_0x0169, UncStarters_RevealShow
    GoToIfUnset FLAG_UNUSED_0x016A, UncStarters_RevealShow
    GoToIfUnset FLAG_UNUSED_0x016B, UncStarters_RevealShow
    Return
```

`VAR_MAP_LOCAL_0x00` is a saved map-local variable; the original on-entry script sets it again right after this call, so nothing else reads the value. The file size and every offset are unchanged (two 16-bit operands differ). Any on-entry (`OnTransition`, `OnResume`, `OnLoad`) script added to a Gen 4 build must keep to flags and saved variables for the same reason.

The full source of the q4c script changes, with the generator that enforces this rule, is in `gen4_platinum/postgame-untested/q4c/source/` (HK-10).
