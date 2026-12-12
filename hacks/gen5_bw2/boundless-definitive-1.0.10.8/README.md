**UNTESTED BETA (built 2026-12-12; both patched games boot to the title screen, the main menu and Professor Juniper's introduction in a new game, but nobody has played them past level 100 or entered a battle facility with them yet).**
# Boundless Black 2: Background_Border_33 Definitive Edition v1.0.10.8

The Boundless Black 2 v1.0.10 Un-Nerf (`../boundless-1.0.10/`) for community patch v1.0.10.8 (12 December 2026) of the
Definitive Edition add-on by u/Background_Border_33
(https://rep0mancer.github.io/boundless-black-2-graf-keks-definitive-edition/). The same build script finds every site
again by code pattern: 16 level sites, 7 EV sites, the save seal check and the 4 facility call sites.

## Two patches

| File | Changes | Result CRC32 | Result SHA-1 |
| --- | --- | --- | --- |
| `Boundless_Black_2_Definitive_v1.0.10.8_UnNerf.xdelta` | level 255, no 510 EV total, level 255 in the Battle Subway, Trial House and PWT (`FACILITY255`), edited saves load | `4F415802` | `4abf81390eb2aca79c745988cedd6acc4efefe85` |
| `Boundless_Black_2_Definitive_v1.0.10.8_UnNerf_NoFacility.xdelta` | the same without `FACILITY255`: the facilities keep their own rules and set your Pokemon to level 50 there, as the plain hack does | `990231B9` | `21fb4b1fa8a2bfc76491393e32a0921933ddc541` |

## How to patch

1. Make plain Boundless Black 2 v1.0.10 with the official patcher (CRC32 `244B8704`, SHA-1
   `816de7f31deb7a487a78c0584fdab5cf836a00af`).
2. Build the Definitive Edition from it on the add-on's page (or apply `definitive-v1.0.10.8.bps`). The result must have
   CRC32 `8439C6F9`, SHA-1 `9bc173042e1c7e43a0f4f46d9cded38a0895bea8`.
3. Apply one of the two xdelta files above to that ROM (any xdelta patcher; no secondary compression).

The patches do not apply to v1.0.9.3 or to plain Boundless. Saves from the plain Definitive Edition keep working.

## Tested

- Each patch applied to the plain v1.0.10.8 ROM gives exactly the result above.
- libmds (the melonDS core) headless, no save: title, main menu, NEW GAME and Professor Juniper's introduction show the
  same frames as the plain Definitive Edition (one title-screen frame differed only in the animated background).

Not tested: a level past 100 in battle, Rare Candy or the Day Care past 100, EVs past 510 in game, and every facility.
