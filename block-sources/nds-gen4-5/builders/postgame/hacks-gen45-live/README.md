UNTESTED DRAFT (2026-12-02, lane K4-gen45-hacks-live-and-ai-fix, part A): built and applied to copies only; nobody has played it. Nothing went to the Compendium.

# LIVE (on-the-fly) REMATCH and FACILITYHACKMONS for the Gen 4-5 hacks

Owner ruling 2026-12-02 ~16:20: hackmons teams are made on the fly, as MultiBot does, in every game. Lane W3 did this for
the retail Gens 4-5 games; this folder does it for the five Gen 4-5 hacks on this machine, over lane H1's builds:
Following Renegade Platinum 2.0 (`frp`), Blaze Black 2 Redux 1.4.1 (`bb2r`, `bb2r-evless`) and Volt White 2 Redux 1.4.1
(`vw2r`, `vw2r-evless`). Each key comes twice: `<key>+pieces` (default, over R8c's base-pieces build) and `<key>`
(over the hack's Un-Nerf build), as in lanes R8c and H1.

## The switches
- Blocks: `h1_gen4.py` / `h1_gen5.py` (copies of lane H1's), `BLOCKS` list at the top, one line per block, all on.
- Source: `gen4/live_hack4.py` / `gen5/live_hack5.py`, `SOURCE = "LIVE"` at the top (or `--source LIVE|POOL`).
  - **LIVE** (default): the team/set is generated in the game when the game reads it (lane W3's wiring: reader literal ->
    `lg_hook` in the ITCM cave, seeded from the game's own MT), by the shared generator `rematch/livegen` (linked unchanged)
    with a table built from **the hack's own data**.
  - **POOL**: lane H1's build byte for byte (full builds and every add-on equal by SHA-1: `logs/index.txt`).

## The hack's own table (`tools/gen_tables.py`, a copy of the shared gen_tables.py + a from-ROM source, `build_rom()`)
The hacks change base stats, types, abilities, evolutions and move data, replace moves outright, and add the Fairy type.
The table is built at build time from the ROM being patched:
- species: personal NARC (stats, types, abilities incl. Redux hidden), evolution NARC (fully evolved = no evolution to an
  available species);
- moves: every move of the move NARC (power, type, accuracy, category, priority) under its ROM name from the move-name text;
  replaced moves (FRP 11, Redux 26: e.g. Submission -> Play Rough) take their flags from the Showdown entry of the new name
  (gen9 snapshot when newer), old spellings fall back to the move of that number; variable-power (0/1) moves count as 0;
- types and chart: Fairy where the hack has it (FRP type 9, the old ???; Redux type 17); FRP's chart is the hack's pair list
  + nibble table in ov16 (decoded and checked against retail: only Ghost/Dark->Steel and the Fairy pairs differ); Redux's is the
  18x18 matrix in ov167;
- species, ability and item ids come from the Showdown snapshot / idtables, as in the shared generator.
Tables: `gen{4,5}/build/tables/<key>-<sha12>.lgt` (+ `.names.json`); the file and its source report are in each LIVE `addons.json` (`live_table`).

## Outputs
- `out-live/<key>/` (default) and `out-pool/<key>/`: all-blocks ROM, add-ons (`*.addon-<blocks>.bps`), `addons.json`
  (round 7 shape + `source`, `source_switch`, `live_table`), `caps-signatures.json` (rows carry `variant`: `LIVE` for the
  LIVE-only rows, `LIVE,POOL` for the rest), README (first line UNTESTED DRAFT), SHA1SUMS.
- `index.json`, merged `caps-signatures.json` (LIVE folders), `logs/index.txt`.
- Gates: `gate_live_hack4.py` / `gate_live_hack5.py LIVE|POOL <keys>` through `results-logs/slot2.sh` (logs in `logs/`).
- Host check: `tools/dump_live.py` + `tools/uc_test.py` (copies of W3's), driven by `logs/uc/run_uc.sh`; result `logs/uc_test.txt`.

## Applier rules (unchanged from R8c/H1/W3)
Positional BPS; stack in any order (skip source/target CRC when stacking); Redux: pad the base with 0xFF to `pad_base_to`;
use the combined add-on when `conflicts` lists blocks; FACILITY255 requires LEVEL255. Use POOL for link multi (two consoles
generate independently); a reset mid-challenge regenerates the saved set numbers (RAM cache).
