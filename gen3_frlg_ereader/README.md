# Gen 3 - Pokemon FireRed / LeafGreen e-Reader UNC (UNTESTED BETA)

The Un-Nerf Compendium unified FireRed / LeafGreen default (`../gen3_frlg/`, compendium 92e46f324) ported onto the
RestorationProject's **e-Reader restoration** of FireRed and LeafGreen. Two separate games from `gen3_frlg/`: these
patches do **not** apply to the clean dumps. **Rev 0 only** (the Un-Nerf default targets rev 0; there is no rev 1
version here).

## Files

| file | applies to | gives |
|---|---|---|
| `FireRed_eReader_UnNerf.ips`, `bps/FireRed_eReader_UnNerf.bps` | FireRed e-Reader ROM | FireRed e-Reader UNC |
| `LeafGreen_eReader_UnNerf.ips`, `bps/LeafGreen_eReader_UnNerf.bps` | LeafGreen e-Reader ROM | LeafGreen e-Reader UNC |

## Recipe (two steps)

1. Apply the RestorationProject patch `Patch Files/Pokémon_<Game>_English_eReader_Patch.bps` from
   [Pokemon FireRed & LeafGreen (USA) e-Reader Restoration Patch](https://projectpokemon.org/home/files/file/5889-pok%C3%A9mon-firered-leafgreen-usa-e-reader-restoration-patch/)
   (not included here) to your clean rev 0 dump.
2. Apply `<Game>_eReader_UnNerf.ips` (or the `bps/` form) to the result of step 1.

| | FireRed | LeafGreen |
|---|---|---|
| clean rev 0 SHA-1 / CRC32 | `41cb23d8dccc8ebd7c649cd8fbb58eeace6e2fdc` / `DD88761C` | `574fa542ffebb14be69902d1d36f1ec0a4afd71e` / `D69C96CC` |
| e-Reader ROM (step 1 output, input of our patch) | `01935b2ddf9e2eae7474e6a3b4b648c340f3e8de` / `E6C0242C` | `9d32d34f5f24e993d67529c58245e971df59de16` / `5A876102` |
| output (step 2) | `18d532964e67e1aad2f7522c17eebf933d930e15` / `7BA44340` | `060389cfc2bd5aca714d49a576013161541010c2` / `C5EEB3B8` |

Every record of these patches holds only bytes that differ from the e-Reader ROM; no RestorationProject content is
carried, so you need their patch for step 1.

## What it holds

Everything of the FRLG unified default: reusable TMs, LEVEL255, EVTOTAL, REMATCH, FACILITY255 / FACILITYHACKMONS,
GYMTEAMS, take every choice (3 starters, both fossils, both Dojo balls, the Eevees), version exclusives, trade with
yourself, catch every Pokemon, the post-game, the PC delivery man, the Mystery Gift man (MYSTIC and AURORA TICKET),
Altering Cave cycling. The e-Reader restoration's Mystery Gift / e-Reader menu is kept.

The e-Reader ROM is a relocated rebuild; each Un-Nerf edit was re-applied at its mapped address, its pointers and the
14 BL hooks rewritten, and pointers inside the Un-Nerf caves remapped. Residual risk: about 290 pointer-looking words
per game inside the caves were judged to be data and left as they are; if one is a real pointer, something will break.

## Tested and untested

Checked on an mGBA core, FireRed and LeafGreen (headless harness, nobody has played it):

- boots; a new game reaches the bedroom
- reusable TMs: TM10 taught, count stays 1 (the plain e-Reader ROM ends at 0)
- LEVEL255: `givemon` at levels 150 and 100 gives those levels
- the Mystery Gift man's script gives both tickets (run by script injection)
- the MYSTERY GIFT menu and its e-Reader text are still there

**UNTESTED**: scanning e-Reader cards, the PC delivery man, Altering Cave, the post-game, take every choice, version
exclusives, trade with yourself, catch every Pokemon, EVTOTAL, REMATCH, FACILITY255 / FACILITYHACKMONS, GYMTEAMS.
Keep a backup of your save.

## Credits

e-Reader restoration by the RestorationProject: Paccy, Darkshade, Youpileouf and Ryuzac
([projectpokemon.org](https://projectpokemon.org/home/files/file/5889-pok%C3%A9mon-firered-leafgreen-usa-e-reader-restoration-patch/)).
Un-Nerf layers from this Compendium.
