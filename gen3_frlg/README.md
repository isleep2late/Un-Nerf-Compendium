# Gen 3 - Pokemon FireRed / LeafGreen

`1_FireRed_UnNerf.ips` and `1_LeafGreen_UnNerf.ips` (and their `2_*_live.ips` and `bps/` forms) are untested Un-Nerf patches for rev 0. FireRed hacks are in `../hacks/gen3_frlg/`.

## Untested post-game draft

`postgame-untested/` holds an **UNTESTED DRAFT (2026-12-01)**: the Un-Nerf in-place features plus post-game
regeneration (TMs, vitamins, legendaries, statics, the roamer), the Mystery Gift man handing out the native event
tickets, and the unused Trainer Tower floors, for FireRed and LeafGreen rev 0. Built, never played; it boots on the mGBA core and its regeneration fires after the Champion (2026-12-08). Read
`postgame-untested/README.md` first and keep a backup of your save.

## Take-all choices and trading with yourself (2026-12-08, untested)

`1_FireRed_UnNerf.ips`, `1_LeafGreen_UnNerf.ips` and `bps/` now also carry: all three starters in Oak's lab (the rival still takes his; the other balls stay), both Mt. Moon fossils (Miguel's stays; the Cinnabar Lab revives both), both Fighting Dojo balls, and the Celadon Condominiums EEVEE 5 times, one for each Gen 3 evolution (counter in VAR 0x407A). The `2_*_live.ips` files are unchanged.

| Game | Output SHA-1 | Output CRC32 |
|---|---|---|
| FireRed | `25b57c71311524779961d976d6e0a9ce56f881dc` | `49855BCB` |
| LeafGreen | `5ce1affb4d9beed3187b6fb0dd2dfee69f88c478` | `8D5D5273` |

Every one-of-N choice can be taken in full: the gift is added, never swapped (a full party sends a Pokemon to the PC box; a full box or a full bag pocket refuses and the offer stays).

Trading with yourself: at the Cable Club trade counter, if no other game answers (press B while it waits), the receptionist asks whether to trade with yourself. Pick a Pokemon; the same Pokemon comes back through the in-game trade scene, so a trade evolution (Kadabra, Machoke, Graveler, Haunter, and the held-item ones such as Onix with METAL COAT or Clamperl with a DEEPSEA item) happens. Its friendship becomes 70, as after any trade. A Pokemon holding MAIL is refused. A real link partner still works as before.

Builder: `block-sources/gba-gen3/builders/takeall/` (`build_unc.py`, `choices.py`, `src/`).
