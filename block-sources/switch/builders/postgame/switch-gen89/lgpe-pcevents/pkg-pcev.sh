#!/bin/bash
set -e
cd /home/gyarados/AI/is2l-cloud/results-logs/v106/lgpe-work/switch-gen89
rm -rf reapply-out
export LGPE_PCEV_LIVE=/home/gyarados/AI/is2l-cloud/results-logs/v106/lgpe-work/switch-gen89/lgpe-pcev/out1/live
python3 -B lgpe-u/tools/pkg_lgpe.py /home/gyarados/AI/is2l-cloud/results-logs/v106/comp-lgpe /home/gyarados/AI/is2l-cloud/results-logs/v106/lgpe-work/switch-gen89/out-lgpe-all /home/gyarados/AI/is2l-cloud/results-logs/v106/lgpe-work/switch-gen89/reapply-out > pkg-pcev.log 2>&1 || { tail -30 pkg-pcev.log; exit 1; }
tail -8 pkg-pcev.log
