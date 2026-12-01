# Gen 1 - Pocket Monsters Pikachu (Japanese Yellow, Rev 0 to 3): post-game draft (build 8)
**UNTESTED DRAFT (2026-12-01): written and built, never played. Do not use on a save you care about; keep a backup.**

Status: an automated emulator suite passed, but no person has played this build. The build 8 suite gave 1764 PASS,
0 FAIL, 0 tracebacks on all four revisions (the glitch tests were re-run after two test-only fixes: a Pidgeotto
Whirlwind timing retry, and a corrected "favourite list shown" signal). There are no known red rows. Both source diffs
rebuild all four ROMs byte for byte from fresh trees. Japanese text is kept; there is no English form.

These patches are **complete Un-Nerf builds from the clean dump**, not add-ons: they contain everything in the tested
beta one folder up plus the later builds up to 8. Apply them to a clean dump instead of the beta patch.

## What it adds after the Champion

- **Battle Professor Oak**, **Route 1 side grass**, the **post-game areas** and **regenerating items** (one-copy TMs,
  RARE CANDY and vitamin balls, all 8 gym leader TMs, Giovanni's TM27).
- **Master Ball** again on each Silph Co. 11F entry (full bag: the president's own no-room text, nothing given).
- **Legendaries and both Snorlax** come back on each map entry: Zapdos, Moltres, Mewtwo, Articuno, Route 12 and
  Route 16 Snorlax. Skipped on the map reload after a battle.
- **Glitch City** through Bill's two capsules at (1,2) and (6,2), from any facing (Champion, Bill helped, a FLY user).
  YES runs the native cell separator and warps to Route 14 (119,119); NO does nothing. Bill's PC is fully native.
- **MissingNo.** (index $56, けつばん) in Glitch City, always eligible. After the Champion a substitute header gives
  it Bird/Normal, 33/136/0/29/6, Water Gun, Water Gun, Sky Attack, the Kabutops-fossil pictures; its Pokedex-flag
  writes are skipped, so the 6th bag item, Cubone's seen flag and the Hall of Fame stay intact.

No save fields and no text were added.

## Files

| File | Rev | What |
|---|---|---|
| `Pikachu_UnNerf.ips`, `bps/Pikachu_UnNerf.bps` | 0 | IPS 4344 bytes (55 records), BPS 4309 bytes |
| `Pikachu11_UnNerf.ips`, `bps/Pikachu11_UnNerf.bps` | 1 | IPS 4345 bytes, BPS 4324 bytes |
| `Pikachu12_UnNerf.ips`, `bps/Pikachu12_UnNerf.bps` | 2 | IPS 4345 bytes, BPS 4327 bytes |
| `Pikachu13_UnNerf.ips`, `bps/Pikachu13_UnNerf.bps` | 3 | IPS 4334 bytes, BPS 4309 bytes |
| `source/pokeyellow-jp_f282e72a_unnerf.diff` | | full diff against the pokeyellow-jp disassembly at f282e72a |
| `source/postgame_build8_vs_build7.diff` and the other `*_vs_*.diff` | | the change of each build |
| `source/tools/` | | `build.sh`, `diffcheck.sh`, `fixsizes.py` |

## Input (exact), how to apply, output

| Rev | Input SHA-1 | Input CRC32 | Output SHA-1 | Output CRC32 |
|---|---|---|---|---|
| 0 | `1fb6c264e950d97ce3fd99b347e485b2150df4ff` | `4ec85504` | `7cab2b226f6c7dd6989e287750bfab52bc6104c1` | `f1213b27` |
| 1 | `28e4b8531ea4ea1de5a396fccb0cfba51b06b149` | `a2545d33` | `a3d3c30f4b3e9289a3ba1e7bcf70785c38c16dfc` | `e340a665` |
| 2 | `91864ecdf26d1c593bde4d9ed615520eb57d5e41` | `fd3da7ff` | `7f87569abcb33cdc67eeebc3c99ed2215dc601ea` | `3c355756` |
| 3 | `a40298a8123613ee60cd7aab204d788b8425976e` | `e9e6483a` | `89092b937e0cf37db15dd32fd97281985571f51f` | `9a842960` |

The inputs are the four clean revisions of ポケットモンスター ピカチュウ (1,048,576 bytes), the same as for the beta
one folder up. Check your dump's SHA-1 first; IPS files do not check the input, BPS files refuse a wrong one.

## Known uncertainties and things not written (from the build report)

- MissingNo.'s data (stats, MEDIUM_FAST growth, empty TM/HM list) and index $56 are the builder's choice.
- Its status screen shows no picture (the game's own "Rhydon trap" for number 0) and may play Rhydon's cry; untested.
- Untested paths: the Hall of Fame with MissingNo. in the party, MissingNo. as the battle lead (back picture), trades,
  the Day Care. They are handled by construction only.
- Snorlax blocks Routes 12 and 16 again after each re-entry until the Poke Flute is played.
- Not built: ruling 13 ("all events") beyond these items; the Power Plant Voltorb/Electrode.
- The capsules also respond from the side. No person has played this build and no real hardware was used.
