# Gen 2 proto - Space World '97 demo: Un-Nerf draft on top of Save and Continue
**UNTESTED DRAFT (2026-12-01): written and built, never played. Do not use on a save you care about; keep a backup.**

All five ROMs build from the Save/Continue disassembly trees (one folder up), the build's byte asserts pass, and all
17 IPS and 17 BPS patches re-apply to their stated input. Nothing was run in an emulator or played. Everything here
stacks on the Save and Continue patch.

## What it changes

The demo has no Champion, so these are always on:

- **Route 23 open from the start**: one map block in Silent Hill changes from $6B to the road block $01, which also
  opens Route 23's west connection strip. Route 23's wild table is unchanged (the demo's own levels 27 to 35).
- **Gate door locked**: at (55,10) on Route 23, holding Up shows the demo's own "it's locked" text (Japanese or
  English) and steps the player back down. The warp is kept.
- **Trade evolutions**: the four trade-evolution entries (Alakazam, Machamp, Golem, Gengar) get valid 4-byte data and
  Eevee its missing terminator. These four now simply never evolve (also not in a link).
- **Debug random box** (debug builds only): picks from all 251 species instead of stopping at Suicune.
- **Shiny sparkle**: a Pokemon with all four DVs at 10 or more plays the native shiny sparkle on send-out (enemy and
  player). The demo's own Sunny, Pikachu and Hoothoot animations are kept.

Shiny hunting beyond the sparkle (DV and RNG reads) is app-side, using `source/spaceworld-addresses.json`.

## Files

Patches from the same inputs as the Save set one folder up (Save + Un-Nerf in one step), plus five `*_UnNerf_OnSave`
patches that take an already-saved ROM made with the patch one folder up. Every patch file in this folder is a BPS (no `.ips` is in the folder) and has a `bps/` twin of the same
name (BPS checks the input CRC32).

| Patch | Input | Input SHA-1 | Input CRC32 | Output SHA-1 | Output CRC32 |
|---|---|---|---|---|---|
| `SpaceWorldGold_Save_UnNerf.bps` | Gold debug build | `b1d7539a87dea81b2cff6146afaad64470d08d84` | `c2ca5626` | `cfe4935e6d99cb334ce1faddc578be8dd0108d8d` | `36881874` |
| `SpaceWorldGold_Save_UnNerf_CorrectHeader.bps` | Gold debug build, corrected header | `87fd8dbe5db39619529abcfc99e74cc5ecb8b94e` | `abbbf59f` | `cfe4935e6d99cb334ce1faddc578be8dd0108d8d` | `36881874` |
| `SpaceWorldSilver_Save_UnNerf.bps` | Silver debug build | `4c576dd4671bb1fe36c5e6d76c8909f98d739667` | `2c5732db` | `4b3fb1876f80626720507be90ee73e780773544e` | `b154e754` |
| `SpaceWorldSilver_Save_UnNerf_CorrectHeader.bps` | Silver debug build, corrected header | `51b78133bdb7b80e595014941bda5c20dac05967` | `6f7616b4` | `4b3fb1876f80626720507be90ee73e780773544e` | `b154e754` |
| `SpaceWorldGold_NonDebug_Save_UnNerf.bps` | Gold non-debug build | `6a5df1b84698168b44ca53b0df15128e4bfaad6a` | `abedd2bf` | `d8d07adea5d2f9e1fa8c9352b667a0dd3f7fbc94` | `2a31ea28` |
| `SpaceWorldGold_NonDebug_Save_UnNerf_CorrectHeader.bps` | Gold non-debug build, corrected header | `5a0cb44a053c00e7c37f6aa0d0bd8da4e3a3a185` | `6afe9180` | `d8d07adea5d2f9e1fa8c9352b667a0dd3f7fbc94` | `2a31ea28` |
| `SpaceWorldSilver_NonDebug_Save_UnNerf.bps` | Silver non-debug build | `f338dafd76619be268b4987bd2c94adb15aa9386` | `7246170a` | `ea6b024ebb55b1dba9911de23e71edc548d0b965` | `6488c7ef` |
| `SpaceWorldSilver_NonDebug_Save_UnNerf_CorrectHeader.bps` | Silver non-debug build, corrected header | `1ea711762d7fad318599904758dabba3d9390c41` | `821cbb33` | `ea6b024ebb55b1dba9911de23e71edc548d0b965` | `6488c7ef` |
| `SpaceWorldGold_Save_UnNerf_English.bps` | Gold debug build | `b1d7539a87dea81b2cff6146afaad64470d08d84` | `c2ca5626` | `7078204ef34f581deeaff319d33ddcd6e477225d` | `60ab0a06` |
| `SpaceWorldGold_Save_UnNerf_English_CorrectHeader.bps` | Gold debug build, corrected header | `87fd8dbe5db39619529abcfc99e74cc5ecb8b94e` | `abbbf59f` | `7078204ef34f581deeaff319d33ddcd6e477225d` | `60ab0a06` |
| `SpaceWorldGold_Save_UnNerf_English_FromEnglish.bps` | English translation f4abc3d (as-dumped header) | `828e911f4113db1065c79cb3ffd2c34e8bdf913c` | `0f7abcd2` | `7078204ef34f581deeaff319d33ddcd6e477225d` | `60ab0a06` |
| `SpaceWorldGold_Save_UnNerf_English_FromEnglish_CorrectHeader.bps` | English translation f4abc3d (correct header) | `dcf3507df557b2b7aff269a926e9ec446f661add` | `1b587fcf` | `7078204ef34f581deeaff319d33ddcd6e477225d` | `60ab0a06` |
| `SpaceWorldGold_UnNerf_OnSave.bps` | Gold (Japan) [Save] | `61c1067ef1f378347970078e746817deb7b7f1a7` | `2308fb74` | `cfe4935e6d99cb334ce1faddc578be8dd0108d8d` | `36881874` |
| `SpaceWorldSilver_UnNerf_OnSave.bps` | Silver (Japan) [Save] | `7393bda4ab8d2a4ac3c96ae2697dd7bd4428755e` | `9296484f` | `4b3fb1876f80626720507be90ee73e780773544e` | `b154e754` |
| `SpaceWorldGold_NonDebug_UnNerf_OnSave.bps` | Gold (Japan) (non-debug) [Save] | `d894fd10d13a245c40125347f289e10abe61f4cd` | `b2b9f59b` | `d8d07adea5d2f9e1fa8c9352b667a0dd3f7fbc94` | `2a31ea28` |
| `SpaceWorldSilver_NonDebug_UnNerf_OnSave.bps` | Silver (Japan) (non-debug) [Save] | `dca2d55c0edb7dcb5fe20eedd4ebcc30aa0523bf` | `70c8350b` | `ea6b024ebb55b1dba9911de23e71edc548d0b965` | `6488c7ef` |
| `SpaceWorldGold_English_UnNerf_OnSave.bps` | Gold (English f4abc3d) [Save] | `8d959e04bf305f41e58bdc423bee9f44efccdb1e` | `8e8eb848` | `7078204ef34f581deeaff319d33ddcd6e477225d` | `60ab0a06` |

The input names and which dump is which build are explained in the README one folder up. Check your ROM's SHA-1
first; the result must have the output SHA-1 above.

`source/`: `jp_unnerf_over_save.diff` and `en_unnerf_over_save.diff` (source diffs against the Save trees),
`patches.json` and `patch_jobs.json` (all hashes and sizes), `tools/` (`build.sh`, `audit.py`, `make_jobs.py`,
`addresses.py`) and `spaceworld-addresses.json` (RAM, SRAM and ROM addresses for the save editor and shiny tools).

## Known uncertainties and things not written (from the build report)

- The opened Silent Hill block ($01) was chosen by collision and row continuity only; nobody rendered it. An object
  ($6B, a 4x4-tile block) disappears from the town.
- The lock reuses the Lab story door check, which the shipped demo may never have run. If it fails, the gate warp
  still fires into the Route 23 gate, whose old collision lets the player walk through walls.
- The shiny sparkle (send-out parameter 1) is assumed to work for any species; a shiny Hoothoot keeps its native fade.
- The English lock sits in leftover bytes 36:7FE6-7FF4, assumed unused.
- Debug-box species 246 to 251 were never run (Leafy plays Nidorina's cry).
- English addresses in the JSON partly come from the Japanese Gold debug build (marked with a "from" field).
- A save made inside Route 23 and loaded on a ROM without this patch puts the player east of a closed wall.
- Not written: the unused Lab story replay, the cut-tree road, beach, ponds and deep routes, a "demo cleared" marker,
  giving random Pokemon after the end, the real PC in demo mode, the Heart and Poison Stones.
