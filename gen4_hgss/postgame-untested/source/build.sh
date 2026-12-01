#!/bin/bash
set -uo pipefail
W=/path/to/AI/is2l-cloud/unc-gbjp/work/postgame/hgss
PRISTINE=$HOME/AI/pret/pokeheartgold
PY=/path/to/AI/Games/is2l/bundle-2026-10-12/scratch/unnerf-easy/venv/bin/python
LOG=$W/build/build.log
mkdir -p $W/build
rm -f $W/build/DONE $W/build/FAILED
exec > "$LOG" 2>&1
date
run() { echo "+ $*"; "$@" || { echo "FAILED: $*"; touch $W/build/FAILED $W/build/DONE; exit 1; }; }
cd $W
run python3 tools/gen_msg_headers.py pokeheartgold/files/msgdata/msg build/gen/msgdata/msg
run python3 tools/apply_postgame.py
rm -rf build/scr build/scr_pristine
S=files/fielddata/script/scr_seq
while read f; do
  run tools/asm_script.sh $W/pokeheartgold build/gen build/scr $W/pokeheartgold/$S/$f
  run tools/asm_script.sh $PRISTINE build/gen build/scr_pristine $PRISTINE/$S/$f
done < build/changed_scripts.txt
run $PY tools/build_rom.py
cd $W/out && sha1sum *.nds > SHA1SUMS && cat SHA1SUMS
date
echo OK
touch $W/build/DONE
