UNTESTED DRAFT (2026-12-03, lane L2 quant15): built and applied to copies only; nobody has played it. Nothing here goes to the Un-Nerf Compendium.

# Gens 4-5 retail and hacks (lane R2, REMATCH post-create) on rematch/livegen-q14: LIVE form

A copy of `r2-rematch-g45` (R2; its README is `README.r2.md`). Changes: `tools/pclink.py`, `tools/uc_pc.py` LG and
`tools/dump_pc.py` tables -> `rematch/livegen-q14`; `pc45.py` also points the earlier lanes' `lglink` at that generator.
The gates are R2's (they import W3's and K4's gates), run with the venv python (ndspy) through slot2, LIVE only.
The POOL form has no generator: `r2-rematch-g45/{gen4,gen5,hacks}/out-pool` stay the newest POOL builds.

Outputs (round 7 shapes, per-folder SHA1SUMS): `gen4/out-live/<Game>`, `gen5/out-live/<Game>`, `hacks/out-live/<key>`.
`partial-killed-*` and `partial-race-1042` hold folders of runs that were killed (SIGKILL, two 512 MB Gen 5 gates at once);
they are not outputs. Logs: `gen4/logs`, `gen5/logs`, `hacks/logs`, `logs.rc`.

Checks (host only):
- Gates: every game and hack 0 FAIL (Diamond, Pearl, Platinum 6 add-ons / 20 proofs; HeartGold, SoulSilver, Black, White,
  Black 2, White 2 and the Gen 5 hacks 31 / 45; frp and frp+pieces 6 / 20); 7 post-create signature rows per folder.
- `../l2-tools/ds_compare.py` (SHA-1 on copies, file by file with ndspy): every add-on applied to its base gives R2's ROM byte
  for byte, or differs only in arm9, which holds the q14 generator where R2's held the old one; the not-same_as_build proofs
  (shared-byte pairs shipped as combined add-ons) are exactly R2's. The DS builds link the generator into the shared arm9
  cave, so LEVEL255/EVTOTAL add-ons change too. Logs `*/logs/ds_compare.txt`.
- Unicorn post-create checks (`tools/dump_pc.py` + `tools/uc_pc.py`, `hostchk/`): Diamond 376 cases, Platinum 376, HeartGold 628,
  Black 432, Black 2 376, Following Renegade Platinum 376, Volt White 2 Redux EVless 376, 0 FAIL (= R2's counts).

Supersedes `r2-rematch-g45/gen4/out-live`, `gen5/out-live` and `hacks/out-live`.
