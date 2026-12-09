# Gen 3 - Pokemon Ruby / Sapphire (rev 0): post-game draft
**UNTESTED DRAFT: built, booted on an emulator, never played. Do not use on a save you care about; keep a backup.**

Emulator check (2026-12-08, mGBA core, wave 3 item 12), Ruby and Sapphire each, on both the published-patch line and
the in-place pipeline line: the q3 build boots a real save to the overworld. On a warp after the Champion flag (0x804)
is set, three regeneration flags (0x44E, 0x443, 0x414) are cleared; before the Champion they stay set, and the same
warp on the build without the post-game leaves them set. Also run with the default add-ons (LEVEL255, EVTOTAL,
FACILITY255, FACILITYHACKMONS, REMATCH, PCEVENTS) stacked under the post-game; the add-ons and the post-game change no
byte in common. Only the regeneration trigger was checked here; the roamer, Steven, the Cave of Origin battle and Mirage
Island were not run.

2026-12-08, on the take-all defaults (Ruby b34f584d, Sapphire 8964b37f): every regen flag comes back after the Champion
and none before (123 flags each; the build without the post-game clears none). The Hall of Fame Eon Ticket was run in
mGBA by calling the patched Hall of Fame script, which replaces the game's own call at 0x15BC24: the ticket goes to the
key pocket once and is not given again, a full key pocket gives none and leaves the flag clear so the next Hall of Fame
gives it, and a ticket in the PC counts as owned. Tools in `block-sources/shared/postgame-verify/gen3`.

The post-game alone is one IPS that fits on four bases (both Un-Nerf lines, with or without the choices); see Files.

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

| File | Applies to | Output SHA-1 |
|---|---|---|
| `q3/Ruby_Postgame_over_UnNerf_Choices.ips` | Ruby Un-Nerf with all choices, published line `245e393bc9c7...` | `ae3280e8737216a42ecf356b6e32a24d712cec8a` |
| the same file | Ruby Un-Nerf with all choices, pipeline line `c50271f1242e...` | `26280bcaeda75db465ee46e36e4432df8e78dd9e` |
| `Ruby_Postgame_over_UnNerf.ips` (same bytes) | clean + `../Ruby_UnNerf.ips` (`3875e1f705d9...`) | `26ec674866f32f0e3f7a54584fd86af57258a1dc` |
| `q3/Ruby_UnNerf_Postgame.ips` | clean Ruby (published Un-Nerf + choices + post-game) | `ae3280e8737216a42ecf356b6e32a24d712cec8a` |
| `q3/Ruby_UnNerf_Postgame_pipeline.ips`, `q3/bps/Ruby_UnNerf_Postgame_inplace.bps` | clean Ruby (pipeline line) | `26280bcaeda75db465ee46e36e4432df8e78dd9e` |
| `Ruby_UnNerf_Postgame.ips` | clean Ruby (published Un-Nerf + post-game, no choices) | `26ec674866f32f0e3f7a54584fd86af57258a1dc` |
| `q3/Sapphire_Postgame_over_UnNerf_Choices.ips` | Sapphire Un-Nerf with all choices, published line `f196b4dfc58d...` | `509c7616b0b88b223fc97554b7aef3c26f49a93c` |
| the same file | Sapphire Un-Nerf with all choices, pipeline line `d98921f1001b...` | `b1513b6252d79d1605d111ae3c48d30a8be04cb4` |
| `Sapphire_Postgame_over_UnNerf.ips` (same bytes) | clean + `../Sapphire_UnNerf.ips` (`a6cc34bba095...`) | `0c4caeb6c61496a23d7b427b50b96756b3dd7c9f` |
| `q3/Sapphire_UnNerf_Postgame.ips`, `q3/Sapphire_UnNerf_Postgame_pipeline.ips`, `Sapphire_UnNerf_Postgame.ips` | clean Sapphire | as for Ruby |
| `*_live.ips`, `*_pipeline.ips` and `bps/` directly in this folder | | the 2026-12-03 files, kept; the catalog lists their outputs |
| `superseded-20261201/*_Postgame_over_PipelineUnNerf.ips` | an old pipeline build (`b63f5482...` / `a2f193b7...`) that no current file produces | kept for history, not for use |
| `source/` | | the cave code and builder; `source/*-report.json` still names the old `b63f5482...` base |

Every row above was applied to its input on 2026-12-08 and gave the listed SHA-1.

## Input (exact)

| Game | Clean input | Input SHA-1 | Input CRC32 |
|---|---|---|---|
| Ruby | `Pokemon - Ruby Version (USA).gba` (rev 0) | `f28b6ffc97847e94a6c21a63cacf633ee5c8df1e` | `f0815ee7` |
| Sapphire | `Pokemon - Sapphire Version (USA).gba` (rev 0) | `3ccbbd45f8553c36463f13b938e833f652b793e4` | `554dedc4` |

IPS files do not check the input; check your dump's SHA-1 first. Rev 1 and rev 2 are not supported. The LEVEL255
add-on is a BPS, so apply it before the post-game IPS.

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
