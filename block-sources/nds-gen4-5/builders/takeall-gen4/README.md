UNTESTED (2026-12-08): proven by an ARM emulator test and a libmds boot only; nobody has played it.

# Gen 4 take-all: every starter, both fossils, trading with yourself (Diamond, Pearl, Platinum, HeartGold, SoulSilver)

`takeall4.py ROM OUT REPORT.json [--no-choices] [--no-self-trade]` takes the game's catch-every-Pokemon output
(Diamond `7a3ba199...`, Pearl `a9c8ee0d...`, Platinum `455f83a1...`) and writes the take-all default
(Diamond `dd5bc37d...`, Pearl `d5dfa777...`, Platinum `1086d5dc...`). Same input, same output.

## What it changes
- Starters: the briefcase (Platinum Route 201 / Diamond and Pearl Lake Verity) gets a script that offers the starters
  not yet taken through the game's own starter screen and `GiveMon`; one flag per starter; hidden once all are taken.
  Platinum scripts are assembled from the pokeplatinum decomp (`tools/scripts/make_script_bin.sh`, checked: the
  unmodified script assembles to the ROM's bytes); Diamond and Pearl scripts are edited in place by `dpscr.py`.
- Fossils: the Armor and Skull Fossil rows of the Underground dig table (Platinum overlay 23, D/P overlay 18) get
  the same weight for every trainer ID.
- Trading with yourself: after the Oreburgh City trade is done the trader asks again; the script picks a party slot and
  passes slot | 0x80 to the game's NPC trade. `src/self4.c` (`t4_task`) replaces the trade task: for a marked slot it
  fills the trade scene and copies the chosen Pokemon onto itself instead of giving the trader's, and after the
  scene runs the game's own trade evolution (`GetEvolutionTarget` with the trade class and held item, the link-trade
  evolution scene, heap 26). Other trades run the original task.
- The wrapper goes into an ITCM cave after the current ITCM arena (the arena start literal moves; the overlay table
  moves to the ROM end when the ARM9 grows), never into the arm9 secure area. Function addresses are found by masked
  byte signatures (`games4.py`), because the Platinum Un-Nerf build is recompiled.
- The scripts and messages archives grow; when they no longer fit they are moved to the free space at the ROM end.

## Test
`tests/ut_trade4.py ROM REPORT.json` runs the wrapper from the ROM in Unicorn: NPC trade untouched, self-trade fill and
copy, pass-through states, no evolution, evolution start, wait, finish. PASS on all three defaults and on the
PCEVENTS delivery builds over them (the delivery cave starts right after this one).

## HeartGold and SoulSilver
`takeall_hgss.py BASE RECIPE.json` takes the catch-every-Pokemon output (`115d2614...` / `715b4923...`) and writes the
recipe embedded in `gen4_hgss/hgss_unnerf.py` as `TAKEALL` (feature `takeall`): script overwrites and appended code
for Elm's lab, Oak's lab, Steven in Saffron and Kyle in Violet City, appended message lines, and the trade wrapper
compiled for the ITCM space right after the `exclusives` wrappers. The fill function lives in overlay 23 (npc_trade);
the ARM9 is BLZ-compressed, so `hgss_unnerf.py` does the insert and recompression. `tests/ut_trade4.py` takes a report
with `native` keys cave, task, code, literal, syms (made from the recipe).
