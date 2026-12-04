UNTESTED DRAFT (2026-12-02): UNC blocks for Brilliant Diamond / Shining Pearl 1.3.0. Built and applied to copies of the clean sources on gyarados only; nothing has been run on a game, an emulator or a device. Nothing here is in the Un-Nerf Compendium.

# BDSP UNC blocks (lane S1-bdsp, quant8)

Base: the Compendium's existing BDSP Un-Nerf (`bdsp/<Game>/exefs/<build id>.ips`, Battle Tower species/item/legend clauses), unchanged. Every block below sits on top of it as its own switchable block (on by default) and its own LayeredFS add-on.

| Block | What it does | Where |
|---|---|---|
| STARTERS | After the rival battle at Lake Verity the briefcase stays at the lake. Pressing A on it asks, for each starter you did not pick and have not taken yet, the game's own "Will you choose the Tiny Leaf Pokémon, Turtwig?" prompt; yes gives it at level 5 through `_ADD_POKEMON_UI` (party, then Boxes; when both are full the game's own "There's no room for another Pokémon" line). The first pick (work 250) is never changed, so Barry's team is unchanged. The briefcase goes away once both extras are taken. | ev_script (`init_scr`, `d27r0101`), masterdatas (`PlaceData_D27R0101`: talk label and vanish flag of `D27R0101_KABAN_02`) |
| BOTHOPTIONS | Skull Fossil and Armor Fossil are both diggable in the Grand Underground in both versions (each gets the other version's own weights). BDSP has no other either/or gift. | `DigFossil/dig/digfossilcontroller` (`DepositItemRawData`) |
| LEGENDS | At every Hall of Fame entry the game's own retry routine now also runs for legendaries you caught: Dialga/Palkia, Heatran, Regigigas, Azelf, Uxie, Giratina; Darkrai, Shaymin and Rotom also come back; every Ramanas Park slot is reset so its slate can be used again. Caught-and-hidden checks are skipped while a per-legendary respawn flag is on; the flag clears at its battle. The game's own "caught" flags are never cleared, because other events read them. | ev_script (`c10r0113`, `d05r0114`, `d05r0115`, `d16r0103`, `d20r0106`, `d29r0103`, `d30r0101`, `d18`, `d25r0106`) |
| REMATCH | After the first Hall of Fame (`SYS_FLAG_GAME_CLEAR`, which replaces the retail "power-up" gate for gyms) every Gym Leader, Elite Four member and Cynthia fights one of 8 generated teams (`rematch/out/<game>.json`, MultiBot gym-leader mode) picked with the game's RNG at battle start. Rematch counter per leader (works 470-482) gives the level ladder 100, 100, 150, 200, 250, 255, then 255 (all 100 without LEVEL255). A gym win gives the leader's own TM again (5, as the gym's own give) through the game's `_ADD_ITEM_CHK` and its own item / "no room" scripts; the retail seal reward stays; the once-a-day limit is removed. Teams: hackmons abilities (BDSP trainer data stores the ability id), IVs 31, EVs 252, AI = the strongest AIBit in the table. 521 new trainer rows (707 = dummy, the game's "no trainer" id; 708-1227 generated). ExeFS: the six TrainerWork win/searcher-flag functions return instead of throwing for ids past the save's 707 entries. | ev_script (13 leader scripts), masterdatas (`TrainerTable`), ExeFS |
| LEVEL255 | Level cap 255. GrowTable rows extended from 101 to 256 entries with each curve's own formula (Erratic holds (160-n) at 40 from 121; Fluctuating's level-255 total 52,728,772 fits). 22 code sites: GetMinExp clamps, CalcLevel loop, SetExp clamp, GetExpForNextLevel, LevelUp, Rare Candy "levels left", level-up panel, battle exp gates and exp bars, capture/obedience cap, the script command POKE_LVUP_HOW_MANY. | `Pml/personal_masterdatas` (`GrowTable`), ExeFS |
| EVTOTAL | EV total 510 -> 1512 (every stat can reach the retail 252). Core clamp (`AdjustEffortPower`), battle EV gain and its full check, vitamins/feathers room, summary "EVs full". | ExeFS |
| FACILITY255 | Battle Tower opponents level 255 (`TowerTrainerTable` levels; the tower reads them as given). The player's own tower team keeps its level instead of being dragged down to 50 (`EvCmd_BTWR_SUB_LOCAL_BTL_CALL` uses LevelRangeType NONE). Link battles are untouched (they use a separate regulation path). Listed as requiring LEVEL255. | masterdatas, ExeFS |
| FACILITYHACKMONS | The tower's 1068 sets become the 300-set generated hackmons pool (`rematch/out/<game>.facility.json`): set i = pool[i mod 300] (species, nature, ability, moves, item, IVs 31, EVs 252); the trainers, their set lists and the game's draw are kept. | masterdatas |

## Source and build

- `build_q8.sh <new folder>`: one `BLOCKS+=(NAME)` line per block; comment one out to drop it. Refuses an existing folder. Run through `results-logs/slot2.sh`.
- `src/bdsp_blocks.py`: editable tables (ladder, ids, works/flags, leaders and TMs) and the ExeFS rows with comments.
- `tools/q8build.py`: `recipe`, `build`, `layers`. `tools/evpatch.py`: lossless ev_script patcher. `tools/test_q8.py`: build-gate checks.
- Outputs: `out-20261202-q8-default-recipe/` (what build_q8.sh builds), `out-20261202-q8/` (all-blocks recipe, every add-on layer, combined layers, `layers/proofs.json`, `addons.json` per game, `caps-signatures.json`, `recipes/`).

## Toolchain (built here)

| Tool | Source | Version | Use |
|---|---|---|---|
| hactool | the switch-gen89 tools build (SciresM 1.4.0) | `1d64a834` | `tools/extract.sh`: BD/SP base + 1.3.0 update (v393216) RomFS/ExeFS merged into `extract/<bd|sp>` (keys read in place through a pipe, never printed) |
| UnityPy | PyPI | 1.7.43 (the version ev-as pins), venv `tools/venv` | AssetBundle read/write |
| ev-as | github.com/z80rotom/ev-as | `7290846370ab3ce3ff862e7a20c76fa4539759e3` (2026-06-02), `thirdparty/bdsp/z80rotom_ev-as` | ev_parse disassembly (`evparsed/`); its assembler is not used for builds because it is not lossless (6 of 856 scripts differ, 3 cannot be parsed) |
| evpatch (this lane) | `tools/evpatch.py` | - | lossless typetree patcher; command/work/flag numbers from the game's own IL2CPP enums. Proof: all 1383 ev_script objects identical after load/save; its disassembly equals ev_parse on 11231 labels, the other 1840 differ only in names (AC_ animation commands, works ev-as leaves numeric) |
| Il2CppDumper | github.com/Perfare/Il2CppDumper | `4741d46ba9cd6159c5d853eb9d6fc48b4bfa2b1a`, net8.0 build run with `DOTNET_ROLL_FORWARD=Major` | `il2cpp/<game>/{dump.cs,script.json,il2cpp.h}` (method addresses, enums, field offsets) |
| llvm-mc 18 / capstone / unicorn | system, `caps/tools/a64.py` | - | ARM64 assembly, disassembly, emulation |

## Open (needs a game or device)

Everything in play: that Atmosphere/emulators load the rebuilt bundles; that the script engine accepts works 470-482 and flags 3901-3918 (saved range, past the game's own end); the briefcase's visibility at Lake Verity; the rematch TM give through the common item scripts; trainer ids 708+ in battle; levels past 100; EV totals past 510; tower battles at 255 with the player's own levels.

Not written in-game (kept for the app's save-side table): Arceus (its Hall of Fame return would need the Azure Flute event's own flags, which gate other events), the Mesprit/Cresselia roamers, Mew/Jirachi gifts (not battles). Spiritomb and Drifloon already recur in retail.
