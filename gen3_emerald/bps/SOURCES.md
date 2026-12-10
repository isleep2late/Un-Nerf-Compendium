# Emerald_UnNerf_Full: the whole-ROM forms of the default patch

`Emerald_UnNerf_Full.bps` gives the same ROM as `../3_Emerald_Full_Hackmons_v3.ips`: the current default (rebuilt on
2026-12-09), with every feature listed in `../README.md`. The two xdelta forms below were made for the 2026-12-08
build (`7fbeb1e3...`) and are now in `history/gen3_emerald/`; they do not give the current default. Before that they gave a rebuilt decomp image with the Deoxys forms
and none of the 2026-12-08 features; those three files are kept unchanged in `deoxys-forms-before-20261208/`.

| | name | size | SHA-1 | CRC32 |
|---|---|---|---|---|
| source | `Pokemon - Emerald Version (USA, Europe).gba` (No-Intro) | 16777216 | `f3ae088181bf583e55daf962a92bb46f4f1d07b7` | `1F1C08FB` |
| target | default Un-Nerf Emerald (2026-12-09) | 16777216 | `3914e4efc37312ab51d8b075024b2c6279c6ab4c` | `ED414F41` |

Files:

* `Emerald_UnNerf_Full.bps`: BPS, no metadata block. Refuses any ROM whose CRC32 is not `1F1C08FB`.
* `history/gen3_emerald/bps/Emerald_UnNerf_Full.nocomp.xdelta` (2026-12-08 build): VCDIFF without secondary compression.
* `history/gen3_emerald/Emerald_UnNerf_Full.xdelta` (2026-12-08 build): VCDIFF with DJW secondary compression (needs an xdelta3 that has it).

Commands used for the two xdelta forms on 2026-12-08 (xdelta3 3.0.11):

```
xdelta3 -e -S none -s "Pokemon - Emerald Version (USA, Europe).gba" <target> Emerald_UnNerf_Full.nocomp.xdelta
xdelta3 -e -S djw -s "Pokemon - Emerald Version (USA, Europe).gba" <target> ../Emerald_UnNerf_Full.xdelta
xdelta3 -d -s "Pokemon - Emerald Version (USA, Europe).gba" Emerald_UnNerf_Full.nocomp.xdelta out.gba
```

On 2026-12-08 all three were applied to the No-Intro dump and gave `7fbeb1e3...` (target CRC32 `C2DB7B1A`). On 2026-12-09 the
BPS was rebuilt: applied to the No-Intro dump it gives `3914e4ef...` (CRC32 `ED414F41`), the same ROM as the IPS.
