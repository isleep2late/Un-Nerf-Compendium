UNTESTED DRAFT (2026-12-02, lane Z2-sv-pla-live): nothing here has run on a game, an emulator with a ROM, or a device.

# Scarlet/Violet + Legends: Arceus: native LIVE team source (on-the-fly generation, owner ruling 2026-12-02)

LIVE is the default here. Each hackmons team is generated in the game at battle start by the AArch64 build of
`rematch/livegen/livegen.c` (unchanged, `#include`d) inside an added exefs module `subsdk9`, the route lane W5 built
for Sword/Shield. POOL (baked teams) is lane W6's `out-20261202-w6-pool`, unchanged.

## Switch
`IS2L_GEN_MODE` in `run_z2.sh`: `NATIVE` (= LIVE, default) or `POOL` (then use W6's pool build). Block lines are W6's.

## Legends: Arceus (Eternal Battle Reverie)
- Hooks: the five calls of the event-encounter map's find (`std::unordered_map<u64,EventEncount*>::find` at main
  0xfb3bf8, map at manager+0x4c98): 0xfaac80 (GetEventEncount 0xfaac60), 0x157cf68, 0x1ddf160, 0x1ddf18c, 0x1de0e18.
  Found from the path string `bin/pokemon/data/poke_event_encount.bin` (loader 0xfa4140) and the EventEncountPoke
  reader 0x157e870 (FlatBuffers accessor pattern, fields 0x4..0x50 as in EventEncountArchive.fbs) back to its callers.
- POST: when the key is FNV-1a 64 of one of the 208 `mut_*` names, the hook returns a copy of the map node whose value
  is an EventEncount FlatBuffer built in the module's data: the original entry (names, strings, level, every other
  field) with each of its 1-3 members replaced by a generated member (Species, Form, Gender -1, Nature, 4 moves
  mastered, IVs 31, GVs 10). Repeated lookups of the same name within 3 s reuse the record (one team per battle).
- Seed: the game's own RNG, `GetPublicRand(-1)` (main 0xd8f0c0, found through its luaL_Reg name; n = -1 returns
  the raw xoroshiro128+ sum and steps the state).
- RomFS: the POOL poke_event_encount.bin stays in the add-on as the fallback when the module does not load.

## Scarlet/Violet (REMATCH, Academy Ace Tournament)
- The TrData party reader could not be found statically: main has no trdata path string or hash, and no inlined
  FlatBuffers accessor for PokeDataBattle (WazaSet / ParamSet reads; scans in `tools/*scan.py`). So the route is:
  - Lua (block hook, `src/sv_blocks.py` NATIVE): before the wrapped battle call starts the battle with the carrier,
    `math.randomseed(0x4953324C4C495645, (carrier_ordinal << 32) | math.random(0, 0xFFFFFFFF))`.
  - Native hook: lmathlib `math_randomseed`'s call to `setseed` (main 0x4dba4, found through the luaL_Reg
    "randomseed" -> 0x4db20). With the magic, the module generates the team (6, theme of the carrier's leader or
    mixed) and writes it into the carrier's TrDataMain record in the loaded trdata_array.bin in place (DevId, FormId,
    Item, Waza1-4, GemType = tera+2, Seikaku = nature+1, Tokusei = 2+slot, IVs, EVs; Level = the carrier's ladder
    tier). It then replaces the seed arguments with counter values so the script RNG is not left on a fixed seed.
  - The record is found by its TrId string (svc QueryMemory over RW memory once, then a 16 MB window, then a
    per-carrier cache that is re-checked before each use).
  - NATIVE carriers: one per (leader, ladder tier) and per entrant (108), built with every written field present
    (placeholders Leftovers / Pound / 1 where the baked value was 0; FlatBuffers leaves defaults out).
- Seed: the script RNG `math.random` (W6: lmathlib in main, the game's own scripts use it).
- Common routine + stub: an unreferenced 2,696-byte run at 0x3147cd0 (`tools/deadscan.py`), identical in Violet.

## Ruin abilities
Kept from W6: the carriers come from W6's `pool-out` (Vessel 284, Sword 285, Tablets 286, Beads 287). The generator
table `scarlet.lgt`/`violet.lgt` already carries the fixed ids. SV stores the ability slot, so bytes don't change.

## What a run must confirm
See the lane report `results-logs/v104/quant10/Z2-sv-pla-live.md`.
