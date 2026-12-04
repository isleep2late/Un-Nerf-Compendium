UNTESTED DRAFT (2026-12-02, lane K3-gen3-hacks-live). Built only; nothing here was booted, played or run on a device.

# Gen 3 hacks: REMATCH and FACILITYHACKMONS generated on the fly (LIVE), baked tables kept as POOL

Sixteen hacks, three families, each a copy of the lane that built its blocks last (those folders are untouched):

| Folder | Hacks | Copied from |
|---|---|---|
| `fr/` | Unbound, Unbound + Z-A, Radical Red, Gaia, Odyssey, Vega, Ghost Grey | gen3-hacks-x1 (H2 blocks + CHOICES) |
| `em/` | Inclement, Lazarus, Seaglass, Scorched Silver, TRE Johto, Super MarioMon | gen3-hacks-k2 |
| `x3/` | Heart & Soul, SoulGold GBA, Elite Redux | gen3-hacks-k1 |

## The switch
Each family's `build.sh` keeps its block lines and gains two lines:

    REMATCH_MODE=LIVE
    FACILITYHACKMONS_MODE=LIVE

Change LIVE to POOL to get the earlier lane's bytes (proved byte for byte by the gate). Comment a block line out to
leave the block out, as before.

## What LIVE does
- The generator is `rematch/livegen/build/gba-thumb/livegen.bin` (shared, read only, included by path) and the hack's
  own table `tables/<hack>.lgt`. Both sit in a free region of their own (`.lg`), one copy per LIVE add-on.
- `tables/` is written by `tools/make_tables.py`: `tools/gen_tables.py` is a copy of the shared generator script with a
  from-ROM source (`build_from_rom`) over `tools/romdata.py`, which reads each hack's own species (base stats, types,
  abilities, evolutions), moves (power, type, accuracy, priority, physical/special split), item, ability and move names
  and type chart by signature. Each `<hack>.names.json` has a `source` block saying where every table was read.
- `src/live_g3.h` is the shared call: request on the stack, output at the end of gEnemyParty, members back as the
  family's own `struct Rec`, built by the family's own `build()` (the hack's CreateMon/SetMonData/SetMonMoveSlot).
- REMATCH: the leader's team is generated when the rematch party is built (team mode, theme = the leader's type id
  in the hack, 0xFF mixed for the Champion, size 6, seed from the game's Random/Random32).
- FACILITYHACKMONS:
  - FireRed family: CFRU frontier (Unbound, Unbound + Z-A): every solo opponent after the hack's party build;
    Trainer Tower (Radical Red, Ghost Grey): the floor's 1-2 opponents after BuildEnemyParty. Gaia, Odyssey, Vega have
    no reachable facility (lane H2).
  - Emerald family and x3: the pool routing stays (the hack's pickers, clauses and screens keep reading pool sets);
    the game's CB2_InitBattle callback pointers lead to a wrapper that, for a solo Tower/Palace/Arena/Pike/Pyramid
    battle, replaces every opponent (trainers, Frontier Brains, Pike/Pyramid wild Pokemon) with a set generated at
    battle start. Dome and Factory keep the pool (their sets are shown and saved before battle).

## Run
    /home/gyarados/AI/is2l-cloud/results-logs/slot2.sh bash gate.sh       # tables, packaging, proofs, unicorn
Outputs: `<family>/out/hacks/<hack>/addons/addons.json` (+ IPS/BPS), `<family>/out/caps-signatures.json`,
`<family>/out/addons-index.json`, `<family>/out/uc-live.json`, `gate.out`, `SHA1SUMS`.
Report: /home/gyarados/AI/is2l-cloud/results-logs/v104/quant11/K3-gen3-hacks-live.md
