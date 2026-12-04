#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
OUT="${1:?usage: gate.sh <new output folder>}"
./make_recipes.sh
python3 tools/emutest_swsh.py sword
python3 tools/emutest_swsh.py sword LEVEL255
python3 tools/emutest_swsh.py shield
python3 tools/emutest_swsh.py shield LEVEL255
python3 tools/emutest_swsh.py sword LEVEL255 EVTOTAL
python3 tools/emutest_core.py pla spec_pla
python3 tools/emutest_core.py scarlet spec_sv
python3 tools/emutest_core.py violet spec_sv
./build_matrix.sh "$OUT"
./build_caps.sh "$OUT/default-recipe"
cmp "$OUT/both/SHA1SUMS" "$OUT/default-recipe/SHA1SUMS" && echo "default recipe == both"
echo GATE-OK
