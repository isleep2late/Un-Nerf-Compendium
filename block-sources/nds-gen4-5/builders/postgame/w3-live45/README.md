UNTESTED DRAFT (2026-12-02, lane W3-gen4-5): built and applied to copies only; nobody has played it. Nothing went to the Compendium.

# Lane W3-gen4-5: LIVE (on-the-fly) teams for REMATCH and FACILITYHACKMONS in Gens 4-5

Owner ruling 2026-12-02 ~16:20: hackmons teams are generated on the fly, as MultiBot does, in every game.

Games: Diamond, Pearl, Platinum, HeartGold, SoulSilver (`gen4/`), Black, White, Black 2, White 2 (`gen5/`).

## The switch
- `gen4/live_gen4.py` and `gen5/live_gen5.py` hold `SOURCE = "LIVE"` at the top (or `--source LIVE|POOL`):
  - **LIVE** (default): REMATCH parties and facility sets are made in the game when the game reads them, by the shared
    generator (`../../rematch/livegen`, linked unchanged), seeded from the game's own Mersenne Twister.
  - **POOL**: exactly the lane R8a build (baked teams and pool sets), byte for byte.
- The BLOCKS list stays in lane E2's `../e2-gen45/gen4/blocks_gen4.py` / `../e2-gen45/gen5/blocks_gen5.py` (one line per
  block; comment a line out to drop it). Lanes R8a and E2 are imported unchanged; their folders are not written.

## How LIVE is wired
- Both generations read a trainer party and a facility set through tail-call wrappers `ldr r3, =Reader; bx r3`
  (reader args: destination, archive, member). LIVE points the wrapper's literal at `lg_hook` (REMATCH: the
  trainer-party wrapper; FACILITYHACKMONS: the set readers). `lg_hook` calls the game's reader first (so the baked
  POOL bytes are read and stay the fallback on any generator error), then overwrites them:
  - REMATCH: the six members of a rematch trainer (ranges by leader, theme type from `rematch/out/<game>.json`;
    Champion/Red/Blue mixed). Level, trainer data and lines as before; difficulty 255.
  - FACILITYHACKMONS: one generated single set per set number (item clause), 64-entry cache so re-reads agree,
    new sets exclude the last three new sets' species and items.
- Code: `src/lg_glue_ds.c` (hook), `tools/lglink.py` (compile + link: earlier lanes' helpers first, then the hook,
  `livegen.o`, the table, a zeroed state block), all into an ITCM code cave:
  - Gen 4: lane E2's cave (in every non-empty mix), so the ARM9 and header match across mixes and add-ons stack.
    The ARM9 grows by about 17 KB; the first overlay files after it move to a fixed slot after the moved overlay table.
  - Gen 5: a cave appended to the ITCM autoload block in mixes with REMATCH or FACILITYHACKMONS (Gen 5 ships every
    subset as its own add-on); the ARM9 overlay table and the first overlay files move to free space.
- Every game had room: no game keeps POOL as its default for lack of space.

## Outputs
- `gen4/out-live/<Game>/`, `gen4/out-pool/<Game>/`, `gen5/out-live/<Game>/`, `gen5/out-pool/<Game>/`: all-blocks ROM,
  add-ons (`*.addon-<blocks>.bps`), `addons.json` (with `source`), `caps-signatures.json` (rows carry `variant`:
  `LIVE` for LIVE-only rows, `LIVE,POOL` for the rest), README (first line UNTESTED DRAFT), SHA1SUMS.
- Host check: `tools/dump_live.py` (venv python) + `tools/uc_test.py` (system python3, unicorn): the patched wrappers,
  `lg_hook` and the generator run on synthetic memory; results compared with the host `livegen.c` (`logs/uc_test.txt`).
