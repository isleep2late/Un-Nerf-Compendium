# Gen 3 - Pokemon FireRed / LeafGreen (rev 0): Un-Nerf with post-game draft
**UNTESTED DRAFT (2026-12-01): written and built, never played. Do not use on a save you care about; keep a backup.**

Written and built for both games on top of the Un-Nerf in-place pipeline (features F1 to F6), with the post-game as
F9 to F14. Only the build and the patch tool's self-checks ran (all true: IPS, live IPS and BPS round trips, size
kept, only record bytes changed; reverting F9 to F14 gives the plain Un-Nerf ROM exactly). Nothing was played or run
in an emulator.

The Compendium has no tested FireRed/LeafGreen Un-Nerf patch yet, so the main patches here go **from the clean dump**
to Un-Nerf plus post-game. They include the Un-Nerf features F1 to F6: the Union Room level limit, the Trainer Tower
level, ban list and clauses, the Soul Dew, and any-ability.

## What the post-game does after the Champion (FLAG_SYS_GAME_CLEAR 0x82C)

On every map load (warp or walking across a map edge):
- **F10 items** (79 flags): 37 of the 38 single-copy TMs where they lie (TM44 on the S.S. Anne cannot be reached);
  every HP Up, Protein, Iron, Carbos, Calcium, Zinc and Rare Candy ball or hidden item; the 8 gym leader TMs; Mr.
  Psychic TM29, the Route 12 TM27, the thirsty girl's TM16/20/33, Memorial Pillar TM42; Giovanni is back in his gym;
  the Silph president gives the Master Ball again. Every giver uses its own script and its own "no room" text.
- **F11 legendaries**: Mewtwo, Articuno, Zapdos, Moltres, Lugia, Ho-Oh and Deoxys come back, caught or knocked out.
- **F12 other statics and the roamer**: the Route 12 and 16 Snorlax and the two Power Plant Electrodes come back; the
  roaming beast is started again (same starter-based species, new IVs) on Kanto routes.
- **F13 the Mystery Gift man** shows after the Champion and gives, one per talk, with native scripts: Aurora Ticket,
  Mystic Ticket, the Surf Pichu (only if no real event already gave it), a saved Wonder Card, then each talk moves
  Altering Cave to its next native set.
- **F14 Trainer Tower**: the Mixed challenge's floors 4, 6, 7 and 8 point at the four unused native floors (not gated
  on the Champion; changing the floors resets a saved Mixed record).

No save fields were added.

## Files

| File | Applies to | What |
|---|---|---|
| `FireRed_UnNerf_Postgame.ips` | clean FireRed | Un-Nerf F1-F6 + post-game F9-F14 (878 bytes, 37 records) |
| `bps/FireRed_UnNerf_Postgame.bps` | clean FireRed | the same as a BPS (838 bytes) |
| `FireRed_Postgame_over_UnNerf.ips` | FireRed Un-Nerf F1-F6 build (SHA-1 starts `cc8f0fa0a4fb`) | post-game only (540 bytes) |
| `LeafGreen_UnNerf_Postgame.ips`, `bps/LeafGreen_UnNerf_Postgame.bps` | clean LeafGreen | as for FireRed |
| `LeafGreen_Postgame_over_UnNerf.ips` | LeafGreen Un-Nerf F1-F6 build (SHA-1 starts `5e96c21a4cfd`) | post-game only |
| `source/` | | `src/postgame_hook.s`, `gen/` (`scan.py`, `make_recipes.py`, `delta_ips.py`, `tables.json`), `recipes/` (the full in-place recipes), `build.sh`, the per-game build reports |

The `*_Postgame_over_UnNerf.ips` files need the plain Un-Nerf F1-F6 ROM, which is not published in the Compendium; use
the from-clean patches unless you already have that exact build. The build also needs the in-place pipeline's
`g3_inplace.py` (the Un-Nerf hack pipeline), which is not in this folder.

## Input (exact), how to apply, output

| Game | Clean input | Input SHA-1 | Output SHA-1 | Output CRC32 |
|---|---|---|---|---|
| FireRed | `Pokemon - FireRed Version (USA).gba` (rev 0) | `41cb23d8dccc8ebd7c649cd8fbb58eeace6e2fdc` | `e5b1faa1ca9e2c456fdd57f14b620ef560edaede` | `4c0e8ad3` |
| LeafGreen | `Pokemon - LeafGreen Version (USA).gba` (rev 0) | `574fa542ffebb14be69902d1d36f1ec0a4afd71e` | `8889ccc83f4f41cc19d7ca36fcd6f70ecbf43e16` | `c04ad7b6` |

Check your dump's SHA-1 first (rev 1 is not supported). IPS files do not check the input; BPS files refuse a wrong one.

## Known uncertainties and things not written (from the build report)

- Flags are cleared on every map load after the Champion, including a map edge, so a ball comes back right after
  leaving and returning.
- The quest log replays map loads at Continue; it is believed to use a flag snapshot, not verified.
- A Snorlax comes back and blocks its route again; the Poke Flute is needed again.
- The roamer re-init writes the enemy party during a map load (Kanto routes only); check it never overlaps a link
  session.
- A valid saved Wonder Card script would be served before, and block, the Altering Cave branch.
- Memorial Pillar: if the "no room for TM42" flag was ever set, TM42 is given again without a new Lemonade.
- The ferry to the islands still needs the Rainbow Pass.
- F12 (Snorlax and Electrodes) follows "every static encounter"; the Gen 1 reading was legendaries only.
- LeafGreen uses FireRed's flag values with its own addresses; every site's pre-image was checked on the LeafGreen dump.
- Not written: S.S. Anne TM44 (the ship never comes back), TM10 (no source in FRLG), Mew (no data), the Cerulean
  Rocket's TM28 (sold in Celadon), HMs, gift Pokemon, a Hall of Fame ticket hand-out (the Mystery Gift man is used).
