#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
OUT="${1:?usage: build.sh <new out folder>}"
WORK="${SWSH_WORK:-/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89}"
for g in sword shield; do
  gcc -O1 -Wall -o "${TMPDIR:-/tmp}/is2l-pcev-host" test/host_test.c
  "${TMPDIR:-/tmp}/is2l-pcev-host" data/events_$g.bin test/vectors_$g.txt
done
python3 test/test_amx.py "$WORK" | tail -1
python3 build_pcevents.py --work "$WORK" --out "$OUT"
