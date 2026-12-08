#!/usr/bin/env bash
set -u
W=/path/to/AI/is2l-cloud/unc-gbjp/work/postgame/gsc
LOG=$W/build.log
rm -f "$W/DONE" "$W/FAILED"
exec > "$LOG" 2>&1
echo "start $(date '+%F %T')"
cd "$W"
python3 -I tools/apply_postgame.py || { echo apply-failed; touch "$W/FAILED" "$W/DONE"; exit 1; }
rc=0
( cd pokecrystal && nice -n 10 make -j4 crystal crystal11 ) || rc=1
( cd pokegold && nice -n 10 make -j4 gold silver ) || rc=1
if [ $rc = 0 ]; then
  python3 -I tools/mkpatch.py || rc=1
fi
echo "end $(date '+%F %T') rc=$rc"
[ $rc = 0 ] || touch "$W/FAILED"
touch "$W/DONE"
