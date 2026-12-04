UNTESTED DRAFT (2026-12-03, lane R2-rom-g45, is2l v1.0.4 quant14): built and applied to copies only; nobody has played it. Nothing went to the Compendium.

# REMATCH post-create for Gens 4-5: EVs, nature and the ability slot written into the built party

Games: Diamond, Pearl, Platinum, HeartGold, SoulSilver (`gen4/`), Black, White, Black 2, White 2 (`gen5/`), and the
five Gens 4-5 hacks with their +pieces builds (`hacks/`: frp, bb2r, bb2r-evless, vw2r, vw2r-evless, each also +pieces).

The trainer data has no EV or nature field (and D/P/Pt none for the ability). The REMATCH block already hooks the party
read; this lane also redirects BLs inside the game's party builder so each rematch member gets, through the game's own
functions, the generated (LIVE) or baked (POOL) member's nature, natural ability slot and EVs (255 per stat).

## Switches
- `pc45.py`: `POSTCREATE = True` (False: the earlier lanes' builds byte for byte).
- LIVE/POOL: the earlier lanes' `SOURCE` (w3-live45 `live_gen4.py`/`live_gen5.py`, hacks-gen45-live `live_hack4.py`/`live_hack5.py`).
- BLOCKS lists: unchanged, in lane E2's `blocks_gen4.py`/`blocks_gen5.py` and lane K4's `h1_gen4.py`/`h1_gen5.py`.

## Files
- `src/pc_glue_ds.c` (pc_load, pc_init for Gen 4, pc_setup for Gen 5, pc_note), `src/lg_glue_ds.c` (W3's glue + pc_note).
- `tools/g45pc.py` (site finders by code shape), `tools/pclink.py` (cave link: LIVE with the generator, POOL alone; the
  baked-values table from `rematch/out/<game>.json`), `pc45.py` (installs into the earlier lanes' modules), `post.py`.
- Gates (imports of the earlier lanes' gates; their folders are not written): `gen4/gate_pc4.py`, `gen5/gate_pc5.py`,
  `hacks/gate_pc_hack4.py`, `hacks/gate_pc_hack5.py` (LIVE|POOL [games/keys]; through results-logs/slot2.sh).
- Host check: `tools/dump_pc.py` (venv) + `tools/uc_pc.py` (system python3, unicorn).
- Outputs (round 7 shapes, README first line UNTESTED DRAFT, SHA1SUMS): `gen4/out-{live,pool}/<Game>/`,
  `gen5/out-{live,pool}/<Game>/`, `hacks/out-{live,pool}/<key>/`.

## Supersedes
- `gen4/out-live` and `gen4/out-pool` supersede `w3-live45/gen4/out-live` and `out-pool`.
- `gen5/out-live` and `gen5/out-pool` supersede `w3-live45/gen5/out-live` and `out-pool`.
- `hacks/out-live` and `hacks/out-pool` supersede `hacks-gen45-live/out-live` and `out-pool` (PIECES still from
  `r8c-hacks45/base`, unchanged).

The full report: `results-logs/v104/quant14/R2-rom-g45.md`.
