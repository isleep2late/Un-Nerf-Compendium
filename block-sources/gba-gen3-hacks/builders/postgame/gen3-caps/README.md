**UNTESTED DRAFT (2026-12-02): written and built, never played. Do not use on a save you care about; keep a backup.**

# Gen 3 Un-Nerf: LEVEL255 and EVTOTAL blocks (Ruby, Sapphire, Emerald, FireRed, LeafGreen)

Two optional blocks for the Un-Nerf line, both on by default. To leave one out, comment out its line in `build.sh` before building:

```
BLOCKS+=(LEVEL255)
BLOCKS+=(EVTOTAL)
```

The source is `caps.py`. It reads each decomp's ELF (pokefirered, pokeleafgreen, pokeruby, pokesapphire, pokeemerald). Each site is found by its code pattern and checked by count. Every pre-image is checked on the clean dump and on the newest build. The blocks sit on top of the newest main-line Un-Nerf build (with the all-choices feature). FRLG and R/S also get a g3_inplace recipe (`recipes/*+caps.json`): FRLG adds features F20-level255 and F21-evtotal, R/S adds F12-level255 and F13-evtotal. Building that recipe gives the same ROM.

## LEVEL255
- Maximum level is 255. `gExperienceTables` is rebuilt with 256 levels per curve and every pointer to it is moved. Levels 0-100 are the retail values. The table sits at 0xCA0000 (FRLG), 0x6C4000 (R/S) and 0xE4C000 (Emerald). In the code, the per-curve step goes from 404 to 1024 bytes.
- Past level 100, each curve keeps its own formula. Erratic is the exception: its last piece, n^3(160-n)/100, stops rising at level 120. So past 100 Erratic uses 3n^3/5, which gives the same value at level 100.
- Experience at 255: Medium Fast 16,581,375; Erratic 9,948,825; Fluctuating 52,728,772; Medium Slow 18,947,635; Fast 13,265,100; Slow 20,726,718. Gen 3 stores experience in 32 bits, so no curve has to stop early.
- Level-100 stops lifted:
  - experience gain;
  - the battle exp bar, in every controller;
  - Rare Candy, both the item effect and the party menu;
  - Day Care: the skip, the loop and the level-up step;
  - the exp-to-next-level display on the summary screen;
  - level from experience;
  - the experience cap at the maximum level (FRLG/Emerald).
- No change was needed for evolution or level-up moves. Learnset levels top out at 100 and the compare is 32-bit.
- Ruby/Sapphire extras:
  - The Day Care level-up step has no maximum check, so curve slot 0 holds 0xFFFFFFFF. A level-255 Pokemon in the Day Care then cannot wrap to level 0.
  - The battle healthbox now prints levels from 100 up with three digits.
- Emerald extra: the Day Care level-up step refuses past 255.
- Wild, trainer and battle-facility levels are unchanged. Frontier Open Level follows its retail rule: it matches the highest party level, which can now be above 100.

## EVTOTAL
- The 510 total is raised to 1536 in battle EV gains (MonGainEVs) and vitamins (PokemonUseItemEffects, and FRLG PokemonItemUseNoEffect). 1536 is more than 6 x 255, so every stat can reach 255.
- Unchanged from retail:
  - the per-stat maximum of 255;
  - the vitamin limit of 100 per stat;
  - the EV-lowering berries;
  - the Effort Ribbon check, which still needs 510 or more.

## Outputs (`out-c1/`)
- `both`, `level255` and `evtotal` each hold one set per game and base: `<newest>+caps.gba`, `.full.ips` (applies to the clean ROM) and `.from-newest.ips` (applies to the newest build).
- FRLG and R/S also get `recipe-build/` (g3_inplace: ROM, IPS, BPS, live IPS).
- `neither` writes no files. With no blocks the build gives the newest build byte for byte.
- R/S has both bases: the pipeline Un-Nerf, and the published Un-Nerf (`-published`).
- The post-game IPS of each game still stacks on top (no overlap).
- SHA-1s: `out-c1/SHA1SUMS`. Per-game details: `out-c1/<combo>/<game>/caps-report.json`.
- Detection rows for is2l: `caps-signatures.json`.

## Gate
Run `results-logs/slot2.sh bash gate.sh`. It builds all four combos and then runs `gate.py`, which writes `gate.out`. Nothing was played.

## Known display limits (not changed)
The Gen 3 three-digit stat fields and seven-digit experience fields print wrong digits for values of 1000 or more and 10,000,000 or more. The stored values and the stat math are correct.
