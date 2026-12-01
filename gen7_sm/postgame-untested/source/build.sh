#!/bin/bash
set -u
W=/path/to/AI/is2l-cloud/unc-gbjp/work/postgame/gen67
LOG="$W/build.log"
rm -f "$W/DONE"
{
  echo "start $(date -Is)"
  if [ ! -f "$W/code-clean/meta.json" ]; then
    python3 "$W/tools/extract_code.py" || { echo "extract FAILED"; }
  fi
  python3 "$W/tools/build_postgame.py"
  echo "build_postgame exit $?"
  python3 "$W/tools/make_reset_table.py"
  echo "make_reset_table exit $?"
  python3 -c "import json; json.load(open('/path/to/AI/is2l-cloud/results-logs/v104/draft/gen67-reset-table.json')); print('json parses')"
  echo "end $(date -Is)"
} > "$LOG" 2>&1
touch "$W/DONE"
