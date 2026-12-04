# Gen 4 Un-Nerf caps blocks: LEVEL255 and EVTOTAL (UNTESTED, build gate only)

Diamond, Pearl (USA Rev 5), Platinum (Un-Nerf Full rev 1 builds), HeartGold, SoulSilver (USA). Nothing here went to the Compendium.

## Source
- `caps_gen4.py` is the Un-Nerf source for the two blocks. The `BLOCKS` list at its top holds one line per block
  (`"LEVEL255",` and `"EVTOTAL",`); comment a line out (`#`) to leave that block out, then run
  `python3 caps_gen4.py <Un-Nerf ROM> --out <new ROM>` (needs ndspy 4.2.0). `--blocks` overrides the list,
  `--check` only checks the bytes, `--signatures` writes the is2l signature rows.
- Every site is checked against its retail bytes first; a ROM already carrying a block is refused.
- The blocks are a binary step after the existing Un-Nerf, post-game and starters recipes, so the code layout of
  every earlier build stays identical (RAM addresses used by is2l do not move).
- `tools/gen_tables.py` (site finder output), `tools/asm_growth.py` (assembles the two rewritten functions with
  arm-none-eabi-as), `tools/findsites.py` (Platinum-anchored site matcher), `tools/verify_caps.py` (signature check).

## LEVEL255 (per game: 18 code sites and the growth table)
- Growth table NARC (DP `poketool/personal/growtbl.narc`, Pt `poketool/personal/pl_growtbl.narc`, HGSS `a/0/0/3`)
  goes from 101 to 256 levels per curve; levels 0-100 are retail; 101-255 follow each curve's formula. Erratic's
  98-100 formula n^3(160-n)/100 falls after level 120, so past 100 Erratic uses 3n^3/5 (equal to 600000 at 100).
  Largest value: Fluctuating level 255 = 52,728,772, fits the 32-bit experience field; no curve stops early.
  The file grows to 8308 bytes and is moved to the end of the used ROM area (FAT, used size, header CRC updated).
- Experience lookup (`GetExpByGrowthRateAndLevel`) allocates a 1032-byte table; level-from-experience
  (static 101-entry table) is rewritten to use the same heap table and scan levels 1-255.
- Lifted 100 -> 255: experience-gain cap (two calls), level-up experience cap; the level-up check now stops only
  when level+1 wraps to 0 (u8); Rare Candy check and use; battle experience; Day Care withdraw experience;
  HGSS Pokewalker return experience; summary screen, battle experience bar and battle party screen experience
  displays; DP/Pt Poketch Day-Care Checker level display.
- Left retail: wild/trainer levels, Battle Hall (Pt) and Battle Arcade (HGSS) level clamps, link battle rules,
  Bug-Catching Contest scoring, AI facility EVs. Gen 4 has no Exp. Candy; level-up moves and evolutions have no
  level-100 check. HGSS `pbr/growtbl.narc` and Platinum's unused `growtbl.narc` are not read in play and are unchanged.
- Known limit (owner decision): the summary screen and the in-battle party screen keep the level in a 7-bit
  field next to the hide-gender bit; levels 128-255 show there as level-128 and their experience bar uses that.

## EVTOTAL (per game: 3 code sites)
- The 510 constant becomes 1530 (6 x 255) in the vitamin check, the vitamin apply clamp and battle EV gain
  (Pokerus, Macho Brace and power items share that function). Per-stat max stays 255; the vitamin per-stat 100 cap
  and EV-lowering berries are unchanged. Gen 4 has no wings, Super Training or Poke Jobs.

## Outputs (`out-caps/`, SHA-1 in `out-caps/SHA1SUMS`)
- Per game: `<Game>_UnNerf_Postgame.caps-{both,level,ev}.nds`, each with `.from-clean.bps` and `.from-neither.bps`;
  "neither" is the untouched newest build (dp/build-q4, platinum/out-q4c, hgss/out-q4).
- Gate (`build-caps.sh`, run through slot2.sh): each output built, each BPS applied to a copy of its source (clean
  ROM or neither build) and byte-identical, a second pass refused, and `tools/verify_caps.py` read every signature
  row back from all four outputs per game (110 rows, 0 bad).
- `caps_gen4.py --check` also passes on the clean D/P/HG/SS ROMs, the DP and HGSS all-starters builds, Platinum
  Un-Nerf Full q4c and its NatDexGate post-game build.

## is2l detection
`caps-signatures.json`: rows {game, revision, block, where, offset, retail_hex, patched_hex, ram}. DP and Platinum
code is uncompressed (offset = ROM file offset, ram = running address); HGSS arm9 and overlays are compressed
(offset is `ram:<address>`, read it in running memory). The growth-table row is the NARC's first BTAF entry
(file offset 0x1C): 0x194 end retail, 0x400 with LEVEL255.
