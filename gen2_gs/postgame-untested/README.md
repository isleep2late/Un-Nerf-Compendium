# Gen 2 - Pokemon Gold / Silver: post-game draft
**UNTESTED DRAFT (2026-12-01): written and built, never played. Do not use on a save you care about; keep a backup.**

Built from the pret pokegold disassembly (the build 4 Un-Nerf tree plus the post-game edits); the build passed with
no warnings. Nothing has been play-tested or run in an emulator.

These patches go **from the clean dump** to Un-Nerf build 4 plus the post-game. Apply them to a clean dump instead of
the patch one folder up, not on top of it.

## What it does after the Champion (EVENT_BEAT_ELITE_FOUR)

- **Items and gifts come back on each map entry** (69 table rows, `source/regen_rows_pokegold.tsv`): single-copy TM
  balls; HP Up, Protein, Iron, Carbos, Calcium, Rare Candy and PP Up balls and hidden items; the leader TMs and other
  TM givers; Elm's Master Ball.
- **Statics**: Lugia and Ho-Oh, the Vermilion Snorlax and the Red Gyarados come back.
- **Roaming beasts**: Raikou, Entei and Suicune are re-created (Lv 40, their start route, new DVs) when caught or
  defeated, once the beasts were released.
- **Falkner** gives TM31 only, without the Elm scene or the assistant's call. **The Route 31 man** gives TM50 once
  per visit. **Jasmine** gives TM09 Psych Up once per visit. **The Red Gyarados** is a plain Lv 30 shiny rematch.
- **Celebi in Ilex Forest (new placement)**: reading the shrine plays Celebi's cry and starts a Lv 30 battle, once per
  visit. Gold/Silver has no Celebi script or GS Ball event; this was added under the "all events yes" ruling and needs
  the owner's confirmation.

No save field is added.

## Files

| File | Game | What |
|---|---|---|
| `Gold_UnNerf_Postgame.ips` | Gold | IPS from the clean dump (33426 bytes) |
| `bps/Gold_UnNerf_Postgame.bps` | Gold | the same as a BPS (29070 bytes) |
| `Silver_UnNerf_Postgame.ips` | Silver | IPS from the clean dump (33425 bytes) |
| `bps/Silver_UnNerf_Postgame.bps` | Silver | the same as a BPS (29069 bytes) |
| `source/pokegold-postgame.diff` | | full diff against pret (includes the build 4 Un-Nerf changes) |
| `source/src/`, `source/tools/`, `source/build.sh` | | the new engine code, `apply_postgame.py`, the table generator, `mkpatch.py` |
| `source/regen_rows_pokegold.tsv`, `source/info.json` | | the generated table rows; output sizes and hashes |

## Input (exact), how to apply, output

| Game | Clean input (No-Intro) | Input SHA-1 | Input CRC32 | Output SHA-1 | Output CRC32 |
|---|---|---|---|---|---|
| Gold | `Pokemon - Gold Version (USA, Europe) (SGB Enhanced) (GB Compatible).gbc` | `d8b8a3600a465308c9953dfa04f0081c05bdcb94` | `6bde3c3e` | `bbc4e9bd225441d730785e0ab06c1f7ce0bfc5b3` | `cf2f6c60` |
| Silver | `Pokemon - Silver Version (USA, Europe) (SGB Enhanced) (GB Compatible).gbc` | `49b163f7e57702bc939d642a18f591de55d92dae` | `8ad48636` | `5c8c125554a5696a00d317bf7d08ee481e3accc8` | `51b4c24c` |

Check your dump's SHA-1 first. IPS files do not check the input; BPS files refuse a wrong input.

## Known uncertainties and things not written (from the build report)

- Patch hygiene is not met: the map-script edits shift bytes inside their banks (about 27k bytes change).
- Clearing the Ho-Oh/Lugia fought flags may have side effects in other scripts.
- Jasmine needs two talks on a visit where TM23 also came back.
- Snorlax and the Red Gyarados count as statics here; the owner may want them removed.
- The Celebi shrine battle is a new placement (see above).
- Not written: Sudowoodo (shared sprite swap), the Rocket Base Electrodes and traps, a second Red Scale, Mew, Mystery
  Gift items, buyable or prize TMs, HMs; the Union Cave Lapras already returns every Friday.
