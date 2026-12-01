# Gen 6 - Pokemon Omega Ruby / Alpha Sapphire: post-game draft (Azahar mods)
**UNTESTED DRAFT (2026-12-01): written and built, never played. Do not use on a save you care about; keep a backup.**

The patch tool ran to the end for all eight Gen 6-7 games (10 builds, 0 refused) and the reset table JSON parses.
Every hook site was checked by its instruction bytes before patching. Nothing was played or run in an emulator.

**Base:** the code patch is the current Un-Nerf `exefs/code.ips` of the folder one up (`azahar-mods/<title id>/all/`,
same SHA-1 as listed below) plus a small code cave. The `romfs_ext/*.ips` files are byte-identical copies of the
Un-Nerf ones one folder up, so each LayeredFS folder here is the complete Un-Nerf plus post-game for version 1.0 of the
game only (no update installed). Two variants: `all` and `no-forced-events` (without the forced Eon Ticket flag).

## What it does after the Champion (event flag 2720)

The cave hooks the game's SetEventFlag and CheckEventFlag (and, in Gen 7, SetEventWork). After the Champion it drops
writes to the flags on the recur list and reads them as not set, so the encounter or gift is offered again. Before the
Champion the cave does nothing.

- **Recurring encounters** (65 flags per game): the cave and Mirage spot legendaries (Groudon or Kyogre, Ho-Oh or
  Lugia, Palkia or Dialga, Tornadus or Thundurus, Landorus, Reshiram or Zekrom, the beasts, the Swords of Justice,
  Kyurem, the lake trio, Cresselia, Giratina, Heatran, the Regis and Regigigas, Spiritomb), the Southern Island Lati
  and the Sky Pillar Deoxys, the New Mauville Voltorbs, the hideout Electrodes and the invisible Kecleon.
- **Gifts repeat with no limit** after the Champion: Castform, Beldum, the Wynaut and Togepi eggs, Camerupt, Sharpedo.
- **Eon Ticket**: the `all` variant forces "Received Eon Ticket" (flag 3010) to read as set and the Southern Island
  Lati's flags to read clear. The `no-forced-events` variant leaves the ticket to the save side.

## Files

| File | Game | What |
|---|---|---|
| `azahar-mods/all/000400000011C400/` | Omega Ruby | LayeredFS folder: `exefs/code.ips` (Un-Nerf + post-game, from clean code) and the Un-Nerf `romfs_ext/*.ips` files unchanged |
| `postgame-only/all/OR_000400000011C400.postgame.on-unnerf.code.ips` | Omega Ruby | the post-game part only, applies to the Un-Nerf code |
| `azahar-mods/no-forced-events/000400000011C400/` | Omega Ruby | LayeredFS folder: `exefs/code.ips` (Un-Nerf + post-game, from clean code) and the Un-Nerf `romfs_ext/*.ips` files unchanged |
| `postgame-only/no-forced-events/OR_000400000011C400.postgame.on-unnerf.code.ips` | Omega Ruby | the post-game part only, applies to the Un-Nerf code |
| `azahar-mods/all/000400000011C500/` | Alpha Sapphire | LayeredFS folder: `exefs/code.ips` (Un-Nerf + post-game, from clean code) and the Un-Nerf `romfs_ext/*.ips` files unchanged |
| `postgame-only/all/AS_000400000011C500.postgame.on-unnerf.code.ips` | Alpha Sapphire | the post-game part only, applies to the Un-Nerf code |
| `azahar-mods/no-forced-events/000400000011C500/` | Alpha Sapphire | LayeredFS folder: `exefs/code.ips` (Un-Nerf + post-game, from clean code) and the Un-Nerf `romfs_ext/*.ips` files unchanged |
| `postgame-only/no-forced-events/AS_000400000011C500.postgame.on-unnerf.code.ips` | Alpha Sapphire | the post-game part only, applies to the Un-Nerf code |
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
| Omega Ruby | `000400000011C400` | all | `f0a007360be0e6ea096bb0518cef52c93cf4e165` | `c671ee6b2aa6660d19174ef70e8b829273f40e4a` | `c1ce1f28d32e8a7a4d57f4a8c5fc35d72278f01e` |
| Omega Ruby | `000400000011C400` | no-forced-events | `f0a007360be0e6ea096bb0518cef52c93cf4e165` | `c671ee6b2aa6660d19174ef70e8b829273f40e4a` | `90a52556b1b7e2c46364d99e74e5674966b81748` |
| Alpha Sapphire | `000400000011C500` | all | `8819d013d63a184d01954eed2f30eea68b9582c5` | `3f8b044ac47ccaef37ff3ac6ecdcee832ec630a7` | `8af7f1ae0fe91e0814b8e6fde51c1255ab2cf32c` |
| Alpha Sapphire | `000400000011C500` | no-forced-events | `8819d013d63a184d01954eed2f30eea68b9582c5` | `3f8b044ac47ccaef37ff3ac6ecdcee832ec630a7` | `8844f0fb339c6242250943c69d5dd88a68a10480` |

## Known uncertainties and things not written (from the build report)

- The design assumes the zone loader and scripts decide whether a Pokemon appears through CheckEventFlag and record it
  through SetEventFlag. Where a script reads or sets those bits another way, that encounter will not recur.
- Right after a capture, with the captured flag dropped, a post-battle script might loop the battle or show the "fled"
  text.
- Gifts on the list repeat with no limit on each talk after the Champion.
- Eon Ticket: it is not known whether Southern Island checks flag 3010, the item or the event magic. If the `all`
  variant misbehaves, use `no-forced-events` with the save-side card.
- Step-triggered encounters such as the Kecleon may loop on the spot after a capture.
- The cave sits in the zero padding after the code section, inside the mapped page.
- Only the clean v1.0 code is covered: not the later versions' Un-Nerf code and not the ROM hacks.
- Not written: in-world event Pokemon (they stay on the Wonder Card route documented in the JSON), the Magearna QR code
  check, story-woven encounters (listed as excluded in the JSON with reasons).
