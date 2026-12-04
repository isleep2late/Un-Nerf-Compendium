#!/bin/bash
H=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/bdsp-q14-l2
export Q8TMP=$H/tmp
cd "$H"
"$H/../bdsp-q8/tools/venv/bin/python" -I "$H/tools/compose_w5.py" "$@"
