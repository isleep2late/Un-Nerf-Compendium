# Penumbra Moon Expanded 1.0.5 (Ultra Moon hack) + Un-Nerf

**2026-12-12: level 255 and no 510 EV total added.** `all/` now also carries the Compendium's LEVEL255 and EVTOTAL
blocks for this hack (the rows of `is2l/caps-signatures.json` for revision `hack-PenumbraMoon`), on top of the
October set below. Checked in Azahar on a ROM patched with `complete_unnerf.py` (no update installed): a level 101
Pokemon shows 30,907 Exp. to next level, stays level 101 after a battle (+94 EXP), and HP Up still raises a Pokemon that
already has 510 total EVs (520 after saving, valid checksums). Not tested: a new game, levels well past 101.

What changed in `all/`:

| file | input CRC32 | result CRC32 | what |
| --- | --- | --- | --- |
| `exefs/code.bps` | `1C3F1290` | `2EBC18EB` | the October code changes + 23 LEVEL255 and 3 EVTOTAL code words |
| `romfs_ext/Battle.cro.bps` | `1025191A` | `2C7A94D9` | the October changes + 4 LEVEL255 and 1 EVTOTAL words (equal to the main game's `Battle.cro` result) |
| `romfs_ext/Resort.cro.bps` (new) | `432908CA` | `2FE04BF8` | EVTOTAL (Poke Pelago Isle Evelup) |
| `romfs_ext/StatusUpper.cro.bps` (new) | `331C15F3` | `3FDFAB12` | EVTOTAL (stat item screen) |
| `romfs_ext/a/0/1/6.bps` (new) | `B56BF236` | `F93151E3` | growth table to level 255, the same file as `gen7_usum` `all/` (the hack keeps the retail table) |

`a/1/4/1` and the hack's own text `a/0/3/2` are unchanged. The `.ips` copies were removed; use the `.bps` files.
No exheader change is needed (the code keeps its size).

**Patch the ROM with `complete_unnerf.py`** (below). Do not copy `all/` into Azahar's mods folder: Azahar applies
`romfs_ext` patches only to files at the top of the RomFS, so the growth table `a/0/1/6`, `a/1/4/1` and the text would
be skipped (and a ROM that already has the set built in refuses the code patch). `complete_unnerf.py ... --mods-out
<folder>` writes a mods folder with full files that works for Azahar or Luma. The `update-1.2/` set does not have the
new blocks yet: play these on the base game without the update.
**UNTESTED BETA (built 2026-10-23; 1.2 update set added 2026-12-08 with no in-game test; the owner asked for an untested beta first).**

The complete Ultra Sun / Ultra Moon Un-Nerf set (`gen7_usum/azahar-mods/00040000001B5100/all/`) carried over to
Pokemon Penumbra Moon Expanded v1.0.5. Nothing here has been booted or played: the patch set was only re-applied to
the plain hack image and the result compared byte for byte with the built ROM.

The hack ships no executable and no `Battle.cro` or `a/1/4/1`, so in a built image of the hack those three files are
the clean Ultra Moon 1.0 files, byte for byte. Their patches here are the compendium's own `all/` files, copied
unchanged. The hack does ship its own English text archive `a/0/3/2`, so the compendium's text patch (keyed to the
clean archive) cannot be used; `romfs_ext/a/0/3/2.bps` is new: it puts the compendium's two rewritten descriptions
into the hack's own text and keeps every other line the hack wrote.

## What changes

| # | feature | file | what it does |
|---|---|---|---|
| 1 | Battle Tree ban list and clauses | `a/1/4/1` (171 bytes) | zeroes the banned-species records and clears the Species Clause / Item Clause flags of all 14 facility rule records |
| 2 | Prankster | `Battle.cro` `0x24B14` | `beq` -> `b`: Prankster moves work on Dark types again |
| 3 | Gale Wings | `Battle.cro` `0xDA514` + text | full-HP condition removed; description (bank 102, line 177) back to the Gen 6 wording |
| 4 | Parental Bond | `Battle.cro` `0x24EAC` | second hit 0.25x -> 0.5x |
| 5 | Soul Dew | `Battle.cro` `0xBBA10`, handler at `0xFC980` + text | Gen 3-6 effect (+50 % Sp. Atk and Sp. Def for Latios/Latias); description (bank 39, line 225) rewritten |
| 6 | Forme persistence | `.code` (84 bytes) | the out-of-battle `ChangeFormNo` reverts and the Hoopa reset calls are removed, so altered formes survive save/load |
| 7 | Poke Resort item formes | `.code` `0x1E05A0` | the Resort no longer resets item-derived formes |
| 8 | Arceus / Silvally form typing | `.code` cave `0x4B99F8` and hooks + `Battle.cro` `0x102670` | type follows the stored form (no Plate or Memory needed); Protean re-types Arceus/Silvally |
| 9 | Hyperspace Fury | `Battle.cro` `0xC8267` | any Pokemon can use it, not only Hoopa-Unbound |
| 10 | Dark Void | `Battle.cro` `0xC45C3` | any Pokemon can use it, not only Darkrai |

Offsets are file offsets (`.code`: virtual address minus `0x100000`). The feature-by-feature breakdown and the
derivation of each patch are in `gen7_usum/azahar-mods/README.md`.

The text merge changes exactly two lines and no other bank:

| bank / line | the hack's text | after |
|---|---|---|
| 39 / 225 (Soul Dew) | "... It raises the power of Psychic- and Dragon-type moves." (the hack's own Gen 7 text) | "... It raises its Sp. Atk and Sp. Def stats." |
| 102 / 177 (Gale Wings) | "Gives priority to Flying-type moves when the Pokémon’s HP is full." | "Gives priority to the Pokémon’s Flying-type moves." |

All other lines, including the hack's own item descriptions in bank 39 (lines 26, 28, 29, 31, 32, 565 and 958 among
them), keep the hack's wording. The rebuilt archive is 60 bytes shorter than the hack's; it is padded with zeros to
the hack's size so the file keeps its place in the RomFS, as the compendium's own text patch pads the clean archive.

## Files

| patch | patches | input size / CRC32 / SHA-1 | result CRC32 / SHA-1 |
|---|---|---|---|
| `azahar-mods/00040000001B5100/all/exefs/code.bps` (and `.ips`) | ExeFS `.code` | 5914624 / `1C3F1290` / `46be5f8a8502a8b2e494f8be394ef275c0fc406c` | `C690FA6D` / `4a2c258411fd8bc41f44eef1e3b53894c3919b30` |
| `azahar-mods/00040000001B5100/all/romfs_ext/Battle.cro.bps` (and `.ips`) | RomFS `Battle.cro` | 1294336 / `1025191A` / `53daf6ae893542e4133d433f02f4425b84360422` | `3928F52B` / `a90ae1a46d040cb25470a1c050cac21c0dfc7582` |
| `azahar-mods/00040000001B5100/all/romfs_ext/a/1/4/1.bps` (and `.ips`) | RomFS `a/1/4/1` | 30372 / `75E48390` / `45e7cc6096cb4abb12e86eb6c7ecd0e3d7652527` | `07491715` / `55740e1723abd0f035b35c109e20e2d6453cd8f9` |
| `azahar-mods/00040000001B5100/all/romfs_ext/a/0/3/2.bps` (new) | RomFS `a/0/3/2` (the hack's) | 2793492 / `BBCAABEA` / `5a706d069f83d357f00c8dbabe9882378af40312` | `3BC45915` / `1e51f15f85b0f8631159f1e69486c89b573b669a` |

The `.code`, `Battle.cro` and `a/1/4/1` patches are identical to the compendium's `gen7_usum` `all/` files (same
SHA-256). `complete_unnerf.py` is the compendium's `gen7_usum/complete_unnerf.py`, unchanged.

## Input

`Pokemon Penumbra Moon Expanded (v1.0.5) [Ultra Moon].3ds`, a decrypted `.3ds` of the hack, 3715981312 bytes,
**SHA-1 `380944f1c8e1e202f6ddf6c69ce3a2a5db2430bb`**, title id `00040000001B5100`. It was built from the clean
`Pokemon Ultra Moon (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds` (SHA-1 `f974b991347c2fae5836a88a82c7fcbb9aac9e80`) with the
hack's v1.0.5 files: 31 RomFS files replaced (its `luma` RomFS files, its 1.0 `Shop.cro`, and its `title_us.moflex`
copied over the other language videos as the hack's own batch files do), the clean `.code` stored flat, the hack's
banner and icon.

Any other decrypted `.3ds` (or `.cia` with a flat `.code`) of Penumbra Moon v1.0.5 on Ultra Moon 1.0 works as long as
its four files match the input column above: every BPS checks the size and CRC32 of the file it patches and nothing
is written if one does not match. The output SHA-1 below is only for the input above.

## How to apply

Python 3, standard library only. The input is only read; the result is a new file.

```
python3 complete_unnerf.py "Pokemon Penumbra Moon Expanded (v1.0.5) [Ultra Moon].3ds" --verify
python3 complete_unnerf.py "Pokemon Penumbra Moon Expanded (v1.0.5) [Ultra Moon].3ds" --out "Pokemon Penumbra Moon Expanded (v1.0.5) [Ultra Moon] [Un-Nerf UNTESTED].3ds"
```

(`py -3` instead of `python3` on Windows.) The script reads the patch set from `azahar-mods/00040000001B5100/all/`
next to it, prefers the `.bps` of each file, patches the four files in place (every patch keeps the file size) and
recomputes the ExeFS hash and the RomFS hash tree. Without `--out` it writes `<input name> [Un-Nerf Complete].3ds`
next to the input.

## Output

`Pokemon Penumbra Moon Expanded (v1.0.5) [Ultra Moon] [Un-Nerf UNTESTED].3ds`, 3715981312 bytes,
**SHA-1 `f634fc7a37627b8911ab75a0ba406ef69da73304`**.

Static checks on it (no emulator was run): every ExeFS, exheader and RomFS hash verifies (887719 level-3 blocks, 0
bad); besides the `.code`, only `Battle.cro`, `a/1/4/1` and `a/0/3/2` of the 747 RomFS files differ from the
plain hack; every changed byte lies in those four files or in the hash fields that cover them; Arceus (493) and
Silvally (773) personal rows in the hack equal clean Ultra Moon (Normal type, 18 forms), which feature 8 relies on.

## Use

- **v1.0 or the 1.2 update.** `all/` is for v1.0. With the 1.2 update installed, use `update-1.2/` (below) as well.
- **Azahar `load/mods`:** copying `azahar-mods/00040000001B5100/all/` into `load/mods/00040000001B5100/` over the
  plain hack gives only the `.code` and `Battle.cro` features: Azahar skips `romfs_ext` files in sub-folders, so the
  Battle Tree rules (`a/1/4/1`) and the two descriptions (`a/0/3/2`) are not applied that way. Use the baked image
  for the whole set, and do not add the mods on top of the baked image.
- Nothing in the set touches the save format; a save of the plain hack is expected to load in the Un-Nerf image
  (not tried).

## The 1.2 update (UNTESTED, added 2026-12-08)

`azahar-mods/00040000001B5100/update-1.2/` is the same Un-Nerf ported to the Ultra Moon v1.2 update. The update replaces `.code`, `Battle.cro` and
`a/0/3/2` (not `a/1/4/1`), and the hack ships none of the first two, so these patches are keyed to the update's own
files and serve the plain game with the update just as well.

| patch | input size / CRC32 / SHA-1 | result CRC32 / SHA-1 |
|---|---|---|
| `azahar-mods/00040000001B5100/update-1.2/exefs/code.bps` (and `.ips`) | 5922816 / `061A17D2` / `d2f0a2f9b52b30fad092a63dc2b240dfd35506e9` | `60030735` / `a20fa3b7a2f02f3569ca8d284f9754540984fe07` |
| `azahar-mods/00040000001B5100/update-1.2/romfs_ext/Battle.cro.bps` (and `.ips`) | 1298432 / `B0F91C1A` / `273803fc5c15daef2422b1576943428b2b62cf36` | `AC240E56` / `87acdf1822fe0f88b6088b821fe72c7d695bcd04` |
| `azahar-mods/00040000001B5100/update-1.2/romfs_ext/a/0/3/2.bps` | 2793156 / `C2FEF549` / `a5ddff4f5470f860697be4aaa5743689d71ec294` | `8F9AEDDF` / `9ac05a894f1e402ed2cd085876b676e6a0a9ee7d` |

How the port was made: every record of the v1.0 `all/` patch was located in the 1.2 file by a unique match of the
surrounding 64 to 512 bytes with branch offsets masked; every replaced word was checked to hold the v1.0 instruction
(or, for a `bl`, a call to the same mapped function); every branch the patches write (hooks into the caves, the
`b`/`bl` inside them) was re-encoded for its new address and its target mapped the same way. The `.code` cave moves
from the v1.0 `.text` end to the 1.2 `.text` end (`0x4BB818`, zero padding inside the last mapped page); the
`Battle.cro` Soul Dew handler moves from `0xFC980` to `0xFD030` (12 bytes after the 1.2 `.text` segment end, zero
padding before the data segment at `0xFE000`, as in v1.0). Ultra Sun and Ultra Moon 1.2 share every patched offset.
The two descriptions were rewritten in the update's own text archive with `gen7_usum/gametext.py`; banks 39 and 102
change, nothing else.

Use:

- **Azahar `load/mods`:** copy `azahar-mods/00040000001B5100/update-1.2/exefs/` and `azahar-mods/00040000001B5100/update-1.2/romfs_ext/Battle.cro.*` into `load/mods/00040000001B5100/`. Azahar applies
  them to the installed update's files. As with v1.0, the descriptions and the Battle Tree rules do not come through
  this way.
- **Baked:** bake the base image with `all/` as above (that gives the Battle Tree rules), then bake the update `.cia`:
  `python3 complete_unnerf.py "Pokemon Ultra Moon v1.2 Update for Citra.cia" --mods azahar-mods/00040000001B5100/update-1.2 --out "Ultra Moon v1.2 Update [Un-Nerf UNTESTED].cia"`
  and install that `.cia` instead of the plain update. This copy of `complete_unnerf.py` knows the update title ids;
  that is its only change.
- The post-game draft's v1.2 code patch is another `exefs/code` patch: Azahar takes one, so use one or the other.

Checked: each patch applies to the file named above and gives the result above; the baked update `.cia` from the owner's
plain update re-reads with that `.code` and those RomFS files. Not checked: no boot, no battle, no Battle Tree.

## Skipped

None of the set's ten features is skipped.
