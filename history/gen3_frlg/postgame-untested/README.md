# Gen 3 - Pokemon FireRed / LeafGreen (rev 0): Un-Nerf with post-game draft
**UNTESTED DRAFT: built, booted on an emulator, never played. Do not use on a save you care about; keep a backup.**

Emulator check (2026-12-08, mGBA core, wave 3 item 12), FireRed and LeafGreen each: the q4 build boots a real save to
the overworld. On a warp after the Champion flag (0x82C) is set, three regeneration flags (1049, 508, 501: the Cerulean
hidden Rare Candy, the Lost Cave Rare Candy ball, the Rocket Warehouse TM36 ball) are cleared; before the Champion they
stay set, and the same warp on the build without the post-game leaves them set. Also run with the default add-ons
(LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS, REMATCH, PCEVENTS) stacked under the post-game; the add-ons and the
post-game change no byte in common. Only the regeneration trigger was checked; legendaries, the roamer, the Mystery
Gift man and the Trainer Tower floors were not run.

The current build is **q4** (`q4/`): the Un-Nerf features F1 to F6, the choices (`q4/*_Choices_over_UnNerf.ips`, owner
answer 18) and the post-game. The Compendium's plain Un-Nerf patches are `../1_FireRed_UnNerf.ips` and
`../1_LeafGreen_UnNerf.ips`; `*_Postgame_over_UnNerf.ips` here fits on them. The is2l default base for add-ons is the
Un-Nerf with all choices (FireRed `62d3676e...`, LeafGreen `43b26fa1...`), and `q4/*_Postgame_over_UnNerf_Choices.ips`
fits on that.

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

| File | Applies to | Output SHA-1 |
|---|---|---|
| `q4/FireRed_Postgame_over_UnNerf_Choices.ips` | FireRed Un-Nerf with all choices `62d3676e5ec824aa83b53b27544a7265dee8d466` | `daf1e0483502bd40136bacc8c27a1ffea897a995` |
| `q4/FireRed_UnNerf_Postgame.ips`, `q4/bps/FireRed_UnNerf_Postgame.bps` | clean FireRed | `daf1e0483502bd40136bacc8c27a1ffea897a995` |
| `FireRed_Postgame_over_UnNerf.ips` | clean + `../1_FireRed_UnNerf.ips` (`cc8f0fa0a4fb...`) | `fc0793184b758a9aa889eaa779599c013d75c730` |
| `FireRed_UnNerf_Postgame.ips`, `bps/FireRed_UnNerf_Postgame.bps` | clean FireRed (no choices) | `fc0793184b758a9aa889eaa779599c013d75c730` |
| `q4/LeafGreen_Postgame_over_UnNerf_Choices.ips` | LeafGreen Un-Nerf with all choices `43b26fa148d05fa93871e766ad5ce6462ab1e2af` | `eb06ba7dd4251e6f498fcfd5ec20feb9e4d6bd8e` |
| `q4/LeafGreen_UnNerf_Postgame.ips`, `q4/bps/LeafGreen_UnNerf_Postgame.bps` | clean LeafGreen | `eb06ba7dd4251e6f498fcfd5ec20feb9e4d6bd8e` |
| `LeafGreen_Postgame_over_UnNerf.ips` | clean + `../1_LeafGreen_UnNerf.ips` (`5e96c21a4cfd...`) | `d097c955e29bc1ddf0c3ece928e57e8b56bec851` |
| `LeafGreen_UnNerf_Postgame.ips`, `bps/LeafGreen_UnNerf_Postgame.bps` | clean LeafGreen (no choices) | `d097c955e29bc1ddf0c3ece928e57e8b56bec851` |
| `source/` | | `src/postgame_hook.s`, `gen/`, `recipes/`, `build.sh`, the build reports (2026-12-01; the in-place pipeline `g3_inplace.py` is not in this folder) |

Every row above was applied to its input on 2026-12-08 and gave the listed SHA-1 (the catalog rows match).

## Input (exact)

| Game | Clean input | Input SHA-1 |
|---|---|---|
| FireRed | `Pokemon - FireRed Version (USA).gba` (rev 0) | `41cb23d8dccc8ebd7c649cd8fbb58eeace6e2fdc` |
| LeafGreen | `Pokemon - LeafGreen Version (USA).gba` (rev 0) | `574fa542ffebb14be69902d1d36f1ec0a4afd71e` |

Check your dump's SHA-1 first (rev 1 is not supported). IPS files do not check the input; BPS files refuse a wrong one.
The LEVEL255 add-on is a BPS, so apply it before the post-game IPS.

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
