#!/bin/bash
H=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/za-q14
cd "$H"; exec "$H/../bdsp-q8/tools/venv/bin/python" -I "$H/tools/$1" "${@:2}"
