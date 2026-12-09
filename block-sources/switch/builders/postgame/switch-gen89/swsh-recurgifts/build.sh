#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
OUT="${1:?usage: build.sh <new out folder>}"
WORK="${SWSH_WORK:-/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89}"
python3 test_recur.py "$WORK" | tail -1
python3 build_recur.py --work "$WORK" --out "$OUT"
