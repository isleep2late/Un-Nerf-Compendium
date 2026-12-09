#!/bin/bash
H=$(cd "$(dirname "$0")/.." && pwd)
export Q8TMP=$H/tmp
export GYMDATA=${GYMDATA:-$(cd "$H/../../../../../../shared/gymteams/data" && pwd)}
cd "$H"
exec "$H/../bdsp-q8/tools/venv/bin/python" -I "$H/tools/${UTOOL:-q14build.py}" "$@"
