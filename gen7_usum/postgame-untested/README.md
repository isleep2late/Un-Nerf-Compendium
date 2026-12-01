# Gen 7 - Pokemon Ultra Sun / Ultra Moon: post-game draft (Azahar mods)
**UNTESTED DRAFT (2026-12-01): written and built, never played. Do not use on a save you care about; keep a backup.**

The patch tool ran to the end for all eight Gen 6-7 games (10 builds, 0 refused) and the reset table JSON parses.
Every hook site was checked by its instruction bytes before patching. Nothing was played or run in an emulator.

**Base:** the code patch is the current Un-Nerf `exefs/code.ips` of the folder one up (`azahar-mods/<title id>/all/`,
same SHA-1 as listed below) plus a small code cave. The `romfs_ext/*.ips` files are byte-identical copies of the
Un-Nerf ones one folder up, so each LayeredFS folder here is the complete Un-Nerf plus post-game for version 1.0 of the
game only (no update installed). One variant (`all`).

## What it does after the Champion (event flag 4060)

The cave hooks the game's SetEventFlag and CheckEventFlag (and, in Gen 7, SetEventWork). After the Champion it drops
writes to the flags on the recur list and reads them as not set, so the encounter or gift is offered again. Before the
Champion the cave does nothing.

- **Recurring encounters** (42 flags in Ultra Sun, 43 in Ultra Moon): the Ultra Wormhole and Island legendaries
  (birds, Mewtwo, beasts, Ho-Oh or Lugia, the Regis, Latios or Latias, Groudon or Kyogre, Rayquaza, the lake trio,
  Dialga or Palkia, Heatran or Regigigas, Giratina, Cresselia, the Swords of Justice, the genies, Reshiram or Zekrom,
  Kyurem, Xerneas or Yveltal), Solgaleo/Lunala on Mahalo Trail (high risk, see below), Necrozma on Mount Lanakila,
  Blacephalon or Stakataka, the Hau'oli Bewear, the Route 14 Frillish (and Route 15 Sandygast in Ultra Moon).
- **Tapus and Zygarde** go back to "battleable".
- **Gifts repeat with no limit**: Cosmog, Type: Null, Poipole, Porygon, Aerodactyl, the Eevee egg; Magearna and the
  Partner Cap Pikachu flags (QR constant still needed; those rows are off by default in the reset table).

## Files

| File | Game | What |
|---|---|---|
| `azahar-mods/all/00040000001B5000/` | Ultra Sun | LayeredFS folder: `exefs/code.ips` (Un-Nerf + post-game, from clean code) and the Un-Nerf `romfs_ext/*.ips` files unchanged |
| `postgame-only/all/US_00040000001B5000.postgame.on-unnerf.code.ips` | Ultra Sun | the post-game part only, applies to the Un-Nerf code |
| `azahar-mods/all/00040000001B5100/` | Ultra Moon | LayeredFS folder: `exefs/code.ips` (Un-Nerf + post-game, from clean code) and the Un-Nerf `romfs_ext/*.ips` files unchanged |
| `postgame-only/all/UM_00040000001B5100.postgame.on-unnerf.code.ips` | Ultra Moon | the post-game part only, applies to the Un-Nerf code |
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
| Ultra Sun | `00040000001B5000` | all | `d05602171c1854f4c6d33c28589689f52f56c4cd` | `c3cd2fb654e09d68c03ec60cb142b60dace1842e` | `63b79a128abe74c32a7d62a90a06e1f86f64d822` |
| Ultra Moon | `00040000001B5100` | all | `46be5f8a8502a8b2e494f8be394ef275c0fc406c` | `e6b105810c1e79f8c1e1ee47b5428061b7670bf5` | `287a034c3f497a012d951c322601f673b1ee22f5` |

## Known uncertainties and things not written (from the build report)

- The design assumes the zone loader and scripts decide whether a Pokemon appears through CheckEventFlag and record it
  through SetEventFlag. Where a script reads or sets those bits another way, that encounter will not recur.
- Right after a capture, with the captured flag dropped, a post-battle script might loop the battle or show the "fled"
  text.
- Gifts on the list repeat with no limit on each talk after the Champion.
- Solgaleo/Lunala on Mahalo Trail (flag 1627) is high risk: Lillie's scene may replay.
- The Gen 7 work rewrite assumes the PKHaX index equals the game's work id minus 0x4000.
- The Magearna and Cap Pikachu rows overlap the QR route; they are off by default.
- The cave sits in the zero padding after the code section, inside the mapped page.
- Only the clean v1.0 code is covered: not the later versions' Un-Nerf code and not the ROM hacks.
- Not written: in-world event Pokemon (they stay on the Wonder Card route documented in the JSON), the Magearna QR code
  check, story-woven encounters (listed as excluded in the JSON with reasons).
