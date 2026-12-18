**UNTESTED BETA (built 2026-12-18; the patched game boots through the title screen, the main menu and Professor Juniper's introduction to the overworld in a new game, but nobody has played it past level 100 or entered a battle facility with it yet).**
# Boundless Black 2 v1.1.0

Level 255, no 510 EV total and level 255 in the battle facilities for magickappy's Boundless Black 2 v1.1.0, plus the
change that lets an edited save load.

## Two patches

| File | Changes | Result CRC32 | Result SHA-1 |
| --- | --- | --- | --- |
| `Boundless_Black_2_v1.1.0_UnNerf.xdelta` | every change below | `1E68AD90` | `ecb33cf8eeb72585a87d67ebda0244f7b143c901` |
| `Boundless_Black_2_v1.1.0_UnNerf_NoFacility.xdelta` | the same without change 3 (`FACILITY255`): the facilities keep their own rules and set your Pokemon to level 50 there, as the plain hack does | `454C5585` | `0060f9cebd6d69153461a2810c717bd230a4fc5e` |

## How to patch

1. Make the plain hack first: apply the official `boundless-black-2-v1.1.0.xdelta` to a clean Black 2
   (USA/Europe, CRC32 `D4427FD1`, SHA-1 `e51e6dfb8678a3d19dcd2a10691b96a569ca0abb`). The result must have
   CRC32 `EDD59D15`, SHA-1 `fff7875fb2667eff08e0d88c2129860684fea761`, SHA-256
   `de9de7d5d0bb6acd1e6fd7275b88ee84957cb1e9b2f87acb7f5b4c5813864949`.
2. Apply one of the two xdelta files above to that ROM (any xdelta patcher: xdelta3, Delta Patcher, Rom Patcher JS;
   no secondary compression).

The patches do not apply to plain Black 2 or to another Boundless version. Players still on v1.0.10 or v1.0.9 use
`../boundless-1.0.10/` or `../boundless-1.0.9/`, which are kept. For the Definitive Edition add-on, use
`../boundless-definitive-1.1.0.5/`. Saves from the plain hack keep working.

## What changes

1. **Level 255.** Experience gain, the battle level-up loop, the experience bar, Rare Candy, the Day Care and the Join
   Avenue dojo stop at 255 instead of 100 (the 16 sites of v1.0.10, found again by code pattern in v1.1.0), and the
   summary and battle screens show Exp. to next level and the experience bar at level 100 and above (5 more sites, the
   fix the Compendium's Black 2 / White 2 got on 2026-12-11). Boundless's own curve past 100 is kept.
2. **No 510 EV total.** Every EV write, vitamins, wings, EV-reducing berries, the dojo EV course, the Effort Ribbon
   and the EV judge (7 sites). Each stat still stops at 255.
3. **Level 255 in the battle facilities** (`FACILITY255`): Battle Subway and Trial House singles, doubles and the super
   lines set both parties to level 255 instead of 50 (multi and wireless multi keep 50); the PWT's own tournaments set
   both parties to 255 (downloaded tournaments and the first Driftveil tournament keep the retail rule). Four call sites
   in overlays 12 and 134 go through three small ARM helpers.
4. **Edited saves load.** Boundless erases the save at boot when its SHA-256 seal does not match. The patch ignores only
   that one mismatch (2 bytes, arm9 `0x020A4EA8` in v1.1.0).

v1.1.0 fills Boundless's ITCM code block almost to the end of ITCM, so the helpers no longer sit there as they did in
v1.0.10: they sit in their own ARM9 autoload entry at the old main-RAM arena start (`0x02232080`, 0xC0 bytes) and the
main arena starts after them. The ARM9 is recompressed into the room the hack leaves before the DSi digest table and the
eleven changed overlays in their own places (overlay 72 stays uncompressed, as it was). The header, arm9i and arm7i
are not touched.

## Tested

- Each patch applied to plain v1.1.0 gives exactly the result above.
- libmds (the melonDS core) headless, no save: title, main menu, NEW GAME, Professor Juniper's introduction, save
  creation and the first overworld scene (Aspertia City) show the same frames as the plain hack.

Not tested: a level past 100 in battle or on the summary screen, Rare Candy or the Day Care past 100, EVs past 510 in
game, and every facility change.

## PKHaX

PKHaX reads Boundless's species, items and moves from the imported ROM. In v1.1.0 the table shapes it checks are
unchanged (1,086 species names, 1,179 items, 920 moves); 76 item and 86 move entries that were blank in v1.0.10 now
have names. Import the v1.1.0 ROM in PKHaX once, then open the 1 MB `.sav`. Not yet checked with a v1.1.0 save.
