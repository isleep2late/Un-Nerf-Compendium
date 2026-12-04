#!/bin/bash
set -u
cd /home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/r2-rematch-g45-l2
V=/home/gyarados/AI/Games/is2l/bundle-2026-10-12/scratch/unnerf-easy/venv/bin/python
$V gen5/gate_pc5.py LIVE "White Version 2" > gen5/logs/gate-LIVE.W2.out 2>&1; echo "seq gen5 W2 rc=$?"
$V hacks/gate_pc_hack5.py LIVE bb2r+pieces bb2r-evless+pieces vw2r+pieces vw2r-evless+pieces > hacks/logs/gate5-LIVE.pieces.out 2>&1; echo "seq hack5 pieces rc=$?"
cd ..
$V l2-tools/ds_compare.py ds-thumb r2-rematch-g45/gen5/out-live r2-rematch-g45-l2/gen5/out-live > r2-rematch-g45-l2/gen5/logs/ds_compare.txt 2>&1; echo "seq cmp gen5 rc=$?"
$V l2-tools/ds_compare.py ds-thumb r2-rematch-g45/hacks/out-live r2-rematch-g45-l2/hacks/out-live > r2-rematch-g45-l2/hacks/logs/ds_compare.txt 2>&1; echo "seq cmp hacks rc=$?"
