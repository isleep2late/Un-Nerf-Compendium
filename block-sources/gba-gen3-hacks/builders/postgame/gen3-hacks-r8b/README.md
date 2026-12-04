UNTESTED DRAFT: built and applied only (build gate). Nothing here was booted, played or emulated.

# R8b: Gen 3 hacks, LEVEL255 and EVTOTAL blocks (v1.0.4 Quantization, round 8)

The hacks come from `/mnt/hdd2/Pokemon_ROM_Hacks_Ready/Plain` and are read in place. The Un-Nerf builds come from `UnNerf/` and `Untested/`. No hack ROM was downloaded. The list is in `tools/hacklist.py`.

## How the sites are found (by signature, never by fixed retail address)
- **FireRed-based hacks** (`tools/frfam.py`, `tools/caps_hack.py`):
  - Each retail function that round 6 (`gen3-caps/caps.py`) patched becomes a masked byte signature. The masked bytes are BL pairs, literal-pool words and the patch sites.
  - If the whole-function signature is not found, a fallback runs. It uses a window around the site, then the retail offset with at most 4 changed bytes.
  - The hack's own bytes at the site decide what happens:
    - the retail pre-image gets patched;
    - a hack maximum of 250/249 is raised to 255/254;
    - a hook (`ldr rX,[pc]; bx rX`) is followed into the hack's routine;
    - anything else is refused.
- **Emerald-based agbcc hacks** (`tools/em_hack.py`):
  - Function addresses come from the hack-unnerf refsym tables.
  - The experience table is found by content, and every pointer to it is moved.
  - The `movs #202; lsls #1` stride and the `movs #200; lsls #1` index next to each table load are changed.
  - MON_DATA_LEVEL is read from TryIncrementMonLevel.
- **Semantic scanners for every hack** (`tools/scan.py`):
  - GetMonData(LEVEL) followed by `cmp #100/#99`.
  - The CFRU struct-level checks.
  - Every 510/509 idiom of code within 0x200 bytes after an EV read (GetMonEVCount, or GetMonData of an EV field). The Effort Ribbon check is left as retail.
  - The CFRU/Unbound compiled-C variants (`movs #254; adds #255`, `adds #255` twice, the u8 clamp).
- **New table:** it goes in an 0xFF run that is free in both the hack and its Un-Nerf build and that no ROM word points into.

## Switch (UNC source)
`build.sh` has one line per block, `BLOCKS+=(LEVEL255)` and `BLOCKS+=(EVTOTAL)`, both on by default. Comment a line out to drop that block. With no blocks, the build is the plain hack byte for byte.

## Outputs: `out/hacks/<hack>/`
- `addons/<hack>.<BLOCK>.ips` (stackable, disjoint) and `.bps` (applies to the plain hack only), plus `addons/addons.json`.
- `<hack>.allblocks.ips`, the all-blocks ROM, `sites.json` (every site with how it was found), `caps-signatures.json` and `gate.json` (every check).
- Merged files:
  - `out/caps-signatures.json`
  - `out/addons-index.json`
  - `out/SHA1SUMS`

## Gate (`gate.sh`, through slot2)
The gate checks:
- each single add-on on a copy of the plain hack, against the direct build;
- the pair in both orders, against the full build;
- the full IPS;
- size and header;
- the same add-ons on a copy of the hack's Un-Nerf build: pre-images are checked there, and the result must equal the direct build.
