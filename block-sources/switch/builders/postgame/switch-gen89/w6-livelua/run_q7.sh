#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export TMPDIR=$PWD/tmp-build PATH=$HOME/.dotnet:$PATH
mkdir -p "$TMPDIR"
OUT=${1:?out}
./build_q7.sh "$OUT/all-blocks-recipe"
python3 tools/q7addons.py "$OUT/layers"
python3 tools/test_swsh_amx.py sword "$OUT/all-blocks-recipe/sword/atmosphere/contents/0100ABF008968000/romfs/bin/script/amx/tournament.amx" shield "$OUT/all-blocks-recipe/shield/atmosphere/contents/01008DB008C2C000/romfs/bin/script/amx/tournament.amx" > "$OUT/test-swsh-amx.log"
H=$(ls -d build/sv-lua-*/ | head -1)
for h in build/sv-lua-*/; do ../tools/lua-5.4.7/lua test/mock_sv_hook.lua "$h/is2l_battle_hook.lua" > "$OUT/test-sv-hook-$(basename $h).log" || true; done
echo RUN-OK
