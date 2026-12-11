**UNTESTED BETA (built 2026-12-10; the patched game boots and was checked at the title and save screens, but nobody has played it past level 100 yet).**
# Boundless Black 2: Background_Border_33 Definitive Edition v1.0.9.3

**Known problem (2026-12-11): this patch has the bug fixed in `../boundless-1.0.9/` the same day.** It moves the
hack's own ITCM code block (its autoload entry `0x01FF93A0` becomes `0x01FF9800`), and the plain v1.0.9 patch built the
same way froze after NEW GAME. It has not been rebuilt because the Definitive Edition ROM was not available.

The Boundless Black 2 Un-Nerf (`../boundless-1.0.9/`) for the community Definitive Edition add-on by
u/Background_Border_33 (https://rep0mancer.github.io/boundless-black-2-graf-keks-definitive-edition/). Same changes at
the same places (16 level sites, 7 EV sites and the seal check): the add-on leaves every one of them exactly as
Boundless v1.0.9 has it.

## How to patch

1. Make the Definitive Edition first, on its own page, from a clean Boundless Black 2 v1.0.9 (CRC32 `362B6CC1`).
   This patch is for **v1.0.9.3** (the add-on's update of 8 December 2026): the result must have CRC32 `477667DD`,
   SHA-1 `986b5dc338a483ee19a4d2d3a91eeb82bd1c9c10`.
2. Apply `Boundless_Black_2_Definitive_v1.0.9.3_UnNerf.xdelta` to that ROM (any xdelta patcher; it uses no secondary
   compression). The result has SHA-1 `c8b79ba5096ef60a9537c0aa11151d2ad918d5a3`.

The patch does not apply to plain Boundless or to another Definitive Edition version. When the add-on updates, this
patch has to be rebuilt for the new version. Saves from the Definitive Edition and from plain Boundless keep working.

## What changes

1. **Level 255**: experience gain, the battle level-up loop, the experience bar, Rare Candy, the Day Care and the Join
   Avenue dojo stop at 255 instead of 100 (16 sites). Boundless's own curve past 100 is kept: each level costs the
   same as level 99 to 100.
2. **No 510 EV total**: every EV write, vitamins, wings, EV-reducing berries, the dojo EV course, the Effort Ribbon
   and the EV judge (7 sites). Each stat still stops at 255. The add-on's party EV/IV editor is new code with no 510
   limit in it; it appears to stop each stat at 252, which is not changed.
3. **Edited saves load**: the save-seal mismatch no longer erases the save (2 bytes). PKHaX re-seals the saves it
   writes anyway.

The ARM9 is recompressed into the room before the DSi digest table (0x930CC of 0x93E00 bytes), and seven overlays are
stored uncompressed in free space.

## Tested

- The patch applied to v1.0.9.3 gives exactly the built ROM. The same build script, run on plain v1.0.9, gives the
  `../boundless-1.0.9/` ROM byte for byte.
- In melonDS the patched game boots, and a save with a wrong seal loads; the plain Definitive Edition shows "The
  save file will be erased due to corruption or damage" for the same save. A save written by PKHaX loads in the plain
  Definitive Edition.

Not tested: a level past 100 in battle, Rare Candy or the Day Care past 100, EVs past 510 in game, and whether the
add-on's EV editor accepts a total past 510.

## PKHaX

Import the Definitive Edition ROM in PKHaX once, then open the 1 MB `.sav`. PKHaX takes the move names from the ROM,
so the add-on's five new moves in old Z-move slots (Aqua Fang, Dark Hole, Soul Robbery, Forbidden Spell, Roar of
Time) show under their own names. With more than one Boundless ROM imported, PKHaX uses the one imported last.
