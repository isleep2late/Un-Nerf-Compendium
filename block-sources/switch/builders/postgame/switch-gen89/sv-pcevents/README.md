# Scarlet / Violet: PCEVENTS (event Pokémon from every Pokémon Center) - UNTESTED

Nothing here has run on a game, an emulator with a ROM, or a device. Build gate only: host C test, Unicorn run of the
AArch64 module, Lua mock test, PKHeX legality of every delivered Pokémon.

## What the player sees
Talk to the nurse at any Pokémon Center (or use a self-service healing machine). Her normal talk runs first. Then, while
at least one event Pokémon has not been received and a Box slot is free, one Yes/No line the game already has is shown
("Is this Pokémon yours?"). No ends it. Yes puts one random not-yet-received event Pokémon into the first free Box
slot and shows the game's own "You received [Pokémon]!" line. One per talk, until none remain. Boxes full or nothing
left: nothing is shown. The party is never touched and nothing is ever replaced.

## How it works
- `data/<game>.pcev`: one ready PK9 per legal WC9 Pokémon card that PKHeX can give to that version (made by `pkx/`,
  PKHeX.Core `EncounterEvent.MGDB_G9` -> `WC9.ConvertToPKM`, kept only when `LegalityAnalysis` says valid and the match
  is the card). `data/<game>.tsv` lists them, `data/<game>.skipped.tsv` the cards PKHeX could not make legal (HOME-only
  gifts and two cards with no legal language here).
- `src/pcev_core.h`: PK9 decrypt/encrypt, Box checks, the pick and the trainer fill. For a card that takes the
  player's ID it writes the player's TID/SID/gender and OT name and keeps the card's shiny state for the new ID; for a
  card with its own OT it writes the player as the handling trainer. Checksum and encryption are redone.
- `src/live_sv_pcev.c`: the LIVE `subsdk9` module (lane Z2's `live_z2.c`) with the PCEVENTS handler added. It shares
  the existing hook on `math.randomseed` (main 0x4DBA4); the Lua side calls `math.randomseed(0x4953324C50000000, op)`.
  The Boxes are found through the save pointer chain `[[[[[main+0x47350D8]+0xD8]+0x8]+0xB8]+0x30]+0x9D0` (the chain
  the community Box tools use; not confirmed statically here) and are accepted only when all 960 slots decrypt with a
  good checksum. If the chain fails, RW memory is searched for an empty-slot pattern and the 960-slot block around it.
  The trainer comes from `MyStatus` (`...+0xB8]+0x0]+0x40`, checked: version byte, gender, language, name) or, failing
  that, from the first never-traded Pokémon of this version in the Boxes. Any failed check means nothing is delivered.
- "Already received" = the card's encryption constant is in a Box, or it was given this session, or its bit is set in
  the work values `WEVT_IS2L_PCEV_<n>` (same unproven mechanism as `WEVT_IS2L_REMATCH_*`). A received Pokémon moved to
  the party and saved may be offered again in a later session if those work values do not persist.
- `tools/build_pcev.py`: builds the module (text grows from 0x8000 to 0x20000, so one instruction of the LiveCore row
  changes: the module's data offset) and the Lua hook, which is added in front of the battle hook in
  `main_dynamic.blua` by `sv-unify/unify.py` block `PCEVENTS`. The hook wraps the Pokémon Center talk classes
  `C3A4B7F869AB8A23C` and `C3A4B82869AB8A755` (`mainBody`).
- Reply channel: the module answers by setting the seed to `0x504345 + code`; the hook reads the code from the first
  `math.random(0, 0xFFFFFFFF)` (table made with stock Lua 5.4.7) and then re-seeds from a value drawn before.

## Rebuild
1. `pkx/`: `dotnet build -c Release -o bin/out`, then `dotnet bin/out/pkx.dll gen scarlet data/scarlet.pcev data/scarlet.tsv`
   (same for violet). PID, EC and IVs are drawn at that point, so a rebuilt table differs from the shipped one.
2. `../sv-unify/build.sh <out> <clean inner files>` (the `BLOCKS+=(PCEVENTS)` line turns it on or off).

## Checks
- `src/pcev_host.c` (host build of the same core): every card delivered once into an empty Box image with another
  trainer, then `pkx check`: all legal.
- `tools/emu_pcev.py`: Unicorn runs the patched main hook, the module and the handler on synthetic memory: pointer
  chain and scan paths, every card once, none twice, a damaged Box refused, other seeds passed through; the Box images
  it leaves are checked with `pkx check`.
- `test/mock_pcev.lua`: the Lua hook against stand-in game functions.

## Needs a device run
- The pointer chain on 3.0.1 (the scan and the Box-derived trainer are the fallback).
- That the game shows the written Box slot without a reload (community tools write Boxes the same way).
- That `S7EE10575FE8DA205` / `S6BD3B70E1664C014` show the two lines from `ajito_honoo_010` / `common_scr` after the
  nurse's talk has ended, and that the work values persist.
- The Pokédex is not updated by the delivery itself.
