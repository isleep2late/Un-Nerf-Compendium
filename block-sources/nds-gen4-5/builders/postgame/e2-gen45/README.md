UNTESTED DRAFT (2026-12-02, lane E2): built and applied to copies only; nobody has played it. Nothing went to the Compendium.

# Lane E2: Gen 4-5 FACILITY255 mode check and FACILITYHACKMONS EV spread

- `gen4/blocks_gen4.py` (UNC source: BLOCKS list at the top) + `gen4/e2gen4.py` (the new code), `gen4/gate_gen4.py`,
  outputs in `gen4/out-e2/<Game>/` (Diamond, Pearl, Platinum, HeartGold, SoulSilver).
- `gen5/blocks_gen5.py` + `gen5/e2gen5.py`, `gen5/gate_gen5.py`, outputs in `gen5/out-e2/<Game>/` (Black, White, Black2, White2).
- Bases and REMATCH are round 7's, unchanged. Round 7 folders are not touched.
- Emerald's part of the lane is in `../gen3-e2/`.

FACILITY255: singles/doubles get 255 for both sides; multi and link multi keep the retail level rule.
FACILITYHACKMONS: the frontier EV split literal 510 becomes 1530, so every flagged stat of a pool set gets 255.
Details: each game's README in its out-e2 folder and results-logs/v104/quant7/E2-gen4-5-facility.md.
