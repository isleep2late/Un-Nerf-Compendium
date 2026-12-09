Since 2026-12-08 (unified build) all three files and `../Platinum_UnNerf_Full.xdelta` give SHA-1 `2bfb49df828b9e6ab2d154a932a8c58ef3849672`, CRC32 `6FF8D0E1`, 134217728 bytes (`../README.md`). `Platinum_UnNerf_Full.bps` takes the `c5072bf5` dump, `Platinum_UnNerf_Full.rev0.bps` the No-Intro rev 0 dump; both xdeltas decode from either. The text below is the earlier history.

# Platinum_UnNerf_Full as BPS and xdelta

Since 2026-12-08 (take-all build) `Platinum_UnNerf_Full.bps`, `../Platinum_UnNerf_Full.xdelta` and `Platinum_UnNerf_Full.nocomp.xdelta` are made from the US `Platinum.nds` dump SHA-1 `c5072bf51a5ecc51ade99d3506c023f5bac3eeb3` (CRC32 `1D8A5220`), which is the No-Intro rev 0 dump with header bytes 0x378-0x39F and 0xF80-0xFFF zeroed. Both xdeltas also decode from the No-Intro rev 0 dump to the same ROM; `Platinum_UnNerf_Full.rev0.bps` is the BPS for the rev 0 dump. Target: SHA-1 `1086d5dc4cda7206557ce8abb97deb88fa8b07cf`, CRC32 `3B347CCF`, 134217728 bytes. Rev 1 is not supported. The xdeltas were made with `-B 134217728` (the scripts and messages archives moved to the ROM end). The text below is the earlier history.


Until 2026-12-08 `../Platinum_UnNerf_Full.xdelta` was built against the owner's `Platinum.nds` (SHA-1
`c5072bf51a5ecc51ade99d3506c023f5bac3eeb3`); it is now built against the No-Intro dump. The earlier one also decoded against the pret `pokeplatinum_rev0.nds`
baseline, which is the No-Intro `Pokemon - Platinum Version (USA).nds` dump (rev 0). It does **not** decode
against rev 1 (`0862ec35b24de5c7e2dcb88c9eea0873110d755c`): xdelta reports a target window checksum
mismatch. So the delta is a rev-0 delta, and this BPS is keyed to the rev-0 No-Intro dump. No rev-1 BPS is
provided; nothing on hand decodes from rev 1.

| | name | size | SHA-1 | CRC32 |
|---|---|---|---|---|
| source | `Pokemon - Platinum Version (USA).nds` (No-Intro, rev 0) | 134217728 | `ce81046eda7d232513069519cb2085349896dec7` | `9253921D` |
| target | `Platinum_UNBANNED_NOCLAUSE_SOULDEW_GIRATINAO_SHAYMINSKY_ARCEUS_6MON_ABILITYLOCK.nds` | 134217728 | `455f83a139e5ffe1338dac8346747640d5c5be47` | `40A57372` |

Since 2026-12-08 the target also carries the catch-every-Pokemon change (`../README.md`); the shipped xdelta and these two files were rebuilt from the No-Intro dump and all give this target. Feature list: `../README_fullhackmons_allmodes.md`, `../README_6pokemon.md`,
`../README_arceus_formtype.md`.

Files:

* `Platinum_UnNerf_Full.bps` — BPS, no metadata block. Refuses any ROM whose CRC32 is not `9253921D`
  (rev 1's CRC32 is `69D628E8`, so it is refused).
* `Platinum_UnNerf_Full.nocomp.xdelta` — VCDIFF without secondary compression, same rev-0 source.

```
flips --create --bps "Pokemon - Platinum Version (USA).nds" <target> Platinum_UnNerf_Full.bps
flips --apply Platinum_UnNerf_Full.bps "Pokemon - Platinum Version (USA).nds" out.nds        # sha1 455f83a1...
xdelta3 -e -S none -s "Pokemon - Platinum Version (USA).nds" <target> Platinum_UnNerf_Full.nocomp.xdelta
xdelta3 -d -s "Pokemon - Platinum Version (USA).nds" Platinum_UnNerf_Full.nocomp.xdelta out.nds
```
