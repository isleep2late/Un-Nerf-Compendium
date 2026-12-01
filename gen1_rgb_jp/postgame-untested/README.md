# Gen 1 - Pocket Monsters Midori / Ao and the Red / Green / Blue translations: post-game draft (build 9)
**UNTESTED DRAFT (2026-12-01): written and built, never played. Do not use on a save you care about; keep a backup.**

Status: an automated emulator suite passed, but no person has played this build. The build 9 suite passed 485 of
486 runs. The one red row is `ao t_glitch teleport` (the black-out case): a long battle against Ao's glitch Pokemon
`$CE` stalls at "enemy used Acid". The same battle state also stalls on build 8, so it is not new, but it could be a
real freeze in Ao's Glitch City and must be investigated before any release. A second build gave byte-identical ROMs.

These patches are **complete Un-Nerf builds**, not add-ons. They contain everything in the tested beta one folder up
(build 4) plus builds 5 to 9. Apply them to a clean input instead of the build 4 patch. As before, there is no
Japanese-text Aka patch (no clean Aka dump was available); `Aka_` files are for the English translation of Red.

## What it adds after the Champion (first Hall of Fame entry)

- **Battle Professor Oak**, **Route 1 side grass**, the **post-game areas** with level 100 encounters, and
  **regenerating items** (one-copy TMs, RARE CANDY and vitamin balls, gym leader and other TM givers, Giovanni's TM27).
- **Master Ball** again on each Silph Co. 11F entry, through the president's own text and bag-full branch.
- **Legendaries and both Snorlax** come back on each map entry: Zapdos, Moltres, Mewtwo, Articuno, Route 12 and
  Route 16 Snorlax (their hide/show, beaten and fight flags are cleared).
- **Glitch City** through Bill's two capsules (doors at (1,2) and (6,2), from below or the side): Bill helped,
  Champion, a FLY user. YES runs the native cell-separator sequence and warps to Route 14; NO does nothing. Bill's PC
  is native again.
- **MissingNo.** joins the Glitch City list (Midori `$9C`, Ao and the translations `$4F`), always eligible. Pokedex
  flag 255 is never written after the Champion (no 6th-item change, no Pokedex page), and a fixed 28-byte header gives
  it stats 33/136/0/29/6, BIRD/NORMAL, Water Gun, Water Gun, Sky Attack, the Kabutops-fossil front picture.

No save fields were added.

## Files

| File | Input | Output |
|---|---|---|
| `Midori_UnNerf.ips`, `bps/Midori_UnNerf.bps` | Midori (JP) | Midori + Un-Nerf, Japanese text |
| `Ao_UnNerf.ips`, `bps/Ao_UnNerf.bps` | Ao (JP) | Ao + Un-Nerf, Japanese text |
| `bps/Midori_UnNerf_English.bps` | Midori (JP) | Green translation + Un-Nerf |
| `bps/Ao_UnNerf_English.bps` | Ao (JP) | Blue translation + Un-Nerf |
| `Aka_UnNerf_English_from_translation.ips`, `bps/...bps` | Red translation | Red translation + Un-Nerf |
| `Midori_UnNerf_English_from_translation.ips`, `bps/...bps` | Green translation | Green translation + Un-Nerf |
| `Ao_UnNerf_English_from_translation.ips`, `bps/...bps` | Blue translation | Blue translation + Un-Nerf |
| `bps/Aka_UnNerf_English_from_USA_Red.bps` | USA Red | Red translation + Un-Nerf |
| `bps/Midori_UnNerf_English_from_USA_Blue.bps` | USA Blue | Green translation + Un-Nerf |
| `bps/Ao_UnNerf_English_from_USA_Blue.bps` | USA Blue | Blue translation + Un-Nerf |
| `source/` | | Form A source (`unnerf_jp.asm`, address includes, symbol files), the pocketrgb-en diff, the per-build diffs (`form-a-build8-to-build9.diff`, `pocketrgb-en-build8-to-build9.diff` are build 9) |
| `source/tools/` | | `build_jp.py`, `discover.py`, `missingno.py`, `regen_data.py`, `postgame_data.py`, `glitchlib.py` and the other build tools, `build.sh`, `package.sh` |

## Inputs and outputs

| Input | File | SHA-1 | CRC32 |
|---|---|---|---|
| Midori | `Pocket Monsters - Midori (Japan) (SGB Enhanced).gb` | `82c0eef40a5e2423699d9fd8ba15dfaa8b51d196` | `baeacd2b` |
| Ao | `Pocket Monsters - Ao (Japan) (SGB Enhanced).gb` | `0da501e3e5c51ab8fef55b092dcdd7e6b050e424` | `e4468d14` |
| Red translation | `Pocket Monsters - Red (English translation) [pocketrgb-en v1.0.1 5ca72647].gbc` | `782b586fc05efd6554c57d16b78e8cd84b4eba4e` | `6397684a` |
| Green translation | `Pocket Monsters - Green (English translation) [pocketrgb-en v1.0.1 5ca72647].gbc` | `3fb21280ae49d2be2dbf5db2cc246158e3742c20` | `7c46332a` |
| Blue translation | `Pocket Monsters - Blue (English translation) [pocketrgb-en v1.0.1 5ca72647].gbc` | `1552d5038d850b83b7643030f1920eeb21d5deeb` | `ee2650b3` |
| USA Red | `Pokemon - Red Version (USA, Europe) (SGB Enhanced).gb` | `ea9bcae617fdf159b045185467ae58b2e4a48b9a` | `9f7fdd53` |
| USA Blue | `Pokemon - Blue Version (USA, Europe) (SGB Enhanced).gb` | `d7037c83e1ae5b39bde3c30787637ba1d4c48ce2` | `d6da8a1a` |

| Output | SHA-1 | CRC32 |
|---|---|---|
| Midori + Un-Nerf | `159dd9c3b66464232cb90041dff31a0f964ae852` | `21b7580c` |
| Ao + Un-Nerf | `2964e4e88c460b43ca2478ade49974f0e1714a50` | `847a0565` |
| Red translation + Un-Nerf | `d9516e6f6e8d3bcdc287c48109b626400b81d331` | `8af7b9b4` |
| Green translation + Un-Nerf | `f1f71687c5875cd23b3cd813f19771b3c17a09fb` | `aa1a5dd1` |
| Blue translation + Un-Nerf | `748a396db1a6ebeba67166383cae5438d7e05fa4` | `67c1042a` |

Check your input's SHA-1 first. IPS files do not check the input; BPS files refuse a wrong input. The Japanese outputs
are 1 MiB (the input is 512 KiB). Apply with any IPS/BPS tool; the result must have the output SHA-1 above.

## Known uncertainties and things not written (from the build report)

- The Ao `$CE` stall described above.
- MissingNo.'s look, types and name are the builder's choice. The Japanese BIRD type name was not checked on screen;
  its party-menu icon (read from outside its table) and link trades are not checked.
- Only one MissingNo. index gets the fixed picture; other number-0 indexes met through the native Cinnabar/Old Man
  trick after the Champion get the flag guard but keep their own pictures.
- The flag guard ignores every flag numbered 255 after the Champion (only Pokedex flags use 255: checked in the
  translation source, assumed for the Japanese games).
- Snorlax blocks Routes 12/16 again on every entry; the Poke Flute is needed each time.
- Legendaries, Snorlax and the Master Ball are tested only at flag level; re-battle, catch and gift were not played.
- The build-time check for the legendaries' trainer flags is a weak 4-byte pattern.
- Ruling 13 ("all events") is not built here.
