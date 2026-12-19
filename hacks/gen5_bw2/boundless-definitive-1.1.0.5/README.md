**UNTESTED BETA (built 2026-12-18; the patched game boots through the title screen, the main menu and Professor Juniper's introduction to the overworld in a new game, but nobody has played it past level 100 or entered a battle facility with it yet).**
# Boundless Black 2: Background_Border_33 Definitive Edition v1.1.0.5

The Boundless Black 2 v1.1.0 Un-Nerf (`../boundless-1.1.0/`) for community patch v1.1.0.5 (13 December 2026) of the
Definitive Edition add-on by u/Background_Border_33
(https://rep0mancer.github.io/boundless-black-2-graf-keks-definitive-edition/). Thanks to Background_Border_33 for the
add-on and to magickappy for Boundless Black 2.

## Two patches

| File | Changes | Result CRC32 | Result SHA-1 |
| --- | --- | --- | --- |
| `Boundless_Black_2_Definitive_v1.1.0.5_UnNerf.xdelta` | level 255 (with the summary and battle-screen Exp. fix), no 510 EV total, level 255 in the battle facilities, edited saves load | `6D0F8054` | `f744633e838a9a36ccc6bfecb22f929007437b94` |
| `Boundless_Black_2_Definitive_v1.1.0.5_UnNerf_NoRules.xdelta` (optional, added 2026-12-19) | the same with `NORULES` in place of the facility level change: your Pokemon keep their own level in the facilities while the opponents keep the facility's level, and the facilities accept any team | `80CF5F2F` | `65858f859f5fd052238ef2e4c312eed17f018595` |

The changes are those of Boundless v1.1.0 (`../boundless-1.1.0/`), including `FACILITY255`: Battle Subway and Trial
House singles, doubles and the super lines set both parties to level 255 instead of 50 (multi and wireless multi keep
50); the PWT's own tournaments set both parties to 255 (downloaded tournaments and the first Driftveil tournament keep
the retail rule).

v1.1.0.5 uses the main-RAM space where the v1.1.0 patch puts its helpers: moving the main arena start by 0x40 bytes or
more stops the game at a white screen before the title, so nothing moves here. The level helper sits in the 0x18 free
bytes between Boundless's ITCM code and the ITCM arena. The facility helpers are small Thumb routines in code space
freed in place:

- Battle Subway / Trial House (both helpers, 0x20 bytes at `0x02162400` in overlay 12): a stat-copy routine in overlay
  12 had two identical 0x20-byte copy blocks; the second branch now jumps to the first, which frees the bytes after it.
- PWT (0x1C bytes at `0x0200D370` in arm9): an arm9 flag-set routine had two identical 0x2A-byte blocks; its branch to
  the second now goes to the first.

Nothing else refers to the freed bytes (every branch, call and pointer in arm9, its autoload blocks and all overlays
checked). The 2026-12-18 build without `FACILITY255` (result SHA-1 `a3ee4b463b7aa1a150f84b8ae778257c1a08988b`) is
`history/Boundless_Black_2_Definitive_v1.1.0.5_UnNerf.20261218-no-facility.xdelta`.

## NoRules (optional)

`Boundless_Black_2_Definitive_v1.1.0.5_UnNerf_NoRules.xdelta` is the v1.1.0 NoRules patch (`../boundless-1.1.0/`, its
NoRules section) for v1.1.0.5: no `FACILITY255` and its helpers, and instead the same three overlay instructions (overlay 12
`0x02162006`, overlay 134 `0x021F04EC`, which v1.1.0.5 leaves as in v1.1.0) and the same regulation data (a/1/0/6 files
20-22 and 29-37). Your Pokemon keep their own level in the Battle Subway (every line), the Trial House and the PWT's own
tournaments; the opponents keep 50 (25 in Driftveil); two of a species or of a held item, any species and any level may
enter. NoRules adds no code, so it needs no free space and the main arena does not move.

## How to patch

1. Make plain Boundless Black 2 v1.1.0 with the official patcher (CRC32 `EDD59D15`, SHA-1
   `fff7875fb2667eff08e0d88c2129860684fea761`).
2. Build the Definitive Edition from it on the add-on's page (or apply `definitive-v1.1.0.5.bps`, SHA-256
   `0347045f0062189df027b7f39ac77c100cc0f408d3a2de1fc1b69d69bab0209e`). The result must have CRC32 `7374B69C`, SHA-1
   `17716e48bd094a1ca926afa00059e5a9844efc93`.
3. Apply one of the xdelta files above to that ROM (any xdelta patcher; no secondary compression).

The patch does not apply to earlier Definitive builds or to plain Boundless. Players still on v1.0.10.8 or v1.0.9.3 use
`../boundless-definitive-1.0.10.8/` or `../boundless-definitive-1.0.9.3/`, which are kept.

## Tested

- The patch applied to the plain v1.1.0.5 ROM gives exactly the result above.
- libmds (the melonDS core) headless, no save: title, main menu, NEW GAME, Professor Juniper's introduction, save
  creation and the first overworld scene show the same frames as the plain Definitive Edition.
- The facility helpers and the two folded routines, run on their own in an ARM emulator (Unicorn): the Subway / Trial
  House helpers give the same level as the v1.1.0 helpers for every mode (50 for multi, wireless multi and their super
  lines, else 255); the PWT helper writes the same level-255 rule for every tournament type except 3 and 11; the folded
  routines leave the same memory and registers as before in every path.

- NoRules: the same frames as the UnNerf patch through the title, the menu, the introduction and the first overworld
  scene; the Unicorn checks of `../boundless-1.1.0/` (Subway / Trial House level, PWT level rule, regulation checks) give
  the same results on v1.1.0.5.

Not tested: a level past 100 in battle or on the summary screen, Rare Candy or the Day Care past 100, EVs past 510 in
game, every facility change in game, and NoRules at a facility counter (no postgame save).
