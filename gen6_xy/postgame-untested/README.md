# Gen 6 - Pokemon X / Y: post-game draft (Azahar mods)
**UNTESTED DRAFT (2026-12-01): written and built, never played. Do not use on a save you care about; keep a backup.**

The patch tool ran to the end for all eight Gen 6-7 games (10 builds, 0 refused) and the reset table JSON parses.
Every hook site was checked by its instruction bytes before patching. Nothing was played or run in an emulator.

**Base:** the code patch is the current Un-Nerf `exefs/code.ips` of the folder one up (`azahar-mods/<title id>/v1.0/all/`,
same SHA-1 as listed below) plus a small code cave. The `romfs_ext/*.ips` files are byte-identical copies of the
Un-Nerf ones one folder up, so each LayeredFS folder here is the complete Un-Nerf plus post-game for version 1.0 of the
game only (no update installed). One variant (`all`).

## What it does after the Champion (event flag 2640)

The cave hooks the game's SetEventFlag and CheckEventFlag (and, in Gen 7, SetEventWork). After the Champion it drops
writes to the flags on the recur list and reads them as not set, so the encounter or gift is offered again. Before the
Champion the cave does nothing.

- **Recurring encounters** (7 flags): Zygarde and Mewtwo (captured or defeated) and the Route 7 Snorlax come back;
  the Lucario gift can be received again.
- The other two X/Y legendary birds and the roamer live in the roamer save block, not in flags, so the game patch does
  not cover them; `source/gen67-reset-table.json` has the save-side recipe for the app.

## Files

| File | Game | What |
|---|---|---|
| `azahar-mods/all/0004000000055D00/` | Pokemon X | LayeredFS folder: `exefs/code.ips` (Un-Nerf + post-game, from clean code) and the Un-Nerf `romfs_ext/*.ips` files unchanged |
| `postgame-only/all/X_0004000000055D00.postgame.on-unnerf.code.ips` | Pokemon X | the post-game part only, applies to the Un-Nerf code |
| `azahar-mods/all/0004000000055E00/` | Pokemon Y | LayeredFS folder: `exefs/code.ips` (Un-Nerf + post-game, from clean code) and the Un-Nerf `romfs_ext/*.ips` files unchanged |
| `postgame-only/all/Y_0004000000055E00.postgame.on-unnerf.code.ips` | Pokemon Y | the post-game part only, applies to the Un-Nerf code |
| `source/src/gen67_postgame.s` | all | the ARM cave code shared by all eight games |
| `source/tools/` | | `build_postgame.py` (the patch tool), `gen67_defs.py` (hook addresses, flag lists), `make_reset_table.py`, `extract_code.py`, locator and disassembler helpers |
| `source/lists/` | | the generated flag lists per game |
| `source/manifest.json`, `source/build.sh` | | hooks, cave addresses, SHA-1s of every build |
| `source/gen67-reset-table.json` | | the save-side reset table for all eight games (for the app's reset button); every row untested |

## Input (exact), how to apply, output

Copy the folder for your game's title id to Azahar's `load/mods/` (so that `load/mods/<title id>/exefs/code.ips`
exists), replacing the Un-Nerf folder if you had one. The game must be version 1.0.

| Game | Title id | Variant | Clean 1.0 code.bin SHA-1 (decompressed) | Un-Nerf code.ips SHA-1 (base) | Patched code SHA-1 |
|---|---|---|---|---|---|
| Pokemon X | `0004000000055D00` | all | `cee48dc75e0711de439954f34158fa42281234e2` | `82ecc31f615f409ed697f4d894a5f53ddfb5d0ce` | `b74a32e00ed1066d7ead063055dec4339459c559` |
| Pokemon Y | `0004000000055E00` | all | `4a0c0b79fdfa68d383cf55eca1969b6a7e0316bf` | `82ecc31f615f409ed697f4d894a5f53ddfb5d0ce` | `478efbda495a0d254359849bdbfd498d32d51ccf` |

## Known uncertainties and things not written (from the build report)

- The design assumes the zone loader and scripts decide whether a Pokemon appears through CheckEventFlag and record it
  through SetEventFlag. Where a script reads or sets those bits another way, that encounter will not recur.
- Right after a capture, with the captured flag dropped, a post-battle script might loop the battle or show the "fled"
  text.
- Gifts on the list repeat with no limit on each talk after the Champion.
- X/Y Snorlax: Route 7 is blocked again after the Champion; the Poke Flute must stay in the bag.
- X/Y has only 84 bytes left after the cave.
- The cave sits in the zero padding after the code section, inside the mapped page.
- Only the clean v1.0 code is covered: not the later versions' Un-Nerf code and not the ROM hacks.
- Not written: in-world event Pokemon (they stay on the Wonder Card route documented in the JSON), the Magearna QR code
  check, story-woven encounters (listed as excluded in the JSON with reasons).
