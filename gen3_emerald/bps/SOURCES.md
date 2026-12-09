# Emerald_UnNerf_Full: the whole-ROM forms of the default patch

Since 2026-12-08 `Emerald_UnNerf_Full.bps`, `Emerald_UnNerf_Full.nocomp.xdelta` (this folder) and
`../Emerald_UnNerf_Full.xdelta` give the same ROM as `../3_Emerald_Full_Hackmons_v3.ips`: the current default,
with every feature listed in `../README.md`. Before that they gave a rebuilt decomp image with the Deoxys forms
and none of the 2026-12-08 features; those three files are kept unchanged in `deoxys-forms-before-20261208/`.

| | name | size | SHA-1 | CRC32 |
|---|---|---|---|---|
| source | `Pokemon - Emerald Version (USA, Europe).gba` (No-Intro) | 16777216 | `f3ae088181bf583e55daf962a92bb46f4f1d07b7` | `1F1C08FB` |
| target | default Un-Nerf Emerald | 16777216 | `7fbeb1e36fc33abc081fd34cfdd1659ac40ba513` | `C2DB7B1A` |

Files:

* `Emerald_UnNerf_Full.bps`: BPS, no metadata block. Refuses any ROM whose CRC32 is not `1F1C08FB`.
* `Emerald_UnNerf_Full.nocomp.xdelta`: VCDIFF without secondary compression.
* `../Emerald_UnNerf_Full.xdelta`: VCDIFF with DJW secondary compression (needs an xdelta3 that has it).

Commands (xdelta3 3.0.11):

```
xdelta3 -e -S none -s "Pokemon - Emerald Version (USA, Europe).gba" <target> Emerald_UnNerf_Full.nocomp.xdelta
xdelta3 -e -S djw -s "Pokemon - Emerald Version (USA, Europe).gba" <target> ../Emerald_UnNerf_Full.xdelta
xdelta3 -d -s "Pokemon - Emerald Version (USA, Europe).gba" Emerald_UnNerf_Full.nocomp.xdelta out.gba
```

All three were applied to the No-Intro dump and gave `7fbeb1e3...`.
