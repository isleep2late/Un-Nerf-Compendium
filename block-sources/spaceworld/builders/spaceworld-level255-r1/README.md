UNTESTED DRAFT (2026-12-03, lane R1 (quant14)): built and applied on copies only; nothing booted, played or emulated.

# SPACEWORLD-LEVEL255: Space World 1997 Gold/Silver demos (Japanese and English), levels up to 255
Source trees: `jp/` (copy of spaceworld/postgame/jp: pret pokegold-spaceworld + Save + Un-Nerf) and `en/` (copy of
spaceworld/postgame/en: pokegold-spaceworld-en f4abc3d + Save + Un-Nerf). spaceworld/postgame is left as it was.

## Switch (UNC source)
- Japanese: `jp/constants/battle_constants.asm` line `DEF UNC_LEVEL255 EQU 1`. Comment it out and the build is the Un-Nerf build byte for byte.
- English: `en/constants/battle_constants.asm` line `UNC_LEVEL255 EQU 1`. Same rule.

## What it changes (Japanese source: `IF DEF(UNC_LEVEL255)` blocks; same-size replacements, no code moves)
- `engine/unnerf/level255.asm` (142 bytes, ROM0 $0068): the helpers, placed over the unreferenced high-home overdump bytes. The
  overdump INCBIN starts that many bytes later.
- The maximum level comes from the growth rate: 255, but Medium Slow 245 and Slow 237. Those are the last levels whose experience
  fits the three-byte field: 16,771,335 and 16,640,066.
- CalcLevel: the level loop stops past the maximum (`UnNerfCalcLevelExp`).
- Battle experience:
  - the three-byte add saturates instead of wrapping (`UnNerfExpCarry`);
  - the experience cap is the maximum level's experience (`UnNerfMaxLevelExp`).
- Rare Candy refuses only at the maximum (`UnNerfLevelVsCapHL`).
- Stats screen: the next level and the experience to it stop at the maximum (`UnNerfTempMonNextLevel`, `UnNerfTempMonExpToNext`).
- Experience bar: at the maximum it shows full (`UnNerfExpBarEntry`).
- Obedience with the eighth badge: 255. A traded level-255 Pokemon with all badges can still disobey; there was no byte to spare.
- Psywave: the 1.5 x level saturates at 255.
- Link trade check: levels above 100 are no longer rejected.
- Left as they were: the debug fight menu's level picker (debug builds only, levels 1-100).
- English: `en/engine/unnerf/level255_en.asm` comes from `gen_en.py`. It holds the same bytes as fixed sections, from the Japanese Gold
  debug build. The English demo keeps that code at the same addresses; `gen_en.py` checks every site and 8 bytes around it. Rare Candy
  sits one byte earlier in the English build and is edited in `en/engine/dumps/bank03.asm`.

## Build and proof
- `build-jp.sh` and `build-en.sh` (through slot2) build the switch on and off: `out/jp-{on,off}`, `out/en-{on,off}`.
- `package.py` writes `out/addons/<rom>/{LEVEL255.ips,LEVEL255.bps,addons.json,SHA1SUMS}`, `out/caps-signatures.json` and `out/proof.json`.
  - `out/package.out` PACKAGE PASS, 22 checks.
  - For each of the five [Save] [Un-Nerf] ROMs, the switch-off build equals the postgame output byte for byte.
  - The IPS and the BPS applied to a copy of that output equal the switch-on build.
  - Experience stays under 2^24 at each cap.
