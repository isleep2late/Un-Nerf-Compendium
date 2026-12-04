UNTESTED DRAFT (2026-12-03, lane L2 quant15): built and checked on the host only; never run on a 3DS, an emulator or a device. Nothing here goes to the Un-Nerf Compendium.

# Gens 6-7 retail and hacks (lane Z1 + lane R3) on rematch/livegen-q14

A copy of `live-z1` (Z1; its README is `README.z1.md`) with `z1/livez1.py` and `live/harness.py` LG = `rematch/livegen-q14`
and the build scripts pointed at this folder. `z1/build/liblivegen.so` (the harness reference) is still the OLD generator's
host build, so every harness case compares the q14 ARM blob in code.bin with the pre-cache generator's output. `live-z1`
was not written. `hack-z1` is not rebuilt (R3's `hack-r3` superseded it).

Builds: `build-post.sh` (retail, 16 game/revision rows), `build-extra.sh` (LEFH), `hack-r3/build-r3.sh` (ten hacks), `hack-r3/recheck-r3.sh`.
- Retail: every build exit 0; add-ons and proofs 36/36 ok for all 16; harness LERFH 3296 cases, R 576, H 2288, LR 344, RH 2600,
  RHp 344, RpH 2288, 0 failures (= Z1's counts). Against `live-z1/out-post/addons` (1249 files, SHA-1): only the 48 LIVE
  `exefs/code.ips` files (REMATCH, REMATCH+LEVEL255, FACILITYHACKMONS) and the 16 addons.json differ. caps-signatures.json:
  96 of 1882 rows differ, all LIVE REMATCH / FACILITYHACKMONS rows.
- Hacks: every build exit 0; proofs 40 ok (48 for Supernova Sun and Penumbra Moon); harness LERFH 1916, R 354, LR 212, H 1440, RH 1632,
  LEFH 1440, RHp 212, RpH 1440, v1.0 R 46 / LR 46, 0 failures. Against `live-z1/hack-r3/out-hack/addons` (817 files): only the 30 LIVE
  code.ips files and 10 addons.json differ. hack-r3/caps-signatures.json: 158 of 3052 rows differ.

Supersedes `live-z1/out-post` and `live-z1/caps-signatures.json` (retail), `live-z1/hack-r3/out-hack` and `live-z1/hack-r3/caps-signatures.json` (hacks).
