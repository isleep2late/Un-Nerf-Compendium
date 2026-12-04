#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export TMPDIR=$PWD/tmp-build PATH=$HOME/.dotnet:$PATH
mkdir -p "$TMPDIR"
OUT=${1:?out}
./build_q8.sh "$OUT/all-blocks-recipe"
python3 tools/q8build.py layers "$OUT/layers"
python3 tools/q8build.py finalize "$OUT"
python3 test/emutest_q8.py > "$OUT/test-emu-q8.log"
python3 test/test_returns.py "$OUT/all-blocks-recipe" > "$OUT/test-returns.log"
python3 test/test_kumite_fb.py "$OUT/all-blocks-recipe" > "$OUT/test-kumite-fb.log"
python3 ../q7blocks/tools/test_swsh_amx.py sword "$OUT/all-blocks-recipe/sword/atmosphere/contents/0100ABF008968000/romfs/bin/script/amx/tournament.amx" shield "$OUT/all-blocks-recipe/shield/atmosphere/contents/01008DB008C2C000/romfs/bin/script/amx/tournament.amx" > "$OUT/test-swsh-amx.log"
(cd "$OUT" && find . -type f ! -name SHA1SUMS -print0 | sort -z | xargs -0 sha1sum > SHA1SUMS)
echo RUN-OK
