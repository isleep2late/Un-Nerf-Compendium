UNTESTED DRAFT: built and applied only (build gate). Nothing here was booted, played or emulated.

# X2: Emerald-based Gen 3 hacks, PIECES, REMATCH, FACILITY255, FACILITYHACKMONS (v1.0.4 Quantization, round 10)

Supersedes lane H3 (`../gen3-hacks-h3`) for Inclement 1.13 c1.5, Lazarus 2.0, Seaglass 3.0, Scorched Silver 1.3,
TRE Johto 2025-04-30 and Super MarioMon 1.5.1. Built from H3's tools (copied and changed here; H3 untouched). Hack
ROMs are read in place from `/mnt/hdd2/Pokemon_ROM_Hacks_Ready` and never written.

## Switch (UNC source)
`build.sh`, one line per block, all on by default; comment a line out to drop that block:
```
BLOCKS+=(PIECES)
BLOCKS+=(REMATCH)
BLOCKS+=(FACILITY255)
BLOCKS+=(FACILITYHACKMONS)
```
No blocks = the plain hack byte for byte. Each block is its own IPS/BPS add-on (`out/hacks/<hack>/addons/`), stacking
in any order on the plain hack or its Un-Nerf build, and with R8b's/H1's LEVEL255+EVTOTAL (both orders proved).
Never stack these with H3's add-ons (same top-of-ROM space).

## Blocks
- **PIECES** (new): starters, either/or gifts and fossils optional and quiet; battled legendaries return after the
  Champion. One FlagGet wrapper (a hide flag reads clear while the rule holds; nothing is written to the save) and
  wrappers at each event's first command. Groups are read from the hack's own events (`tools/pieces.py`):
  ChooseStarter bag (species from the hack's GetStarterPokemon, level from its CB2_GiveStarter), ball groups (objects
  that hide one another, share a hide flag or share a gate), menu groups (one object, several species at one level,
  no item taken), fossil pairs. The native give of each member is wrapped so a member is "taken" only when the game
  gave it. Taken flags: the reference's FLAG_UNUSED_* with no use in the hack.
- **REMATCH**: rosters re-read with a command-aware script walk (`tools/emlib.py`: pokeemerald command lengths plus
  each hack's own extra commands): Gym Leaders by badge flag, Elite Four by FLAG_DEFEATED_ELITE_4_*, Champion by
  FLAG_IS_CHAMPION or the League room that warps to the Hall of Fame. Trainer tables for Scorched Silver (44-byte
  legacy records at 0x0836CD64), Super MarioMon (44-byte expansion records at 0x08417360) and TRE Johto (0x0857F6B0,
  the table its CreateNPCTrainerParty reads; 0x08588C88 is only record 959 of it) are the literals of each hack's own
  CreateNPCTrainerParty. Up to 30 leaders (counters 5 per saved var, the active leader in its own var). Rematch
  battles get the strongest AI flags of the hack's reference (BattleAI_SetupFlags or GetAiFlags wrapped). Every TM
  give has a bag-full path: the leader's own, else the hack's Common_EventScript_ShowBagIsFull.
- **FACILITY255**: as H3.
- **FACILITYHACKMONS**: as H3 plus: Frontier Brain sets (sFrontierBrainsMons), Pike and Pyramid wild sets repointed
  to pool sets; expansion TrainerMon pools use the hack's own record size (Lazarus 36) and get IVs 31 through a
  CreateFacilityMon wrapper; Super MarioMon uses its own CreateFacilityMon (0x081A0E90, TrainerMon records, item ids
  direct, so no held-item table exists to find).

## Run
`/home/gyarados/AI/is2l-cloud/results-logs/slot2.sh bash gate.sh` (generator, packaging, gate, build.sh all/none).
