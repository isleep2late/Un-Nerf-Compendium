# Gen 7 - Pokemon Sun / Moon: post-game draft (Azahar mods)
**UNTESTED DRAFT (2026-12-01): written and built, never played. Do not use on a save you care about; keep a backup.**

The patch tool ran to the end for all eight Gen 6-7 games (10 builds, 0 refused) and the reset table JSON parses.
Every hook site was checked by its instruction bytes before patching. Nothing was played or run in an emulator.

**Base:** the code patch is the current Un-Nerf `exefs/code.ips` of the folder one up (`azahar-mods/<title id>/v1.0/all/`,
same SHA-1 as listed below) plus a small code cave. The `romfs_ext/*.ips` files are byte-identical copies of the
Un-Nerf ones one folder up, so each LayeredFS folder here is the complete Un-Nerf plus post-game for version 1.0 of the
game only (no update installed). One variant (`all`).

## What it does after the Champion (event flag 3100)

The cave hooks the game's SetEventFlag and CheckEventFlag (and, in Gen 7, SetEventWork). After the Champion it drops
writes to the flags on the recur list and reads them as not set, so the encounter or gift is offered again. Before the
Champion the cave does nothing.

- **Tapu Koko, Lele, Bulu and Fini** go back to "battleable" after they were defeated or captured.
- **Gifts repeat with no limit** after the Champion: Cosmog, Type: Null, Porygon, Aerodactyl, the Eevee egg, and the
  Magearna flag (the QR constant check is still needed; that row is off by default in the reset table).

## Files

| File | Game | What |
|---|---|---|
| `azahar-mods/all/0004000000164800/` | Sun | LayeredFS folder: `exefs/code.ips` (Un-Nerf + post-game, from clean code) and the Un-Nerf `romfs_ext/*.ips` files unchanged |
| `postgame-only/all/S_0004000000164800.postgame.on-unnerf.code.ips` | Sun | the post-game part only, applies to the Un-Nerf code |
| `azahar-mods/all/0004000000175E00/` | Moon | LayeredFS folder: `exefs/code.ips` (Un-Nerf + post-game, from clean code) and the Un-Nerf `romfs_ext/*.ips` files unchanged |
| `postgame-only/all/M_0004000000175E00.postgame.on-unnerf.code.ips` | Moon | the post-game part only, applies to the Un-Nerf code |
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
| Sun | `0004000000164800` | all | `271b0c77432c339fdd6086475646a9a00586214e` | `56695ffca728011eaf3a37d8f938801c0b82b879` | `5c2d1e558e5939027b1d044d8322a1ec35856ed0` |
| Moon | `0004000000175E00` | all | `90b2a20adcf67a0508f7380381e4f32b2d9255d3` | `56695ffca728011eaf3a37d8f938801c0b82b879` | `07e33c4c343ae617a6362a69f82b0fc91a35c7bd` |

## Known uncertainties and things not written (from the build report)

- The design assumes the zone loader and scripts decide whether a Pokemon appears through CheckEventFlag and record it
  through SetEventFlag. Where a script reads or sets those bits another way, that encounter will not recur.
- Right after a capture, with the captured flag dropped, a post-battle script might loop the battle or show the "fled"
  text.
- Gifts on the list repeat with no limit on each talk after the Champion.
- The Gen 7 work rewrite assumes the PKHaX index equals the game's work id minus 0x4000 (matches the disassembly).
- The cave sits in the zero padding after the code section, inside the mapped page.
- Only the clean v1.0 code is covered: not the later versions' Un-Nerf code and not the ROM hacks.
- Not written: in-world event Pokemon (they stay on the Wonder Card route documented in the JSON), the Magearna QR code
  check, story-woven encounters (listed as excluded in the JSON with reasons).
