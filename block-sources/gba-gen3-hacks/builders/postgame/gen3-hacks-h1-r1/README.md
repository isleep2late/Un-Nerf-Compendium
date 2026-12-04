UNTESTED DRAFT (2026-12-03, lane R1 (quant14) over lane H1's gen3-hacks-h1, Team Rocket Edition Johto only): built and applied only (build gate). Nothing here was booted, played or emulated.

# Team Rocket Edition Johto: LEVEL255 (lane R1)
H1 left TRE Johto without LEVEL255, citing an "owner's rule" that is not in the owner's answers; the owner asked for level 255 in
every game. This folder builds only tre-johto (`gate.sh`, `build.sh`); every other hack stays H1's (`../gen3-hacks-h1`).
- `tools/tre255.py` (called from `r8b.analyse` / `finish_table`): the hack's own maximum is 150 (151-level experience table,
  8 curves, stride 604, u32 experience: its own level-150 values pass 2^22, so the field is not the 21-bit one). With LEVEL255 on:
  a new table of 8 curves x 256 levels (levels 0-150 the hack's own; 151-255 each curve's own formula scaled to the hack's level-150
  value, always rising; curves 6/7 are copies of Medium Fast), all 19 table pointers moved, and every bound found by idiom and counted:
  18 strides 604 -> 1024, 1 table[curve][150] -> [255], 2 level-from-exp loops 150 -> 255, TryIncrementMonLevel (u8 next level
  cmp #150 ; bhi -> cmp #0 ; beq), 8 GetMonData(MON_DATA_LEVEL) checks 150/149 -> 255/254, the Day Care loop 149 -> 254, 2
  summary checks 149 -> 254. The hack's own `level > 100` flag check in TryIncrementMonLevel is left as it is.
  With the block commented out in `build.sh`, the hack keeps its own 150 (the no-blocks build is the plain hack byte for byte).
- R8a width fix: TRE has no `_call_via_r0` within BL range of ConvertIntToDecimalStringN, so `tools/width.py` uses the first
  `bx r0` halfword in range (crt0's `pop {r0}; bx r0` at 0x4D6, same bytes in the Un-Nerf build) as the veneer.
- Gate: `gate.out` tre-johto PASS 10 checks (singles, pair both orders, full set, Un-Nerf build, header, no blocks = plain).
  EVTOTAL = H1's add-on byte for byte (eb0f5657). `out/tre255_check.txt` (host): levels 0-150 equal the hack's, rising to 255
  (Medium Fast 16,581,375; Fluctuating 52,728,772), no stride 604 left next to a table load, no byte shared with any of Q2's
  tre-johto add-ons (PIECES, REMATCH, FACILITY255, FACILITYHACKMONS, both variants). Q2's FACILITY255 reads the maximum level at
  run time (CreateMon at 255), so it follows this block.

---

(lane H1 text follows)

UNTESTED DRAFT: built and applied only (build gate). Nothing here was booted, played or emulated.

# H1 (v1.0.4 Quantization, round 9): all 16 Gen 3 hacks, LEVEL255 and EVTOTAL, with R8a's wide-number fix

This folder is lane R8b's folder copied (`tools/` from `../gen3-hacks-r8b`, which is left as it was) and extended:

- **The five hacks R8b left** (`tools/exp_hack.py`): Heart & Soul 2.0.6, Lazarus 2.0, Seaglass 3.0, SoulGold GBA 1.1.4
  (modern pokeemerald-expansion) and Elite Redux 2.65b2.
  - These engines keep the experience in a **21-bit field** (`u32 experience:21`, checked in the expansion source at
    1.9.2, 1.9.4 and 1.15.2, Heart & Soul 2.0.6's own source and Elite Redux's source). The most a Pokemon can hold is
    2,097,151, so levels 101-255 keep each curve's own shape, scaled so that level 255 needs 1,998,848 exp (0x1E8000,
    the same for every curve, 98,303 under the field's limit). Levels 0-100 are the hack's own values.
  - **Growth-rate remap x4** (R8b's planned method): every species' growthRate g becomes 4g, so each existing reader
    (stride 101 entries, in whatever form the compiler chose) reads 404 entries per curve with no code change.
    New table: 24 rows x 101 words in a free cave; curve g at entries 404g..404g+403 (levels 0-255, then 0xFFFFFFFF).
    The 0xFFFFFFFF at level 256 ends the level-from-exp loops (their `cmp #101` bound becomes `cmp #0`).
  - Every LDR literal pointing into the old table moves by the same offset; `&table[0][MAX_LEVEL]` (+400) becomes
    `&table[0][255]` (the constant). TryIncrementMonLevel's +400 clamp becomes the constant (movs #244 ; lsls #13);
    its next level is kept as 16 bits so 255 + 1 is refused; the level-cap function's uncapped 100 becomes 255.
  - Species table: base, entry size and growth offset are read from the code of the table readers (a small register
    evaluator), the count from the entries' own pointer fields (Elite Redux: its learnset data starts after the last
    entry). Heart & Soul's count equals its own build's symbol size.
  - The dex growth-rate display (a `cmp #5` jump table right after the catch-rate line) becomes `cmp #20 ; lsls #0`.
  - Level checks: GetMonData(MON_DATA_LEVEL) results tracked through registers and stack slots to their `cmp #100/#99`
    (MON_DATA_LEVEL chosen by which constant has the most such checks: 64 in Heart & Soul, 65 in SoulGold GBA, 62 in
    Lazarus/Seaglass, 56 in Elite Redux), struct .level reads (+84; +80 in SoulGold GBA; +60 in Elite Redux), level
    bytes inside the exp-table readers (summary), the Day Care loop count before the TryIncrementMonLevel call.
  - Elite Redux: its own level caps (three tables by difficulty) keep every badge cap; the last (post-Champion) 100
    becomes 255, and the callers' `cap >= 100` clamps follow.
  - EVTOTAL: every 510 idiom in a function that reads EVs and holds a per-stat EV check, the tiny `return 510` cap
    function (expansion GetCurrentEVCap with no cap set), the u8 `(510 - total)` clamp; a 510 compared with a struct
    halfword is left alone (Lazarus/Seaglass TV code). The per-stat cap of each hack (252) is its own rule and stays.
- **R8a's wide-number fix inside LEVEL255 for every hack with a LEVEL255 add-on** (`tools/width.py`):
  - agbcc builds (all FireRed-based hacks, Inclement, Scorched Silver, Super MarioMon): R8a's own three sites,
    found by the function's code shape (FireRed: the retail masked signature; Emerald: refsym + shape).
  - modern builds (the five above): ConvertIntToDecimalStringN is replaced as a whole by a C copy that first grows n
    to the value's digit count (16-byte ARM long-jump stub at its entry). Host-tested against the original algorithm:
    identical output wherever the value fits its field.
  - TRE Johto has no LEVEL255 add-on (its own maximum level is 150, owner's rule), so it gets no width fix.

## R8b method (unchanged for the 11 hacks it covered)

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
