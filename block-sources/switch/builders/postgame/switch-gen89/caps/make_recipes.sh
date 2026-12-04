#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
python3 tools/mkrecipe.py sword spec_swsh
python3 tools/mkrecipe.py shield spec_swsh
python3 tools/mkrecipe.py pla spec_pla
python3 tools/mkrecipe.py scarlet spec_sv
python3 tools/mkrecipe.py violet spec_sv
