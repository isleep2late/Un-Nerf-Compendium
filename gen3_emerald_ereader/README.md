# Gen 3 - Pokemon Emerald e-Reader UNC (UNTESTED BETA)

The Un-Nerf Compendium unified Emerald default (the same layers as `../gen3_emerald/3_Emerald_Full_Hackmons_v3.ips`
at compendium 92e46f324) ported onto the RestorationProject's **English e-Reader restoration** of Emerald. It is a
separate game from `gen3_emerald/`: the patch here does **not** apply to the clean dump.

## Files

| file | applies to | gives |
|---|---|---|
| `Emerald_eReader_UNC.ips` | the e-Reader ROM (step 1 below) | the e-Reader UNC ROM |
| `bps/Emerald_eReader_UNC.bps` | the same | the same |

## Recipe (two steps)

1. Apply the RestorationProject patch `Pokémon_Emerald_English_eReader_Patch.bps`
   ([Pokemon Emerald English e-Reader Restoration Patch](https://projectpokemon.org/home/files/file/6005-pok%C3%A9mon-emerald-english-e-reader-restoration-patch-e-reader-cards/), not included here) to your clean dump.
2. Apply `Emerald_eReader_UNC.ips` (or `bps/Emerald_eReader_UNC.bps`) to the result of step 1.

| | size | SHA-1 | CRC32 |
|---|---|---|---|
| clean `Pokemon - Emerald Version (USA, Europe).gba` | 16777216 | `f3ae088181bf583e55daf962a92bb46f4f1d07b7` | `1F1C08FB` |
| e-Reader ROM (step 1 output, input of our patch) | 16777216 | `48f4b56ba04c477eb2d5754ab5feff5fd911e8e7` | `B311914B` |
| output (step 2) | 16777216 | `a35a914a74e55a9eaf7097cbf65892248a51f776` | `DDA8FB22` |

The patch holds only bytes the Un-Nerf changes (plus 924 unchanged bytes between nearby changes, all equal to the
retail byte); it carries no RestorationProject content, so you need their patch for step 1.

## What it holds

Everything of the Emerald unified default: reusable TMs, LEVEL255, EVTOTAL, REMATCH, FACILITY255 /
FACILITYHACKMONS, GYMTEAMS, take every choice, trade with yourself, catch every Pokemon, the post-game, the PC
delivery man and Mystery Gift ticket man, the Frontier ban list and clauses, Soul Dew, any ability. The e-Reader
restoration's Mystery Gift / e-Reader menu is kept.

The e-Reader ROM moves retail code and data by a piecewise offset; each Un-Nerf edit was written at its new address
with ROM pointers and BL calls inside the edits and the Un-Nerf caves remapped. 260 of 261 edit ranges matched their
context exactly; the one flag (0x1D6488, Frontier party menu) is a moved BL next to the edit, not the edited bytes.

## Tested and untested

Checked on an mGBA core (headless harness, nobody has played it):

- boots; a new game reaches the truck
- reusable TMs: TM10 taught once, count stays 1 (the plain e-Reader ROM ends at 0)
- LEVEL255: `givemon` at level 200 gives level 200
- the PC delivery man gives a Pokemon
- `givemon` and a scripted wild battle start (catching not checked)
- the MYSTERY GIFT menu and its e-Reader text are still there (the flag was set in RAM, not by the Mart questionnaire)

**UNTESTED**: the Frontier (ban list only checked statically), any ability, EVTOTAL, REMATCH, FACILITY255 /
FACILITYHACKMONS, GYMTEAMS, take every choice, trade with yourself, the post-game, the Mystery Gift ticket man, the
save fix, the Mart questionnaire, and scanning e-Reader cards or the Trainer Hill e-Reader content (the harness has
no e-Reader card input). Keep a backup of your save.

## Credits

e-Reader restoration by the RestorationProject: Paccy, Darkshade, Youpileouf and Ryuzac
([projectpokemon.org](https://projectpokemon.org/home/files/file/6005-pok%C3%A9mon-emerald-english-e-reader-restoration-patch-e-reader-cards/)).
Un-Nerf layers from this Compendium.
