UNTESTED DRAFT (2026-12-03): built and checked on the host only; never run in a game, emulator or device. Nothing here goes to the Un-Nerf Compendium.

# bdsp-q14: Brilliant Diamond / Shining Pearl 1.3.0, ARCEUS, ROAMERS, GIFTS (lane R4, quant14)

bdsp-q8 (lane S1) plus three switchable blocks. Sources, IL2CPP dumps, evpatch and the venv are read in place from
`../bdsp-q8`; nothing there is changed. Switch: one `BLOCKS+=(...)` line per block in `build_q14.sh`, all on.

| Block | What it does | Files |
|---|---|---|
| ARCEUS | At every Hall of Fame entry, a caught Arceus (FE_D05R0116_LEGEND_CLEAR on) sets respawn flag 3919. While 3919 is on, the five "Arceus caught, so hide / refuse" checks in d05r0116 and d05r0117 are skipped (Azure Flute at Spear Pillar, the stairs, Arceus in the Hall of Origin). 3919 clears when Arceus is caught again. The caught flag is never cleared. The retail conditions stay: Azure Flute, National Dex, Legends: Arceus save data. | ev_script (c10r0113, d05r0116, d05r0117) |
| ROAMERS | `EncountDataWork.FukkatuMvPoke`, which `DendouiriWork.GameClear` runs at every Hall of Fame entry, revived only roamer slots with status 2 (knocked out). It now also revives status 3 (caught), which `EncountTools.OnPostBattle` sets on a catch. Mesprit and Cresselia come back as new level 50 roamers. Two instructions are changed at BD 0x1F09B88 (`cmp w8,#1` / `b.ls`). SP uses the same method plus offset. | exefs main (is2l-unc-roamers) |
| GIFTS | At every Hall of Fame entry, the Floaroma gift works WK_SCENE_T03_SP_MADAM (Mew) and WK_SCENE_T03_SP_GENTLEMAN (Jirachi) go from 3 (given) back to 0, so each gift can be received again. The retail conditions stay: Let's Go save data for Mew, Sword/Shield save data for Jirachi, and room in the party or Boxes. | ev_script (c10r0113) |

Outputs:
- `out-20261203-q14-default-recipe`: the all-blocks build. Its gate is in `gate.json`.
- `out-20261203-q14`: q14build layers (POOL form). This holds every single add-on and COMBINED layer, `proofs.json`, `caps-signatures.json` and `addons.json`. The overlay equals the source build for all 1535 valid subsets per game. All 30 bdsp-q8 layers are byte-identical here.
- `out-20261203-q14-w5`: **the newest BDSP build.** It holds all 32 w5-live BDSP folders, copied unchanged (LIVE/POOL variants), plus the 25 new folders. `layers/<bd|sp>/addons.json` is in the W5 shape: conflicts updated and 3455 proofs per game. `caps-signatures.json` is W5's 770 rows plus 52 new rows. `all-blocks-recipe/{LIVE,POOL}`.

Tools: `tools/q14build.py` (`recipe|build|layers`), `tools/test_q14.py`, `tools/compose_w5.py`, `tools/run-*.sh` (run through results-logs/slot2.sh).
