#!/bin/bash
cd /home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame
V=/home/gyarados/AI/Games/is2l/bundle-2026-10-12/scratch/unnerf-easy/venv/bin/python
$V -I l2-tools/ds_compare.py ds-thumb r2-rematch-g45/gen5/out-live r2-rematch-g45-l2/gen5/out-live > r2-rematch-g45-l2/gen5/logs/ds_compare.txt 2>&1; echo "cmp2 gen5 rc=$?"
$V -I l2-tools/ds_compare.py ds-thumb r2-rematch-g45/hacks/out-live r2-rematch-g45-l2/hacks/out-live > r2-rematch-g45-l2/hacks/logs/ds_compare.txt 2>&1; echo "cmp2 hacks rc=$?"
