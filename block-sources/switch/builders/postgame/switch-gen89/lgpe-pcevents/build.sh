#!/bin/bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
OUT="${1:?usage: build.sh <new out folder> [switch-gen89 work folder]}"
WORK="${2:-$(dirname "$PWD")}"
for g in lgp lge; do
  gcc -O1 -Wall -o "${TMPDIR:-/tmp}/is2l-lgpe-pcev-host" test/host_test.c
  "${TMPDIR:-/tmp}/is2l-lgpe-pcev-host" data/events_$g.bin data/vectors_$g.txt
done
python3 build_pcev.py --work "$WORK" --out "$OUT"
python3 test/emu_pcev.py "$OUT/core" data "$OUT/delivered"
if [ -n "${PKHEX_CORE:-}" ]; then
  dotnet build gen -c Release -o "$OUT/gen" -p:PKHeXCore="$PKHEX_CORE" >/dev/null
  dotnet "$OUT/gen/gen.dll" check "$OUT/delivered"
fi
