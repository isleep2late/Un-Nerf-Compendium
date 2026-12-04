UNTESTED DRAFT (2026-12-02, lane P2-heart-soul-dome-factory): written and built, never played. Do not use on a save you care about; keep a backup.

# Heart & Soul 2.0.6: Battle Dome and Battle Factory generated on the fly (FACILITYHACKMONS LIVE)

Lane Z3's design for retail Emerald, carried to Heart & Soul on top of lane K3's LIVE build. Only Heart & Soul's
`FACILITYHACKMONS` LIVE add-on changes; every other Heart & Soul add-on (REMATCH, REMATCH-POOL, FACILITY255,
FACILITYHACKMONS-POOL, PIECES, CHOICES) is lane K3's byte for byte (the gate checks it), and SoulGold GBA / Elite
Redux are untouched (their rows are K3's).

## What the player gets
- **Dome.** The tourney draw runs as in the hack, then every opponent's three sets are replaced by generated sets
  (one generator call per trainer: facility mode, mixed types, item clause). Tucker's three sets are one generated call
  too: the tourney screens, his picks, the winning-move text and his battle party all read them.
- **Factory.** Every rental, every opponent set and Noland's sets are generated when the Factory picks them. The game's
  own checks (no Unown, no repeated species or items, no rental species on the opponent) still run on them.
- **Same after a reset.** The sets are not saved; their seeds are. After Continue the cache is rebuilt from the save and
  shows exactly the same sets.
- **Not changed.** The Slateport Battle Tent; Tower, Palace, Arena, Pike and Pyramid (lane K3's battle-start sets);
  multis and link multis; POOL.

## How (details in `x3/tools/p2df.py` and the section "lane P2" at the end of `x3/src/blocks_k1.c`)
- **Cache** in free EWRAM 0x0203E000-0x0203F548: ids 0-47 Dome (trainer slot i = ids 3i..3i+2), 48-50 Tucker,
  56-119 Factory (counter mod 64). Entries are the hack's own 36-byte `TrainerMon`, so every reader (cards, rental and
  swap screens, hints, `CreateFacilityMon`) reads them natively: EVs from the generator (kept in the cache, the record's
  `ev` points at them), IVs 31, the species' own ability for the generator's slot, nature, item, moves.
- **Free EWRAM shown from the ROM** (`tools/p2_ewram.py`): the highest EWRAM literal any located function loads is
  `gWindows` (0x0203C7A0, 384 bytes), so the game uses EWRAM up to 0x0203C920; no code literal, no Un-Nerf byte and no
  Heart & Soul add-on byte points into the cache. The release ELF is not used: it does not match the ROM.
- **Dome: post-draw substitution.** `GetRandomFrontierMonFromSet` is inlined into `InitDomeTrainers` and
  `InitRandomTourneyTreeResults`, so `CallBattleDomeFunction` is wrapped: for functions 22 and 21 the draw runs on the
  routed table, then every drawn non-player, non-Brain `domeMonIds[i][j]` becomes 3i+j. **The hack's tourney seeding
  (ranking) is computed during the draw from the drawn table sets, not from the generated sets.** Function 21 returning
  early (no new results tree) leaves the save untouched.
- **Readers.** The ten literal `&gBattleFrontierMons` in Dome/Factory code point at the cache (each literal's loading
  `ldr` is checked to lie in the named function): `SetFacilityTrainerAndMonPtrs` and its two inlined copies
  (`BufferLastDomeWinnerName`, `ShowPreviousDomeTourneyTree`), `RestorePlayerPartyHeldItems`,
  `GetOpponentMostCommonMonType`, `SetPlayerAndOpponentParties`, `SetRentalsToOpponentParty`, `GetOpponentBattleStyle`,
  `GenerateInitialRentalMons`, and `CB2_InitSelectScreen` (inlined `CreateFrontierFactorySelectableMons`). Lane K3's
  `SetFacilityPtrsGetLevel` wrap now also gives the Dome and the Factory the cache.
- **Hooks** (8-byte wraps; none of these functions takes four register arguments): `CallBattleDomeFunction`,
  `CallBattleFactoryFunction`, `GetFactoryMonId`, `DoBattleFactorySelectScreen`, `DoBattleFactorySwapScreen`,
  `GetFrontierBrainMonSpecies/Move/Nature/Evs`, `CreateFrontierBrainPokemon` (Tucker's party is built with the hack's own
  `CreateFacilityMon` from the cache). In `GetFrontierBrainMonSpecies` and `GetFrontierBrainMonNature` the displaced
  prologue holds a `bl VarGet`; the trampoline carries it as a long call through r3 (checked: r3 unwritten before it).
- **Seeds** (offsets compiled from the hack's source at tag Release-v2.0.6, `tools/p2_offsets.py`): Dome seed 32-bit in
  `unused_DC4` (0xDC4, u16) + `unused_EFA` (0xEFA) + `unused_EFB` (0xEFB); Factory seed 24-bit in the pads 0xE11, 0xE2B,
  0xE69; Factory counter in `domeUnused` (0xD09). The four named fields are named only in `include/global.h`.
- **Old saves.** A tourney or rentals saved without this patch get live sets once (new seed, ids renumbered). Finish
  or abandon a Dome/Factory challenge before switching between LIVE and POOL.

## Switch
`x3/build.sh`: `FACILITYHACKMONS_MODE=LIVE` (default) carries the Dome/Factory; POOL is lane K1's bytes.

## Gate
`/home/gyarados/AI/is2l-cloud/results-logs/slot2.sh bash gate.sh` -> `gate.out` (GATE PASS), `SHA1SUMS`.
Outputs: `out/hacks/heart-and-soul/addons/` (IPS/BPS + addons.json), `out/hacks/heart-and-soul/caps-signatures.json`,
`out/caps-signatures.json` and `out/addons-index.json` (x3 family: K3's rows for the other two hacks + these),
`out/uc-live.json`, `out/uc-p2.json`, `out/p2-offsets.json`, `out/p2-ewram.json`.
Report: `results-logs/v104/quant13/P2-heart-soul.md`.
