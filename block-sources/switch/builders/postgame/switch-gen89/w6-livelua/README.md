**UNTESTED DRAFT (2026-12-02, lane W6-switch-lua): nothing here has run on a game, an emulator or a device. Scarlet/Violet and Legends: Arceus keep POOL (baked teams) as the default team source.**

# Scarlet/Violet + Legends: Arceus: LIVE / POOL team source for REMATCH, FACILITYHACKMONS (Academy Ace Tournament), the Eternal Battle Reverie

Built on round 7 `../q7blocks` (lane D6), copied here (q7blocks is untouched). Switch: the `IS2L_GEN_MODE` line in `build_q7.sh` (POOL default; `IS2L_GEN_MODE=LIVE ./build_q7.sh <out>` for LIVE). Block lines are unchanged.

## Why POOL stays the default here
- Scarlet/Violet: the three battle calls the hook wraps take a TrData id (`S4D805526D04B788C(npc, "botan_01", "botan_01", btpos, 1)`); the party is read by native code from `trdata_array.bin`. No script in main.blua or main_dynamic.blua writes an opponent party; the only PokemonParam native any script uses is `c5F9AB88A.fDBC35321` (one setter on the player's gift). Native names are hashed, so a setter can only be found by a trace on a device.
- Legends: Arceus: the Reverie starts its battle with `AppCommand.ExecuteEventCommand("call_wild_battle", "", <mut_* encounter name>, ...)`; the Pokemon come from `poke_event_encount.bin`. Across the 1,748 decompiled scripts, the only Poke setters are on the player's Pokemon (PokeSetWazaOshieMastered, PokeChangeFormNo, ...); the battle AI scripts only read.
- So LIVE needs one thing that only a device trace can give: a writer for the opponent party (Lua-callable, or a native hook at the TrData / event-encounter party build). Everything else is built and host-tested.

## Random source at the hook (confirmed statically)
- Scarlet/Violet: `math.random` (Lua 5.4; lmathlib is linked in main and the game's own main.blua calls math.random and math.randomseed). The LIVE hook draws `math.random(0, 0xFFFFFFFF)` per battle.
- Legends: Arceus: `CommonCommand.GetPublicRand` (the game RNG; the Reverie itself uses it to pick foes). The LIVE hook draws `(GetPublicRand(65536) << 16) | GetPublicRand(65536)`.
- Evidence: `logs/static-evidence.txt`.

## What LIVE does (src/sv_blocks.py `live_lua`, src/pla_blocks.py `live_hook`)
- livegen.lua (unchanged) and the game's table blob are embedded in the hook. At battle start the hook picks the carrier trainer/entry as POOL does, generates the team (SV: 6, leader's theme type or mixed, level from the ladder 100,100,150,200,250,255 then 255 / tournament 255 with FACILITY255; LA: as many Pokemon as the drawn entry holds, 1-3, mixed), maps it to the TrData Poke fields (DevId, Item, Waza1-4, GemType = generator tera + 2, Seikaku, Tokusei slot, IVs, EVs, Level) or the event-encounter fields (Species, Form, Nature, moves mastered, IVs, GVs 10, Level), and calls `IS2L_LIVE_WRITE(carrier, party)`. With no writer the battle runs the carrier's baked team, i.e. POOL behaviour.
- SV LIVE is built into main_dynamic.blua (spliced with the b3 pipeline, loads in stock Lua 5.4.7). LA LIVE is source + host test only: its RomFS build is POOL in both modes (a splice point in arceuschallenge.blua is only worth making together with the writer).

## Ruin abilities
`pool-out/` = copies of `rematch/out` scarlet/violet (+ tera, tournament) with Vessel 284, Sword 285, Tablets 286, Beads 287 (`tools/fix_ruin.py`; 6/6/4/6 ids changed). POOL rebuilt from it: every built file is byte-identical to D6's, because SV trainer data stores the ability slot (Tokusei = 2 + slot), not the id.

## Outputs
- `out-20261202-w6-pool/` (default): pla, scarlet, violet. `out-20261202-w6-live/`: scarlet, violet (LA has no LIVE RomFS difference).
- Tests: `logs/compare-live-*.txt`, mock tests in each out folder, `logs/run-*.log`.
