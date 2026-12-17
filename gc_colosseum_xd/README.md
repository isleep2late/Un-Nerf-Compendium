# GameCube - Pokemon Colosseum / Pokemon XD: Gale of Darkness, battle rules removed (UNTESTED BETA)

Removes the battle-mode rule checks of the USA releases (game IDs `GC6E` and `GXXE`) by editing `main.dol`.
**UNTESTED in game**: each patched game was only booted headless in Dolphin for 60 seconds. Nobody has entered a
rule-checked battle with them. Keep a backup of your memory card.

## What is removed

| rule | Colosseum | XD |
|---|---|---|
| minimum level | yes (three checks) | yes |
| maximum level | yes (three checks) | yes |
| team level-sum limit | yes | yes |
| species clause (per Pokemon and team) | yes | yes |
| item clause (per Pokemon and team) | yes | yes |
| legendary ban (rule flag forced to "allowed") | - | yes |
| Soul Dew item ban | - | yes |

Each change is one instruction: a rule check is made to load "allowed" (or 0 / 0x7FFF for the level bounds), the
Soul Dew ban flag store becomes a no-op. Everything else is kept: the other rule checks, the game's own rule menus,
story battles and all game data.

## Files

| file | what |
|---|---|
| `unc_gc_rules.py` | patches a whole disc image: `python3 unc_gc_rules.py <your game image> <output.iso>` |
| `Colosseum_USA_main.dol_UnNerf_rules.bps` | the same edit as a BPS for an extracted Colosseum `main.dol` |
| `XD_USA_main.dol_UnNerf_rules.bps` | the same for an extracted XD `main.dol` |

`unc_gc_rules.py` needs only Python 3. It copies an `.iso` to the output (any other format, such as `.rvz` or
`.gcz`, is first converted to ISO with `dolphin-tool convert`; set `DOLPHIN_TOOL` if it is not on your PATH), reads
the game ID, finds `main.dol` from the disc header and rewrites the listed instructions in place. It checks the
original word at every site and stops with "unexpected bytes" on any other build; a site already patched is skipped.
Your input file is not changed.

The BPS files are for people who extract and rebuild `main.dol` themselves (for example Dolphin's "Extract System
Data"):

| `main.dol` | size | input SHA-1 / CRC32 | output SHA-1 / CRC32 |
|---|---|---|---|
| Colosseum (USA) | 3779808 | `870e8b9693ca780782d80f22a6a4572d8ba9458f` / `49057E1E` | `b14d7b47cb3f1ea080f8d70e2370d93d0f5d76b3` / `4ED9D7F1` |
| XD (USA) | 4333056 | `ff9e752ead9914af0b363ae6c831a34ccce189d2` / `E52A9B1D` | `42d6691ea94b985f539bca7b02443606e133f996` / `F9AB585E` |

Only the USA releases are covered.
