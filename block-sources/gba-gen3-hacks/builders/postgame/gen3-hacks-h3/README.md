UNTESTED DRAFT: built and applied only (build gate). Nothing here was booted, played or emulated.

# H3: Emerald-based Gen 3 hacks, REMATCH, FACILITY255 and FACILITYHACKMONS (v1.0.4 Quantization, round 9)

The hacks are read in place from `/mnt/hdd2/Pokemon_ROM_Hacks_Ready/Plain` and are never written. Their Un-Nerf builds are read from `UnNerf/` and `Untested/`. The hack list is lane R8b's (`gen3-hacks-r8b/tools/hacklist.py`).

## Switch (UNC source)
`build.sh` has one line per block. All three are on by default; comment a line out to drop that block:

```
BLOCKS+=(REMATCH)
BLOCKS+=(FACILITY255)
BLOCKS+=(FACILITYHACKMONS)
```

With no blocks, the build is the plain hack byte for byte. Each block is also its own IPS add-on (`out/hacks/<hack>/addons/`). These add-ons stack in any order on the plain hack or on its Un-Nerf build, and with lane R8b's (or H1's) LEVEL255/EVTOTAL add-ons.

## What each block does
- **REMATCH**: post-Champion Gym Leader, Elite Four and Champion rematches.
  - Unlock: `FLAG_SYS_GAME_CLEAR`.
  - The question: "Up for a rematch against my hacked team?". Answering no runs the hack's own script.
  - The team is one of 8 generated teams, picked with the game's RNG when the battle starts.
  - Sets have IVs 31 and EVs 255.
  - Level by won rematches: 100, 100, 150, 200, 250, 255, then 255. Levels above 100 are **clamped while the game runs to the hack's own maximum level**: the game's own CreateMon builds a level-255 Pokemon and the block reads its level back. That gives 100 without LEVEL255 and 255 with it. This block needs no LEVEL255 table address.
  - On a win, the leader's own TM is ADDED with the game's `giveitem` (STD_OBTAIN_ITEM). When the bag is full, the leader's own bag-full script runs where one exists.
  - Counters: 3 bits per leader in three saved vars, named VAR_UNUSED_* in the reference source.
- **FACILITY255**: `GetFrontierEnemyMonLevel` is wrapped. In singles and doubles (VAR_FRONTIER_BATTLE_MODE 0/1) it returns the hack's maximum level when that is above 100. Pike and Pyramid wild Pokemon are re-levelled where those functions were found. Multis and link multis keep the hack's own rule.
- **FACILITYHACKMONS**: the Frontier set table is replaced by the generated pool. Every literal reference to the set table is moved. `SetFacilityPtrsGetLevel` is wrapped so that multis get the retail table back.
  - Legacy hacks (16-byte FacilityMon) carry a pool marker and the ability slot in evSpread. `CreateMonWithEVSpreadNatureOTID` is wrapped to give IVs 31, EVs 255 and that slot. The Factory rebuild is wrapped where found.
  - Expansion 1.9 hacks (32-byte TrainerMon) need no other hook. Each set carries an EV pointer (255 x 6), IVs 31, the ability id, the held item and the nature.

## How things are found (`tools/`)
- `hackdata.py`, `scripts.py`: data read from the hack itself.
  - The species table is found by the base stats of known species.
  - Species, move and item names come from the hack's own id-indexed name tables where it has them (legacy hacks). Otherwise ids come from the reference source constants.
  - The trainer table is located by the script trainer ids.
  - Gym Leaders are the trainers whose won-battle script sets a badge flag.
  - Elite Four members are found by `FLAG_DEFEATED_ELITE_4_*`. Every difficulty variant is kept.
  - The Champion is the CHAMPION-class no-intro battle after the Elite Four.
  - The TM is the TM `giveitem` in the leader's won-battle script.
- `funcs.py`: function addresses come from refsym where the confidence is strong. Otherwise a masked signature of the reference build's function is searched for. Every address and how it was found is in `h3-report.json`.
- `h3gen.py`: rosters, teams and pools.
  - It runs the round 7 generator (unc-gbjp/work/rematch: PsyMew ranking, MultiBot role plan, imported read-only) over the Showdown gen9 dex.
  - The dex is restricted to the hack's species, moves and items, with the hack's own types and base stats.
  - Outputs: `out/gen/<hack>.rematch.json` and `.facility.json`.
- `h3.py`: builds the blocks from `src/blocks_h3.c`, compiled per hack and block. `pkg_h3.py` does the packaging and the gate. `gate.sh` runs the whole gate (through slot2).
- Regions are taken from the TOP of the free space. The LEVEL255 lanes take theirs from the bottom, first fit from 0x400000.

## Coverage
| Hack | REMATCH | FACILITY255 | FACILITYHACKMONS |
|---|---|---|---|
| Inclement 1.13 c1.5 | 8 leaders, E4 (all difficulty variants), Wallace | yes (+Pike) | yes (+Factory rebuild) |
| Lazarus 2.0 | 8 leaders, E4, Champion | yes (+Pike, Pyramid) | yes (TrainerMon) |
| Seaglass 3.0 | 8 leaders, E4; Champion not identified | yes | yes (TrainerMon) |
| Scorched Silver 1.3 | not built (trainer table not located) | yes (+Pike, Pyramid) | yes (+Factory rebuild) |
| TRE Johto | not built (two trainer tables, unresolved) | yes | yes (no Factory rebuild hook) |
| Super MarioMon 1.5.1 | not built (trainer table not located) | yes | not built (set-creation function and item table not located) |
| Elite Redux, Heart & Soul, SoulGold GBA | not built | not built | not built |

Inclement's own trainer and species data in this file is shuffled: its stats and types differ from retail. Its themes therefore come out unusual. That is the hack's own data, not a reading error.
