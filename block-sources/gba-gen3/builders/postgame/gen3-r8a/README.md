**UNTESTED DRAFT (2026-12-02, lane R8a over gen3-e2): written and built, never played. Do not use on a save you care about; keep a backup.**

## Lane R8a changes (everything else below is gen3-e2 unchanged)
- **LEVEL255, number widths:** `ConvertIntToDecimalStringN` now grows a field when the value has more digits than asked (retail printed `?` as the first digit: stats and HP of 1000+, experience of 10,000,000+ on the summary, party and level-up screens). Its largest-power-of-ten load goes through the game's own `_call_via_r0` (libgcc, in BL range) to a 60-byte helper at LEVEL255 cave+0x1F00 (after the extended experience table). Three sites per game (helper, call, literal), all inside LEVEL255; signature rows carry "R8a". Recipe feature `F25-level255-width` (FRLG) / `F17-level255-width` (R/S).
- **Emerald FACILITYHACKMONS, Battle Dome tourney preview:** `CalcDomeMonStats` is wrapped. A pool set (evSpread bit 7) is estimated with what it really gets: IVs 31, EVs 255 in every flagged stat, its nature (no u8 cut of the stat); retail sets keep the retail estimate.
- Source: `q7.py` (`r8a_digit_sites`, Dome hook in the Emerald FACILITYHACKMONS block), `src/blocks.c` (`fh_CalcDomeMonStats`), gate `gate.py` (round 6 equality checks now add the R8a sites). Outputs: `out-r8a/`. GATE PASS: 136 checks, 0 failed (`gate.out`).

**(gen3-e2 text) UNTESTED DRAFT (2026-12-02, lane E2 revision of gen3-q7): written and built, never played. Do not use on a save you care about; keep a backup.**

# Gen 3 Un-Nerf, round 7: REMATCH, FACILITY255, FACILITYHACKMONS (Ruby, Sapphire, Emerald, FireRed, LeafGreen)

Three new optional blocks next to the round 6 blocks (LEVEL255, EVTOTAL from `../gen3-caps`). All five are on by default. To leave one out, comment out its line in `build.sh` before building:

```
BLOCKS+=(LEVEL255)
BLOCKS+=(EVTOTAL)
BLOCKS+=(REMATCH)
BLOCKS+=(FACILITY255)
BLOCKS+=(FACILITYHACKMONS)
```

Source: `q7.py` (block builder; the REMATCH ladder and team count are at its top), `src/blocks.c` (the in-game code, compiled per game with arm-none-eabi-gcc and linked at the block's own address), `gate.py`. Addresses come from the pret ELFs (pokefirered, pokeleafgreen, pokeruby, pokesapphire, pokeemerald), which match the clean dumps byte for byte. Every hook and script site is checked against the clean dump and the newest Un-Nerf build before it is written.

## Layout (no byte shared between blocks)
Each new block owns one free-space region after the round 6 LEVEL255 table (cave = 0xCA0000 FRLG, 0x6C4000 R/S, 0xE4C000 Emerald):

| Block | Region | Starts with |
|---|---|---|
| REMATCH | cave+0x2000, 0x6000 bytes | `IS2L-G3-REMATCH` |
| FACILITY255 | cave+0x8000, 0x800 bytes | `IS2L-G3-FAC255` |
| FACILITYHACKMONS | cave+0x8800, 0x4000 bytes | `IS2L-G3-FACHACK` |

Hooks are 8- or 10-byte entry jumps (`ldr r3,[pc]; bx r3`) on functions that no other block touches; the moved prologue runs in a trampoline. REMATCH and FACILITY255 check for LEVEL255 while the game runs (the extended experience table word for level 101), so every block also works alone.

## REMATCH
- Unlock: `FLAG_SYS_GAME_CLEAR` (the first Champion win). Before that nothing changes.
- Gym Leaders: talking to the leader asks "Up for a rematch against my hacked team?". Yes: battle; No: the leader's own script runs as before. Emerald/R/S Norman is asked at the start of his talk script, because his battle command is only reached before his badge.
- Elite Four and Champion: the question comes where the League battle starts (each League run). Yes: the hacked battle replaces that battle, and the League goes on as if it were won. No: the retail battle. FireRed/LeafGreen: all three Champion variants (by starter).
- Team: one of 8 generated teams (`rematch/out/<game>.json`), picked with the game's `Random()` when the party is built, at battle start.
- Level by the leader's won rematches: 100, 100, 150, 200, 250, 255, then 255. Above 100 only with LEVEL255, else 100. Counters: 3 bits per leader in saved vars (FRLG 0x40AB-0x40AD, R/S 0x407C-0x407E, Emerald 0x40F7-0x40F9); bits 12-15 of the third var hold the leader whose battle is starting.
- Sets: species, item, four moves (PP from the move table), nature, ability slot, IVs 31, EVs 255 in every stat, friendship 255 (0 with Frustration).
- Trainer AI for these battles: the trainer's flags plus CHECK_BAD_MOVE | TRY_TO_FAINT | CHECK_VIABILITY | SETUP_FIRST_TURN | PREFER_POWER_EXTREMES | HP_AWARE (0x12F).
- Reward (Gym Leaders): the leader's TM is ADDED with the game's own `giveitem` (STD_OBTAIN_ITEM). Gen 3 TMs stack, so it is given every time. If the bag is full, the game's own message shows (R/S/E `Common_EventScript_ShowBagIsFull`, FRLG the leader's own `NoRoomForTMxx` script). The TM is checked against the leader's map script. E4 and Champion give no TM (retail).
- A lost rematch whites out as usual and counts nothing.

## FACILITY255 (needs LEVEL255; does nothing without it)
- R/S Battle Tower: after `StartSpecialBattle` builds the tower party, the three opponents are re-levelled to 255.
- FRLG Trainer Tower (all modes are solo): `GetPartyMaxLevel` (enemy level = player's highest level) returns 255.
- Emerald Battle Frontier: `GetFrontierEnemyMonLevel` returns 255 in singles and doubles (VAR_FRONTIER_BATTLE_MODE 0/1). This covers all seven facilities, the Frontier Brains, Factory rentals on both sides, and record-mixing trainers. Pike and Pyramid wild Pokemon are re-levelled to 255 after the game builds them. Multis and link multis keep the retail rule. Battle Tents are not Frontier facilities and are unchanged.
- No Gen 3 facility scales the player's team, so there is no player rule to lift. Lv. 50 entry checks are unchanged.

## FACILITYHACKMONS (pool: `rematch/out/<game>.facility.json`, 300 sets)
- R/S Battle Tower: after the retail builder runs, the three opponents become random pool sets at the same level. Species and items stay unique.
- FRLG Trainer Tower: per-trainer teams (64). Single and mixed floors use members 0-1 of one team. Double floors use member 0 of two different teams. Knockout floors use member 0. These counts come from `BuildEnemyParty`, which resolves the G0 "verify" for Trainer Tower.
- Emerald Frontier: data only. `gBattleFrontierMons` (882 sets; set i = pool[i mod 300], all six EV flags), the held-item table (pool items), the 42 Frontier Brain sets, the Pike and Pyramid wild sets (level offsets kept), the fixed-IV helpers (always 31), and the EV split in `CreateMonWithEVSpreadNatureOTID` (255 per flagged stat). The set table is shared by all modes, so Tower multis also use the pool. Frontier abilities follow the frontier rule (personality bit), because the Gen 3 set format has no ability field.
- Bans and clauses lifted by Un-Nerf stay lifted; this block does not touch them.

## Outputs (`out-e2/`)
- `all/<game>/`: the all-blocks ROM `<newest>+q7.gba`, plus `.from-newest.ips`, `.from-newest.bps` and `.full.ips` (from the clean dump). FRLG and R/S also get the g3_inplace recipe `<newest>+q7.json`, built from the clean dump into `recipe-build/` (same SHA-1). Per-game site report: `q7-report.json`.
- `addons/<game>/`: one IPS (stackable) and one BPS (newest build only) per block, and `addons.json` (R/S: also `addons-published.json` for the published base; the add-on files are the same bytes for both bases).
- `source/<combo>/`: build.sh outputs for the all-blocks build, for the three new blocks only, and for none (none = the newest build byte for byte).
- `caps-signatures.json` (this folder): the 50 round 6 rows plus the rows for the three new blocks, in the same row shape.

## Gate
`results-logs/slot2.sh bash gate.sh` (writes `gate.out`). Nothing was played or emulated.

## Lane E2 changes (Emerald FACILITYHACKMONS only; every other game and block is byte-identical to gen3-q7)
- The retail `gBattleFrontierMons` and `gBattleFrontierHeldItems` stay as they are. The pool gets its own set table
  `fh_mons` (882 sets, set i = pool[i mod 300]) and an item table `fh_items` (retail entries first, pool items after)
  in the block region (Emerald's FACILITYHACKMONS region is 0xC000 bytes). Every literal reference to the two retail
  tables points at the new ones.
- `SetFacilityPtrsGetLevel` is wrapped: in multis (VAR_FRONTIER_BATTLE_MODE 2) and link multis (3) the retail set table
  is put back, so Battle Tower multis (opponents and the NPC partner) keep retail sets, items, IVs, EVs and abilities.
- Pool sets carry a marker in `evSpread` bit 7 and their ability slot in bit 6 (the game reads bits 0-5 only).
  `CreateMonWithEVSpreadNatureOTID` is wrapped: pool sets get IVs 31, EVs 255 per flagged stat and the stated ability
  slot. `SetPlayerAndOpponentParties` (the Battle Factory rebuild from saved rentals) is wrapped for the same.
- Round 7's global changes (fixed-IV helpers return 31, the 510/count EV split removed) are gone: retail sets are retail.
- Frontier Brain and Pike wild sets use only single-ability pool species, so the game's own ability roll gives the
  stated ability; Pyramid wild sets carry the slot.
- Not covered: Battle Dome's tourney-preview stat estimate (display only) still uses 510/count for pool sets.
