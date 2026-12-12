**UNTESTED BETA (built 2026-12-11; the patched game boots to the title screen, the main menu and Professor Juniper's introduction in a new game, but nobody has played it past level 100 or entered a battle facility with it yet).**
# Boundless Black 2 v1.0.10

Level 255, no 510 EV total and level 255 in the battle facilities for magickappy's Boundless Black 2 v1.0.10, plus the
change that lets an edited save load.

## Two patches

- `Boundless_Black_2_v1.0.10_UnNerf.xdelta`: every change below.
- `Boundless_Black_2_v1.0.10_UnNerf_NoFacility.xdelta` (added 2026-12-12): the same without change 3 (`FACILITY255`).
  The facilities keep their own rules and set your Pokemon to level 50 there, as the plain hack does. Result CRC32
  `0D6BAA16`, SHA-1 `7f37b72d172b452ef23993155f33404ab5278a31`. It boots to Professor Juniper's introduction with the
  same frames as the plain hack (libmds headless).

## How to patch

1. Make the plain hack first: apply the official `boundless-black-2-v1.0.10.xdelta` to a clean Black 2
   (USA/Europe, CRC32 `D4427FD1`, SHA-1 `e51e6dfb8678a3d19dcd2a10691b96a569ca0abb`). The result must have
   CRC32 `244B8704`, SHA-1 `816de7f31deb7a487a78c0584fdab5cf836a00af`, SHA-256
   `0461a6c1d68633d9dbe8fc842134d6373cb6221999abfd9881f084dfb1c0d9fc` (the hash the official download page lists).
2. Apply `Boundless_Black_2_v1.0.10_UnNerf.xdelta` (or the NoFacility one) to that ROM (any xdelta patcher: xdelta3, Delta Patcher, Rom
   Patcher JS; it uses no secondary compression). The result has CRC32 `B699C211`, SHA-1
   `dee20c89d75157319e0bea8cb2cbcedeff2459b0`.

The patch does not apply to plain Black 2 or to another Boundless version. Players still on v1.0.9 use
`../boundless-1.0.9/`, which is kept. For the Definitive Edition add-on, use `../boundless-definitive-1.0.10.8/` (v1.0.10.8) or `../boundless-definitive-1.0.9.3/`.
Saves from the plain hack keep working.

## What changes

1. **Level 255.** Experience gain, the battle level-up loop, the experience bar, Rare Candy, the Day Care and the Join
   Avenue dojo stop at 255 instead of 100 (16 sites, the same as v1.0.9, found again by code pattern in v1.0.10).
   Boundless's own curve past 100 is kept: each level costs the same as level 99 to 100.
2. **No 510 EV total.** Every EV write, vitamins, wings, EV-reducing berries, the dojo EV course, the Effort Ribbon
   and the EV judge (7 sites). Each stat still stops at 255.
3. **Level 255 in the battle facilities** (`FACILITY255`, the same rule as the Compendium's Black 2 / White 2):
   - Battle Subway and Trial House singles, doubles and the super lines: both your party and the opponents are set to
     level 255 instead of 50. Multi and wireless multi keep the retail level 50.
   - Pokemon World Tournament: in its own tournaments both parties are set to level 255. Downloaded (link / Wi-Fi)
     tournaments and the first Driftveil tournament keep the retail rule.
   Four call sites (overlay 12 and overlay 134) go through three small ARM helpers.
4. **Edited saves load.** Boundless seals the save with a SHA-256 of its main blocks and erases the save at boot when
   that does not match. The patch ignores only that one mismatch (2 bytes, moved to arm9 `0x020A4918` in v1.0.10).

The helpers sit in ITCM right after Boundless's own ITCM code block (`0x01FFFDA0`, 0xC0 bytes, in their own ARM9
autoload entry), and the ITCM arena start moves past them. The ARM9 is recompressed into the room the hack leaves
before the DSi digest table, and the nine changed overlays are recompressed in their own places (overlay 72 stays
uncompressed, as it was). Nothing is moved into the DSi-only area of the cart, which a DS-mode game cannot read. The
header, arm9i and arm7i are not touched.

## Tested

- The patch applied to v1.0.10 gives exactly the built ROM (SHA-1 above).
- The same build script, run on plain v1.0.9 without the facility block, gives the old v1.0.9 Un-Nerf ROM
  (`9485678f...`) byte for byte, so every v1.0.9 site was found again by pattern.
- libmds (the melonDS core) headless, no save: copyright, title "PRESS START", main menu, NEW GAME and
  Professor Juniper's introduction, the same frames as the plain hack.

Not tested: a level past 100 in battle, Rare Candy or the Day Care past 100, EVs past 510 in game, and every facility
change (no save that has reached the Battle Subway, Trial House or PWT was available, so no Pokemon above level 100
was entered in one). That the facility sites are the right ones rests on the code pattern matching the retail
Black 2 / White 2 sites exactly.

## PKHaX

PKHaX opens Boundless saves. Import the v1.0.10 ROM in PKHaX once, then open the 1 MB `.sav`. PKHaX reads its tables
from the imported ROM; it has not been checked with a v1.0.10 save yet.
