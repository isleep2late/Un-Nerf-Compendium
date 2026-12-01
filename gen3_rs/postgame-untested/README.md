# Gen 3 - Pokemon Ruby / Sapphire (rev 0): post-game draft
**UNTESTED DRAFT (2026-12-01): written and built, never played. Do not use on a save you care about; keep a backup.**

Both versions are written and build (7 hook sites each, 103 flags, a 542-byte code cave at 0x086C0000). Every site's
pre-image was checked and both IPS files round-trip. Nothing was play-tested or run in an emulator.

**Base:** the post-game was built on the Un-Nerf ROMs of the Ruby/Sapphire in-place pipeline (Ruby SHA-1
`b63f54821f409c19d060f4438ea941e2b8084878`, Sapphire `a2f193b7167979973362069c7ddbc7d581da5e8b`). These are **not**
the outputs of the tested patches one folder up (`../Ruby_UnNerf.ips` gives `3875e1f7...`, `../Sapphire_UnNerf.ips`
gives `a6cc34bb...`). So do not stack anything here on the patches one folder up. Use the `*_UnNerf_Postgame.ips` files,
which go from the clean dump to that Un-Nerf build plus the post-game in one step. How that Un-Nerf build differs from
the one one folder up was not compared.

## What it does after the Champion (FLAG_SYS_GAME_CLEAR 0x804)

- **Regeneration on every map load** (103 flags): 12 single-copy TM balls, 3 HM balls, both Master Ball balls, 23
  vitamin/PP Up/Rare Candy balls and 19 hidden ones, the 8 gym leader TMs, 12 NPC TMs, 4 HM givers, Steven in Granite
  Cave, the TM46 grunt in the museum, the Southern Island Lati, the Cave of Origin legendary, Rayquaza, Regirock, Regice,
  Registeel, the hideout Electrodes, the New Mauville Voltorbs and 7 Kecleon.
- **Hall of Fame**: restarts the roaming Lati if it is no longer active, and gives the Eon Ticket with the game's own
  text if you do not own one (full bag: the game's own bag-full text, another try at the next Hall of Fame). The
  harbor then sails to Southern Island.
- **Steven** gives TM47 again after the Champion, then leaves as before.
- **Cave of Origin B4F**: after the Champion, stepping on (9,13) brings Groudon (Ruby) or Kyogre (Sapphire) down for a
  Lv 45 battle; it is back on re-entry.
- **Mirage Island** is always there, even before the Champion.

No new save fields are used.

## Files

| File | Applies to | What |
|---|---|---|
| `Ruby_UnNerf_Postgame.ips` | clean Ruby | pipeline Un-Nerf + post-game |
| `Sapphire_UnNerf_Postgame.ips` | clean Sapphire | pipeline Un-Nerf + post-game |
| `Ruby_Postgame_over_PipelineUnNerf.ips` | pipeline Un-Nerf Ruby `b63f5482...` only | post-game only |
| `Sapphire_Postgame_over_PipelineUnNerf.ips` | pipeline Un-Nerf Sapphire `a2f193b7...` only | post-game only |
| `source/src/postgame_cave.s`, `source/tools/build_postgame.py`, `source/build.sh` | | the cave code and the builder |
| `source/ruby-report.json`, `source/sapphire-report.json` | | every site's pre and post bytes, cave symbols, flag ids |

The builder links against the retail-matching pokeruby ELF files and the pret headers, which are not in this folder
(`source/ref-SOURCE.txt` says where they came from).

## Input (exact), how to apply, output

| Game | Clean input | Input SHA-1 | Input CRC32 | Output SHA-1 |
|---|---|---|---|---|
| Ruby | `Pokemon - Ruby Version (USA).gba` (rev 0) | `f28b6ffc97847e94a6c21a63cacf633ee5c8df1e` | `f0815ee7` | `88623279bde0997cfd40808fbc7ddc917067f36c` |
| Sapphire | `Pokemon - Sapphire Version (USA).gba` (rev 0) | `3ccbbd45f8553c36463f13b938e833f652b793e4` | `554dedc4` | `0bb0687d598644fb702744d88f3076622592fb87` |

IPS files do not check the input; check your dump's SHA-1 first. Rev 1 and rev 2 are not supported.

## Known uncertainties and things not written (from the build report)

- Flags are cleared on every map load, including crossing a route connection, so balls are easy to farm.
- The Kecleon come back, including those that block Routes 119 and 120; the Devon Scope is needed again.
- The Cave of Origin trigger also fires once on every entry before the Champion after the story (it only sets a
  temporary var); the move-down, weather and music of the post-game battle are untested.
- The Eon Ticket is given during the Hall of Fame scene, before the game-clear screen; not checked visually. Saves
  already past the Champion get it, and the roamer restart, only at their next Hall of Fame.
- The roamer restart runs only at the Hall of Fame. Its save offset came from comments in pokeruby, not from code.
- Steven's give line mentions the letter. The TM46 grunt gives TM46 on every talk (no received-flag check). The
  Mossdeep HM08 ball shows on every post-game entry. Hidden-item flags were taken from map names, not checked in game.
- Not written: TM13, TM29, TM24, TM43, TM27 from Cozmo, hidden TM32 (other sources exist); TM12 Taunt (Trick House
  state machine, needs an owner decision); HM02, HM08 from Steven, HM04 (story scenes); gift Pokemon; Enigma Berry,
  e-Reader content, Jirachi (no data).
