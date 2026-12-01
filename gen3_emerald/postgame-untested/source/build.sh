#!/bin/bash
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
rm -f "$HERE/out/DONE"
mkdir -p "$HERE/out"
python3 "$HERE/src/build.py" --out "$HERE/out" > "$HERE/out/build.stdout.log" 2>&1
echo "exit=$?" > "$HERE/out/DONE"
