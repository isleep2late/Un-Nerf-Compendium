UNTESTED DRAFT (2026-12-02, round 7): written and built; nothing was played, nothing went to the Compendium.

# Gen 4 Un-Nerf round 7 blocks: Diamond, Pearl, Platinum, HeartGold, SoulSilver

## Source (the UNC block list)
`blocks7_gen4.py`: `BLOCKS` at the top has one line per block, on by default; put `#` in front of a line to leave it out:
LEVEL255 and EVTOTAL (round 6's `../caps-gen4/caps_gen4.py`, imported unchanged), REMATCH, FACILITY255 (needs LEVEL255),
FACILITYHACKMONS. `LADDER` (100, 100, 150, 200, 250, 255) and `N_TEAMS` (8) are right under it.
Run it as `python3 blocks7_gen4.py <newest Un-Nerf post-game ROM> --out <new ROM>`. It needs ndspy 4.2.0 (the same venv as round 6).

- The base builds are `dp/build-q4/*_UnNerf_Postgame.nds`, `platinum/out-q4c/Platinum_UnNerf_Postgame.nds` and
  `hgss/out-q4/*-unnerf-postgame-UNTESTED.nds`.
- Team data: `../../rematch/out/<game>.json` (REMATCH) and `<game>.facility.json` (FACILITYHACKMONS).
- Every mix of blocks uses one ROM layout: the growth table goes in a fixed slot, the REMATCH files sit at fixed
  offsets, and the header's used size is the same for every non-empty mix. This is what lets the add-ons stack.

## Gate
`gate_gen4.py` was run through `results-logs/slot2.sh`. It builds every single block, every pair and the full set,
finds which blocks share bytes, and writes `out-r7/<Game>/`:
- the full ROM;
- one positional-BPS add-on per block, plus a combined add-on for each set of blocks that share bytes;
- `addons.json`, `caps-signatures.json`, `README.md` and `SHA1SUMS`.

It also proves the add-ons: every single add-on, every combined add-on, three mixed pairs and the full set were applied
to a copy of the base build, in both orders, and each came out with the same SHA-1 as the source build.
Log: `logs/gate7-all.out`.

Tools: `tools/g4lib.py` covers the file system, NARCs, Gen 4 message banks and pret enum lists. `tools/addons.py`
writes and applies positional BPS. `tools/gate7.py` is the gate logic, which the Gen 5 gate shares.
