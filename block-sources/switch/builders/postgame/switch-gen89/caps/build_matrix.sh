#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
OUT="${1:?usage: build_matrix.sh <new output folder>}"
mkdir "$OUT"
python3 tools/capsbuild.py "$OUT/both" LEVEL255 EVTOTAL
python3 tools/capsbuild.py "$OUT/level255-only" LEVEL255
python3 tools/capsbuild.py "$OUT/evtotal-only" EVTOTAL
python3 tools/capsbuild.py "$OUT/neither" 
