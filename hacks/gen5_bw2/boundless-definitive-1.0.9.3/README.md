**UNTESTED BETA (built 2026-12-11; the patched game boots to the title screen, the main menu and Professor Juniper's introduction in a new game, but nobody has played it past level 100 or entered a battle facility with it yet).**
# Boundless Black 2: Background_Border_33 Definitive Edition v1.0.9.3

**2026-12-11 fix.** The first patch (result SHA-1 `c8b79ba5...`) moved the hack's own ITCM code block (autoload entry
`0x01FF93A0` became `0x01FF9800`) and stored overlays in the DSi-only area of the cart; the plain v1.0.9 patch built
that way froze after NEW GAME. This rebuild fixes both, as in `../boundless-1.0.9/`, and adds the facility level 255
change of `../boundless-1.0.10/`. Re-patch from the plain Definitive Edition; saves keep working.

The Boundless Black 2 Un-Nerf (`../boundless-1.0.9/`) for the community Definitive Edition add-on by
u/Background_Border_33 (https://rep0mancer.github.io/boundless-black-2-graf-keks-definitive-edition/). Same changes at
the same places (16 level sites, 7 EV sites and the seal check): the add-on leaves every one of them exactly as
Boundless v1.0.9 has it.

## How to patch

1. Make the Definitive Edition first, on its own page, from a clean Boundless Black 2 v1.0.9 (CRC32 `362B6CC1`).
   This patch is for **v1.0.9.3** (the add-on's update of 8 December 2026): the result must have CRC32 `477667DD`,
   SHA-1 `986b5dc338a483ee19a4d2d3a91eeb82bd1c9c10`.
2. Apply `Boundless_Black_2_Definitive_v1.0.9.3_UnNerf.xdelta` to that ROM (any xdelta patcher; it uses no secondary
   compression). The result has CRC32 `098A2E16`, SHA-1 `88fcb8ed020bf74757e2f7431cbf848ac4afc754`.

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
4. **Level 255 in the battle facilities**: Battle Subway and Trial House singles, doubles and super lines, and the PWT's
   own tournaments, set both parties to level 255 (multi, wireless multi, downloaded tournaments and the first
   Driftveil tournament keep the retail rule). Same four sites as Boundless v1.0.9 and v1.0.10, found by pattern.

The helpers sit in ITCM right after Boundless's own ITCM code block (`0x01FFFDA0`, 0xC0 bytes, in their own ARM9
autoload entry), and the ITCM arena start moves past them. The ARM9 is recompressed into the room the hack leaves
before the DSi digest table, and the nine changed overlays are recompressed in their own places (overlay 72 stays
uncompressed, as it was). Nothing is moved into the DSi-only area of the cart, which a DS-mode game cannot read. The
header, arm9i and arm7i are not touched.

## Tested

- The patch applied to v1.0.9.3 gives exactly the built ROM.
- libmds (the melonDS core) headless, no save: title, main menu, NEW GAME and Professor Juniper's introduction, the
  same as the plain Definitive Edition (the 12-11 first rebuild, with the overlays still moved, was white from boot).
- With the first patch (2026-12-10): a save with a wrong seal loaded in melonDS; the plain Definitive Edition shows
  "The save file will be erased due to corruption or damage" for the same save. Not repeated with this rebuild.

Not tested: a level past 100 in battle, Rare Candy or the Day Care past 100, EVs past 510 in game, any battle facility, and whether the
add-on's EV editor accepts a total past 510.

## PKHaX

Import the Definitive Edition ROM in PKHaX once, then open the 1 MB `.sav`. PKHaX takes the move names from the ROM,
so the add-on's five new moves in old Z-move slots (Aqua Fang, Dark Hole, Soul Robbery, Forbidden Spell, Roar of
Time) show under their own names. With more than one Boundless ROM imported, PKHaX uses the one imported last.
