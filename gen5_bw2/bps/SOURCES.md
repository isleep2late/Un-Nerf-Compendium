# Black2 / White2 UnNerf_Pokestar as BPS keyed to the No-Intro dumps

**2026-12-09:** targets rebuilt (other version's legends, swarm and Hidden Grotto species, 33 event cards; the first 12-09 targets without the grotto entry were B2 `979837a6b0655055ae017a24c1274b60722d4a75`, W2 `6281c55895d3fa52f8e5537f5e431b1f62e3fdd9`). **2026-12-08:** the targets are now the one default built by `block-sources/nds-gen4-5/builders/unified/bw2.py`; the notes below about the owner's dumps describe the older builds.

The shipped xdeltas were built against the owner's `Black 2.nds` / `White 2.nds`
(SHA-1 `5da09a39424f1a76c52a3eebad9b5e8dcacb71ba` / `332c5758e8bef5be2c167e9fa69a14bbdbf3c435`). The
White 2 delta also decodes against the No-Intro dump; the Black 2 delta does not (xdelta checksum
mismatch), so a No-Intro Black 2 owner could not use the shipped file at all. Both BPS files here are keyed
to the No-Intro dumps. The targets are the trimmed ROMs `bw2_nobanlist.py` writes (the padding past the
end of the NDS image is dropped), so they are smaller than the 512 MiB source; flips warns about that when
creating the patch and it is expected.

| | name | size | SHA-1 | CRC32 |
|---|---|---|---|---|
| B2 source | `Pokemon - Black Version 2 (USA, Europe) (NDSi Enhanced).nds` (No-Intro) | 536870912 | `e51e6dfb8678a3d19dcd2a10691b96a569ca0abb` | `D4427FD1` |
| B2 target | the one default (`../README.md`) | 289750308 | `d51c45e43ac5fbb4e7bdaad8e872e05126175f83` | `37053D15` |
| W2 source | `Pokemon - White Version 2 (USA, Europe) (NDSi Enhanced).nds` (No-Intro) | 536870912 | `b5d7490be7b415b8f1e672a53e978a9cc667e56a` | `777EB04F` |
| W2 target | the one default (`../README.md`) | 289410852 | `1db6b909b9662a74a57afa09606738fcb8723e70` | `8F200FFC` |

Both targets are byte-for-byte what the shipped xdeltas produce from the owner's dumps and what
`bw2_nobanlist.py` builds from them (the White 2 target is the same from the No-Intro dump). Feature list:
`../POKESTAR.md`.

**2026-10-14:** the targets above add the learnset (`a/0/1/8`) and evolution (`a/0/1/9`) rows for the 16
typed Arceus forms (see `../../gen45_nds_arceus_typefix/README.md`); no other file in the ROMs changed. The
earlier targets, B2 `7cbb90519eadf4fda92b7c0951cb0389c7018295` (`C3448615`, 288045768 bytes) and W2
`cb108cc01f6898ad02b1d18b2e9a6e26bb2b24f9` (`7E18E009`, 287706312 bytes), crash when an Arceus holding a
plate levels up; the copies in the owner's finished-ROM folder are those earlier builds. All six patch files
in `gen5_bw2/` were rebuilt with xdelta3 3.0.11: the two shipped xdeltas with `-S djw` from the owner's
dumps, the two `.nocomp.xdelta` with `-S none` from the No-Intro dumps, and the two BPS written from the
`.nocomp.xdelta` instruction stream (source copies, target copies and literal runs, checked against both
ROMs). They are plain BPS files with no metadata block. Three independent BPS readers (none of them flips)
applied each one to its No-Intro dump and gave the target above byte for byte; flips itself was not run on them.

Files:

* `Black2_UnNerf_Pokestar.bps`, `White2_UnNerf_Pokestar.bps` — BPS, no metadata block; refuse a ROM whose
  CRC32 is not the source CRC32 above (the owner's own dumps are refused: `73EEC470` / `B72BBA42`).
* `*.nocomp.xdelta` — VCDIFF without secondary compression, same No-Intro sources.

```
flips --create --bps "<No-Intro .nds>" <target> <name>.bps
flips --apply <name>.bps "<No-Intro .nds>" out.nds
xdelta3 -e -S none -s "<No-Intro .nds>" <target> <name>.nocomp.xdelta
xdelta3 -d -s "<No-Intro .nds>" <name>.nocomp.xdelta out.nds
```

**2026-12-08:** the targets above add catch every Pokemon (see `../README.md`). The first catch-every-Pokemon targets (capture wrapper over a live secure-area stub at 0x02004700) were B2 `6ef4112dff9525705d05b81a9428ee1bd6e1cdc3` and W2 `46644561d64e03f088f55bef274f6b3d7d4f813e`. The targets before that were B2 `ed5b3acc4cd78339d904a0ad8d6d313faa7e6ba7` (`C8601B65`, 288047304 bytes) and W2 `628b02e04ca4979fcf0889d8f66a47f6184df1ba` (`83133907`, 287707848 bytes). The BPS files were written by `tools/unnerf/deltalib.py` `bps_encode`, the xdeltas by xdelta3 3.0.11 (`-S none` / `-S djw`), all from the No-Intro dumps, and each was applied back and matched.

**2026-12-08 (take-all):** the targets above add the take-all choices and trading with yourself (`../README.md`, builder `block-sources/nds-gen4-5/builders/takeall-gen5/`) over the catch-every-Pokemon targets B2 `659d37ca14004cecfb8f819b3c121724970aa610` and W2 `77c3231565bbb13d0890f4f642fd0ee79420ca33`. The script and message archives are repacked in place (identical message banks share one copy), so nothing moves. Header used size: B2 `0x112B99B0`, W2 `0x11266B0C`; free below 0x11800000: B2 5531216 bytes, W2 5870836 bytes. The builder refuses an output with less than 1.5 MiB free below the DSi region start (header 0x90).
