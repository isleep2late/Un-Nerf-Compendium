UNTESTED DRAFT (2026-12-03): built and checked on the host only (unicorn); never run in a game, emulator or device. Nothing here goes to the Un-Nerf Compendium.

# za-q14: Pokemon Legends: Z-A, LEVEL255 and EVTOTAL (lane R4, quant14)

Game: Legends: Z-A, title 0100F43008C44000. Main build id 7222E13ECF6ADB3249B5DD5C57FA40B102245FCE. The 1.0.1 update ships the same main as 1.0.0, so one patch loads on both.

Sources:
- `extract/za` is new in this lane:
  - `exefs` comes from the 1.0.1 update NCA, through `tools/nca_exefs.py`. hactool 1.4.0 rejects that update's BKTR layout ("Invalid BKTR layout!").
  - `exefs-base` and `romfs-base` come from the 1.0.0 base, through hactool.
- The keys are read in place and never printed.
- File names come from PokeDocs ZA hash lists: 178102 of 178109 names resolved.

## Blocks
There is one `BLOCKS+=(...)` line per block in `build_za.sh`; both are on by default. Each block is its own add-on in `layers/za/<BLOCK>`, as an Atmosphere IPS32 or an emulator pchtxt.

### LEVEL255 (22 rows)
- Z-A reads every growth row through one function, `0xCF5FD0` (curve, level).
  - Its level clamp goes from 100 to 255.
  - Its row read at `0xCF6130` now branches to a stub in main's .text padding (`0x2FC7360`). The stub calls the caps lane's growth core (`caps/tools/cave.py` CORE, at `0x2FC7250`):
    - levels 0-100 read the game's own table;
    - levels past 100 follow the curve's formula (Erratic holds 40 from 121, as in the caps lane).
- These clamps and checks go from 100 to 255:
  - GetMinExp `0x90509C`;
  - the level-from-experience loop `0xD19FD0`;
  - next-level experience `0x70971C`;
  - level up by n `0xCFFA0C`/`0xCFFA90`;
  - the experience clamp `0xB2CF08`;
  - the candy screen `0x29C84D0`/`0x29C8538`/`0x29C8558`/`0x29C9428`;
  - level-raising items `0xD1C810`;
  - the top-level event `0x27973BC`.

### EVTOTAL (13 rows)
- The EV total goes from 510 to 1512 (6 × 252). The per-stat 252 cap stays.
- Rows changed:
  - the core EV add `0xCFF2B0`;
  - the "EVs full" getter `0x27389D0`;
  - the message pick `0x846920`;
  - the item checks `0x29C7B38`, `0x29C73FC`, `0x29C7418`;
  - vitamins and feathers `0xD1CA98`, `0xD1DAF0`, `0xD1DB24`, `0xD1DB2C`, `0xD1DB34`, `0xD1E088`, `0xD1E0A8`.

## Gate (`tools/test_za.py`): 10114 checks, 0 failures
- Each row's retail instruction is the expected 100 / 510 form.
- IPS32 applied to a copy equals the rows, with no stray bytes.
- Unicorn, growth reader (`0xCF60E0`..return): 6 curves × levels 0-300.
  - Retail stops at the level-100 value.
  - Patched gives the table for 0-100, then the formula up to 255, then holds.
- Unicorn, level-from-experience loop: GetMinExp is hooked to the same curve, and every boundary is checked. Retail tops out at 100; patched tops out at 255.
- Unicorn, core EV clamp: totals around 510 and 1512.

## Outputs
- `out-20261203-za-default-recipe`: the all-blocks build, with `gate.json`.
- `out-20261203-za`:
  - `layers/za/{LEVEL255,EVTOTAL}` and `layers/za/addons.json` in the round 7 shape, with proofs for 3 subsets: layered equals source, and rows equal the IPS.
  - `caps-signatures.json` (35 rows).
  - `recipes/za/*.json|pchtxt`.
  - `all-blocks-recipe/za`.
