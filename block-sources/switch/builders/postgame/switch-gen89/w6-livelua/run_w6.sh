#!/bin/bash
# lane W6: build one team-source variant of the Scarlet/Violet/Legends: Arceus add-ons, prove the layers, finalize.
set -euo pipefail
cd "$(dirname "$0")"
export TMPDIR=$PWD/tmp-build-$1 PATH=$HOME/.dotnet:$PATH IS2L_GEN_MODE=$1 Q7_GAMES=${Q7_GAMES:-pla,scarlet,violet}
mkdir -p "$TMPDIR"
OUT=${2:?out}
./build_q7.sh "$OUT/all-blocks-recipe"
python3 tools/q7addons.py "$OUT/layers"
for h in build/sv-lua-*/; do ../tools/lua-5.4.7/lua test/mock_sv_hook.lua "$h/is2l_battle_hook.lua" > "$OUT/test-sv-hook-$(basename $h).log" || true; done
python3 tools/q7finalize.py "$OUT"
echo RUN-OK
