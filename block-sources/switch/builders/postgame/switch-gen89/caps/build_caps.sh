#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
OUT="${1:?usage: build_caps.sh <new output folder>}"
BLOCKS=()
BLOCKS+=(LEVEL255)
BLOCKS+=(EVTOTAL)
python3 tools/capsbuild.py "$OUT" "${BLOCKS[@]}"
