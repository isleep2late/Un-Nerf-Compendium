**UNTESTED BETA (built 2026-12-18; the patched game boots through the title screen, the main menu and Professor Juniper's introduction to the overworld in a new game, but nobody has played it past level 100 yet).**
# Boundless Black 2: Background_Border_33 Definitive Edition v1.1.0.5

The Boundless Black 2 v1.1.0 Un-Nerf (`../boundless-1.1.0/`) for community patch v1.1.0.5 (13 December 2026) of the
Definitive Edition add-on by u/Background_Border_33
(https://rep0mancer.github.io/boundless-black-2-graf-keks-definitive-edition/). Thanks to Background_Border_33 for the
add-on and to magickappy for Boundless Black 2.

## One patch

| File | Changes | Result CRC32 | Result SHA-1 |
| --- | --- | --- | --- |
| `Boundless_Black_2_Definitive_v1.1.0.5_UnNerf.xdelta` | level 255 (with the summary and battle-screen Exp. fix), no 510 EV total, edited saves load | `D0EB3B5C` | `a3ee4b463b7aa1a150f84b8ae778257c1a08988b` |

**No `FACILITY255` in this version.** The Battle Subway, Trial House and PWT keep their own rules and set your Pokemon
to level 50 there, as the plain add-on does. v1.1.0.5 uses the main-RAM space the facility helpers would need: moving
the main arena start by 0x40 bytes or more stops the game at a white screen before the title. The one level helper fits
in the 0x18 free bytes between Boundless's ITCM code and the ITCM arena, so nothing else moves.

## How to patch

1. Make plain Boundless Black 2 v1.1.0 with the official patcher (CRC32 `EDD59D15`, SHA-1
   `fff7875fb2667eff08e0d88c2129860684fea761`).
2. Build the Definitive Edition from it on the add-on's page (or apply `definitive-v1.1.0.5.bps`, SHA-256
   `0347045f0062189df027b7f39ac77c100cc0f408d3a2de1fc1b69d69bab0209e`). The result must have CRC32 `7374B69C`, SHA-1
   `17716e48bd094a1ca926afa00059e5a9844efc93`.
3. Apply the xdelta file above to that ROM (any xdelta patcher; no secondary compression).

The patch does not apply to earlier Definitive builds or to plain Boundless. Players still on v1.0.10.8 or v1.0.9.3 use
`../boundless-definitive-1.0.10.8/` or `../boundless-definitive-1.0.9.3/`, which are kept.

## Tested

- The patch applied to the plain v1.1.0.5 ROM gives exactly the result above.
- libmds (the melonDS core) headless, no save: title, main menu, NEW GAME, Professor Juniper's introduction, save
  creation and the first overworld scene show the same frames as the plain Definitive Edition.

Not tested: a level past 100 in battle or on the summary screen, Rare Candy or the Day Care past 100, EVs past 510 in
game.
