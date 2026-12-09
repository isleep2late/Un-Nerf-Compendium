#!/bin/bash
set -euo pipefail
OUT=${1:?usage: build_unify.sh <new output folder>}
BLOCKS=()
BLOCKS+=(STARTERS)
BLOCKS+=(BOTHOPTIONS)
BLOCKS+=(LEGENDS)
BLOCKS+=(REMATCH)
BLOCKS+=(LEVEL255)
BLOCKS+=(EVTOTAL)
BLOCKS+=(FACILITY255)
BLOCKS+=(FACILITYHACKMONS)
BLOCKS+=(ARCEUS)
BLOCKS+=(ROAMERS)
BLOCKS+=(GIFTS)
BLOCKS+=(GYMTEAMS)
BLOCKS+=(PCEVENTS)
HERE=$(cd "$(dirname "$0")" && pwd)
exec "$HERE/tools/run-u.sh" build "$OUT" "${BLOCKS[@]}"
