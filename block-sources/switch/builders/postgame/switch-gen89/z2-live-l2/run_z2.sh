#!/bin/bash
# UNTESTED DRAFT - lane Z2-sv-pla-live: native LIVE for Scarlet/Violet + Legends: Arceus. Run through results-logs/slot2.sh.
# Usage: run_z2.sh <new out folder>
# Team source switch: IS2L_GEN_MODE=NATIVE (LIVE, default here) builds the subsdk9 route; POOL = lane W6's
# out-20261202-w6-pool (unchanged, not rebuilt here).
set -euo pipefail
cd "$(dirname "$0")"
OUT=$(readlink -f "${1:?new out folder}")
[ -e "$OUT" ] && { echo "refusing an existing folder" >&2; exit 2; }
export IS2L_GEN_MODE=${IS2L_GEN_MODE:-NATIVE} PATH=$HOME/.dotnet:$PATH Q7_GAMES=${Q7_GAMES:-pla,scarlet,violet}
export TMPDIR=$PWD/tmp-build; mkdir -p "$TMPDIR" "$OUT/logs"
python3 tools/build_z2.py build/core | tee "$OUT/logs/build_core.txt"
for g in scarlet violet; do python3 tools/mk_trdata.py $g build/trd/$g.trdata.bin > "$OUT/logs/trdata-$g.txt"; done
Z2_SEEDS=${Z2_SEEDS:-5} python3 tools/emu_z2.py build/core "$OUT/logs" | tee "$OUT/logs/emu.txt"
python3 tools/q7build.py "$OUT/all-blocks-recipe" LEVEL255 EVTOTAL REMATCH FACILITY255 FACILITYHACKMONS > "$OUT/logs/all-blocks.txt"
python3 tools/q7addons.py "$OUT/layers"
python3 tools/q7finalize.py "$OUT"
python3 -c "import sys,json; sys.path.insert(0,'src'); import os; os.environ['IS2L_GEN_MODE']='NATIVE'; import sv_blocks as S; open('build/carriers.tsv','w').write(''.join(f'{i}\t{t}\n' for i,(t,_) in enumerate(S.native_carriers('scarlet')))); assert S.native_carriers('scarlet')==S.native_carriers('violet')"
for h in build/sv-lua-*/; do ../tools/lua-5.4.7/lua test/mock_sv_native.lua "$h/is2l_battle_hook.lua" build/carriers.tsv > "$OUT/logs/mock-sv-native-$(basename $h).log" || true; done
echo RUN-OK
