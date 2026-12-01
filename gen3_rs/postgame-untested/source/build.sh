#!/usr/bin/env bash
set -u
W=/path/to/AI/is2l-cloud/unc-gbjp/work/postgame/ruby-sapphire
mkdir -p "$W/logs"
LOG="$W/logs/build-$(date +%Y%m%d-%H%M%S).log"
rm -f "$W/logs/DONE"
cd "$W"
{
  echo "start $(date '+%F %T')"
  python3 -I "$W/tools/build_postgame.py" "$@"
  rc=$?
  echo "rc=$rc end $(date '+%F %T')"
} > "$LOG" 2>&1
ln -sf "$LOG" "$W/logs/latest.log"
echo "$LOG" > "$W/logs/DONE"
