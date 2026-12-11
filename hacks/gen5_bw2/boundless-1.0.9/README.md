**UNTESTED BETA (built 2026-12-06; the patched game boots and was checked at the title and save screens, but nobody has played it past level 100 yet).**
# Boundless Black 2 v1.0.9

**2026-12-11 fix.** The first patch (result SHA-1 `9485678f...`) froze on a black screen after NEW GAME: it put its
code cave where Boundless keeps its own ITCM code and moved that code block. The patch here puts the cave after the
hack's ITCM code instead, and also carries the facility level 255 change of `../boundless-1.0.10/`. Re-patch from the
plain v1.0.9 ROM; saves keep working. Boundless v1.0.10 is out: `../boundless-1.0.10/`.

Level 255 and no 510 EV total for magickappy's Boundless Black 2, plus the change that lets an edited save load.

## How to patch

1. Make the plain hack first: apply the official `boundless-black-2-v1.0.9.xdelta` to a clean Black 2
   (USA/Europe, SHA-1 `e51e6dfb...`). The result must have SHA-256
   `842e8504399baa7b73114fe6d5653d5235f4564ff76d8c04ce0439b61767cc6b`.
2. Apply `Boundless_Black_2_v1.0.9_UnNerf.xdelta` to that ROM (any xdelta patcher: xdelta3, Delta Patcher, Rom
   Patcher JS; it uses no secondary compression). The result has CRC32 `37676C7A`, SHA-1 `71c5c8e63942fb4f5db4e7fec791e4e56f9fe7d6`.

The patch does not apply to plain Black 2 or to another Boundless version. For the Definitive Edition add-on, use `../boundless-definitive-1.0.9.3/`. Saves from the plain hack keep working.

## What changes

1. **Level 255.** Experience gain, the battle level-up loop, the experience bar, Rare Candy, the Day Care and the Join
   Avenue dojo stop at 255 instead of 100 (16 sites). Boundless already computes experience past 100 itself: each
   level costs the same as level 99 to 100. That curve is kept as it is.
2. **No 510 EV total.** Every EV write, vitamins, wings, EV-reducing berries, the dojo EV course, the Effort Ribbon
   and the EV judge no longer stop at a total of 510 (7 sites). Each stat still stops at 255.
3. **Edited saves load.** Boundless seals the save with a SHA-256 of its main blocks and erases the save at boot when
   that does not match. The patch ignores only that one mismatch (2 bytes); every other check on the save stays.
   PKHaX re-seals the saves it writes anyway, so this matters only for other editors.
4. **Level 255 in the battle facilities**: Battle Subway and Trial House singles, doubles and super lines, and the PWT's
   own tournaments, set both parties to level 255 (multi, wireless multi, downloaded tournaments and the first
   Driftveil tournament keep the retail rule). Not tested in game.

The ARM9 is recompressed into the room the hack leaves before the DSi digest table, and seven overlays are stored
uncompressed in free space. The header, arm9i and arm7i are not touched.

## Tested

- The patch applied to v1.0.9 gives exactly the built ROM (SHA-1 above).
- libmds (the melonDS core) headless, no save: title, main menu, NEW GAME and Professor Juniper's introduction (the
  first patch went black there).
- In melonDS the patched game boots, and a save whose seal is wrong loads instead of being erased (the plain hack
  shows "The save file will be erased due to corruption or damage" for the same save).

Not tested: a level past 100 in battle, Rare Candy or the Day Care past 100, EVs past 510 in game.

## PKHaX

PKHaX opens Boundless saves (40 boxes, all 1025 species, the hack's abilities and items). Import the Boundless ROM
in PKHaX once, then open the 1 MB `.sav`. With Level 255 on, PKHaX uses the same curve as this patch.
