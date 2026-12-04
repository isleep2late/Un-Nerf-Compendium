UNTESTED DRAFT (2026-12-03, lane L2 (quant15) over lane K4's gen3-live-k4): written and built, never played. Do not use on a save you care about; keep a backup.

## Lane L2: FireRed, LeafGreen, Ruby, Sapphire rebuilt on the cached generator (rematch/livegen-q14)
- Only change: `q7.py` LG_DIR and `tools/test_live.py` LG point at `rematch/livegen-q14` (GBA Thumb blob 6,284 B, was 6,116 B). `gate.py` also compares with lane K4's outputs.
- Gate: `gate.out` GATE PASS (368 checks). POOL all-blocks and every add-on other than REMATCH and FACILITYHACKMONS (LIVE) = lane K4's byte for byte; REMATCH, FACILITYHACKMONS and the LIVE all-blocks builds differ from K4's only inside those blocks' own sites; the g3_inplace recipes rebuild the LIVE all-blocks ROMs from the clean dumps. caps-signatures.json: 10 LIVE rows differ from K4's (party pointers into the regions), no other row.
- Unicorn: `test_live.out` TEST_LIVE PASS, 8,877 generator calls equal livegen.c.
- Emerald is built here too (as in K4), but Emerald is read from `gen3-live-r1-l2`.
- SHA-1: fr unnerf LIVE f1facd71200ec9c0edce2f3d907d79119cefc412 POOL 7136836c85a120ce917daa5c2bacb60495f7d0d4; lg unnerf LIVE b99e76ef736e981d1fab9a694247159758ecfe80 POOL d4b80444efd0cc67a8e01aa1db16de4aeb0fb519; ruby unnerf LIVE 1f47cc79400b7ca77f294b7012f773015c097e13 POOL 76fb3df1ac822b2111d35b644d2963a7f802d481; ruby unnerf-published LIVE 08b0cf2264fb49a1d25e38b252b25186a30d71d6 POOL c0441d291d8dd8f68b42a393ea64888200b51e35; sapphire unnerf LIVE 87f1f3ac9ac7ef7564a6ce9f3648097345f4083e POOL e9223bc5202c89f2c32b8835bc991471cfa8f929; sapphire unnerf-published LIVE 7d0c0ed21b10e37a38b91d49371e3182f4e712aa POOL a569770a6dec0dff10907413acdcc4c51f5069c0
- Supersedes `gen3-live-k4` for FireRed, LeafGreen, Ruby and Sapphire.

---

(lane K4 text follows)

UNTESTED DRAFT (2026-12-02, lane K4 over lane Z3's gen3-live-z3): written and built, never played. Do not use on a save you care about; keep a backup.

## Lane K4: REMATCH AI flags fixed for FireRed, LeafGreen and Emerald
- **Bug (lane X1, decided from pret):** the REMATCH hook `rm_BattleAI_SetupAIData` (src/blocks.c) OR's the rematch AI flags into `AI_FLAGS_PTR`. For FireRed/LeafGreen/Emerald q7.py defined it as `*(*(&gBattleResources + 0x14) + 0x0C)`: it read the word 0x14 bytes after the *variable*, not the struct the variable points to, so the flags went to memory the battle AI never reads.
- **Fix (q7.py `common_defs`):** three loads, as pret declares the data: `extern struct BattleResources *gBattleResources;` (a pointer), `ai` is its 6th pointer (+0x14), `aiFlags` is at +0x0C of `AI_ThinkingStruct` (u8, u8, u16, s8[4], u32, then aiFlags):
  `(*(volatile u32 *)(*(volatile u32 *)(*(volatile u32 *)&gBattleResources + 0x14) + 0x0C))`. Ruby/Sapphire (`gSharedMem + 0x16800 + 0x0C`, pokeruby ewram.h) was right and is unchanged.
- **What changed:** only REMATCH (LIVE and POOL) in FireRed, LeafGreen and Emerald. Every other add-on of every game is byte-identical to lane Z3's; the gate proves both (diffs only inside REMATCH's region). POOL all-blocks for these three games therefore no longer equals lane R8a's (the R8a POOL had the same bug).
- **Gate:** `gate.out` GATE PASS (318 checks, 0 failed). **Host harness:** `logs/test_live.txt` TEST_LIVE PASS (8877 calls, 0 failures), with a new AIFLAGS row per game: `rm_BattleAI_SetupAIData` runs under unicorn on memory laid out from pret's `battle.h` (struct offsets parsed from the source: BattleResources.ai, AI_ThinkingStruct.aiFlags; pret's AI loop reads `AI_THINKING_STRUCT->aiFlags` through `gBattleResources->ai`); with the leader active the flags land in aiFlags (game's flags | RM_AI_FLAGS) and no other byte of the pointer variable, the struct or the old target changes; inactive: only the game's flags. LIVE and POOL builds. Negative control: `tools/aiflags_negative.py` (`logs/aiflags_negative.txt`) runs the same row on lane Z3's builds and it fails there.

---

(lane Z3 text follows)

**UNTESTED DRAFT (2026-12-02, lane Z3-emerald-dome-factory over W2-gen3's gen3-live): written and built, never played. Do not use on a save you care about; keep a backup.**

## Lane Z3: Emerald Battle Dome and Battle Factory generated on the fly (LIVE)
Owner ruling 2026-12-02 ~16:20: every hackmons team is generated on the fly. In W2's LIVE build the Dome and the Factory still used the pool set table because their teams are shown before the battle and saved by set id. Now, in Emerald's FACILITYHACKMONS LIVE (the default; POOL is unchanged, lane R8a byte for byte):

- **When:** a set is generated at the moment the facility picks it:
  - Dome: the tourney draw (`InitDomeTrainers`, and `InitRandomTourneyTreeResults` for the lobby's results tree): every `GetRandomFrontierMonFromSet` pick is a new set. Tucker's three sets are one 3-member call, read through `GetFrontierBrainMonSpecies/Move/Nature/Evs` (tourney cards, his picks, winning moves) and built into his battle party by `CreateFrontierBrainPokemon`.
  - Factory: every `GetFactoryMonId` pick is a new set: the six rentals, each opponent's three, and Noland's three (the game's own duplicate, Unown and held-item checks still run on the generated sets).
- **Where:** a RAM cache of 160 sets in free EWRAM at 0x0203F000-0x0203FAA8 (the game's EWRAM ends at 0x0203CF64; no Un-Nerf base or other block refers to it). Set ids: Dome 0-92, Tucker 93-95, Factory 96-159. The saved set ids (`domeMonIds`, `rentalMons[].monId`) are cache slots, and every literal `&gBattleFrontierMons` in the eight Dome/Factory functions points at the cache, so every reader of a set id (tourney cards, rental/swap screens, hints, the battle, swaps) reads the generated set. `SetFacilityPtrsGetLevel` is wrapped to give the Dome and Factory the cache too.
- **Same after a reset:** each set is a pure function of (challenge seed, set id): facility single-set mode, item clause, seed = challenge seed ^ (id x 0x9E3779B9). The seeds are kept in saved bytes no code uses (pret `include/global.h`, offsets compiled from the source): Dome seed = `frontier.unused_DC4` + `unused_EFA` + `unused_EFB`; Factory seed = the three compiler padding bytes before `pikeHeldItemsBackup`, `pyramidBag` and `verdanturfTentPrize`; Factory pick counter = `frontier.domeUnused`. Before any Dome or Factory function, screen or level lookup, the cache is checked against the saved seed and rebuilt from the save (Dome: every saved tourney set and Tucker; Factory: the six saved rentals).
- **Sets:** IVs 31, EVs 255 in every stat, the generator's nature and natural ability slot, its item and four moves (through E2's pool-set marker in `evSpread`, unchanged). LIVE now carries no pool set table at all; the held-item table is the retail one (it already holds every item the generator gives).
- **Old saves:** a tourney or rentals saved by a build without this (retail or pool ids) are given live sets once (new seed, ids renumbered). Finish or abandon a Dome/Factory challenge before switching between LIVE and POOL.
- **Time (host count, to be measured):** one set about 125 k Thumb instructions (about 0.01-0.03 s); the tourney draw about 45-55 sets; rebuilding a whole saved tourney after a reset about 6.6 M instructions (about 0.8-1.6 s), once.

Files: `src/blocks.c` (section "lane Z3"), `q7.py` (`z3_live`, `em_frontier_offsets`, `lgt_items`), `gate.py` (`z3_checks`, livegen fields), `tools/test_live.py` (`z3_cases`). Report: `results-logs/v104/quant10/Z3-emerald-dome-factory.md`.

---

(W2-gen3 text follows; for Emerald, "Battle Dome and Battle Factory keep the pool sets" is superseded by the section above)

**UNTESTED DRAFT (2026-12-02, lane W2-gen3 over gen3-r8a): written and built, never played. Do not use on a save you care about; keep a backup.**

## Lane W2-gen3: teams generated on the fly (LIVE), baked tables kept as POOL
Owner ruling 2026-12-02 ~16:20: the hackmons teams and sets are generated in the game, each battle. REMATCH and FACILITYHACKMONS now have a sub-switch in `build.sh`:

```
REMATCH_MODE=LIVE            # LIVE (default) or POOL
FACILITYHACKMONS_MODE=LIVE   # LIVE (default) or POOL
```

- **LIVE (default):** at battle start the block calls the in-game generator (`rematch/livegen`: the GBA Thumb blob `build/gba-thumb/livegen.bin` byte for byte, plus the game's table `tables/<game>.lgt`, 7,160 bytes) with a seed of `Random() << 16 | Random()`, and writes the result into the same party slots the baked team used (species, level from the ladder or the facility, IVs 31, EVs 255, nature, natural ability slot, held item, four moves, friendship 255 or 0 with Frustration). The generator and table sit in the block's own region; the baked tables are left out. Marker `IS2L-G3-REMATCHL` / `IS2L-G3-FACHACKL`.
- **POOL:** the round 7-8 build with the baked teams/pool, byte for byte (the gate proves the POOL all-blocks ROM and the POOL add-ons equal lane R8a's).
- With the block commented out, nothing changes (as before).

What LIVE generates, per game:
- **REMATCH (all five games):** every Gym Leader, Elite Four member and Champion; one call, team mode, theme = the leader's type (the Champion: mixed), six members.
- **Ruby/Sapphire Battle Tower:** after the retail builder ran, the three opponents are one call in facility single-set mode (size 3, item clause) at the level the retail builder chose.
- **FireRed/LeafGreen Trainer Tower:** per-trainer mixed teams: single and mixed floors one call for the trainer's 1-2 slots; double floors one member per trainer (the second call excludes the first's species); knockout floors one member.
- **Emerald Battle Frontier:** facility single-set mode with the item clause and the exclusion list (species and items already in the party) for: every regular Frontier trainer built by `FillTrainerParty` (Battle Tower singles and doubles, Palace, Arena, Pike and Pyramid trainers, either slot block), the Frontier Brains built by `CreateFrontierBrainPokemon` (Anabel, Spenser, Greta, Lucy, Brandon), and the Pike and Pyramid wild Pokemon (the routine's last `CalculateMonStats` call is caught by its return address). Multis and link multis stay retail.
  - **Battle Dome and Battle Factory keep the pool sets in the LIVE build:** their teams (Dome tourney entrants, Factory rentals of both sides, Tucker, Noland) are chosen before the battle, shown on the tourney and rental screens and saved by set id, so a set generated at battle start would not match what was shown or saved. See the lane report for the open item.
- **RAM:** request (36 B) and one member (40 B) on the stack; the generator's output goes into the end of `gEnemyParty` (no slot built before reaches it; slots it reached past the built ones are cleared with `ZeroMonData`). Measured stack depth below the hook's caller: 640 bytes (host harness).
- **Time:** about 0.4-1.0 M Thumb instructions per team of six (host count), roughly 0.1-0.25 s on the GBA; it runs while the battle transition starts.

Files: `src/blocks.c` (`live_party` and the LIVE hooks, under `#ifdef LIVE`), `q7.py` (`--rematch-mode`, `--fh-mode`, `lg_asm`), `build.sh` (the two switch lines), `gate.py`, `tools/test_live.py` (unicorn: the LIVE block bytes from the built ROM, game functions as stubs, output compared with livegen.c). Outputs: `out-live/` (`all/` LIVE all-blocks, `all-pool/` the POOL all-blocks IPS, `addons/`, `source/`). Gate: `gate.out`, `test_live.out`.

---

(gen3-r8a text follows)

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
