#!/bin/bash
set -u
C=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen67/caps-c5
O="$C/out-caps"
LOG="$C/build-caps.log"
rm -f "$C/DONE-caps"
{
  echo "start $(date -Is)"
  rm -rf "$O"
  mkdir -p "$O"
  python3 -I "$C/tools/caps67.py" --out "$O/both" --signatures "$C/caps-signatures.json"
  echo "both exit $?"
  python3 -I "$C/tools/caps67.py" --out "$O/level" --blocks LEVEL255
  echo "level exit $?"
  python3 -I "$C/tools/caps67.py" --out "$O/ev" --blocks EVTOTAL
  echo "ev exit $?"
  python3 -I "$C/tools/caps67.py" --out "$O/neither" --blocks ""
  echo "neither exit $?"
  python3 -I "$C/tools/check_caps.py" "$O" "$C/caps-signatures.json"
  echo "check exit $?"
  (cd "$O" && find . -type f ! -name SHA1SUMS -print0 | sort -z | xargs -0 sha1sum > SHA1SUMS)
  echo "sha1sums $(wc -l < "$O/SHA1SUMS")"
  echo "end $(date -Is)"
} > "$LOG" 2>&1
touch "$C/DONE-caps"
