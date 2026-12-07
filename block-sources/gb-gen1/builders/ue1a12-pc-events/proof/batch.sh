#!/bin/bash
cd /home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a12/work
S=/home/gyarados/AI/is2l-cloud/results-logs/slot2.sh
run() { n=$1; shift; "$S" python3 tools/proof_main.py "$@" > logs/$n.log 2>&1; echo "== $n rc=$? $(tail -1 logs/$n.log)"; }
mkdir -p logs runs
for x in blue red; do cp t/base_blue.sav runs/$x.sav; done
cp t/base_yellow.sav runs/yellow.sav
for k in nomark nofull noot unsaved nodvs nostats; do cp t/base_blue.sav runs/plant-$k.sav; done
rm -rf runs/blue runs/red runs/yellow runs/plant-*/
run blue t/pc-blue.gbc t/pc-blue.sym runs/blue.sav runs/blue blue &
sleep 31
run red t/pc-red.gbc t/pc-red.sym runs/red.sav runs/red red &
sleep 31
OLD_MAP=41 run yellow t/pc-yellow.gbc t/pc-yellow.sym runs/yellow.sav runs/yellow yellow &
for k in nomark nofull noot unsaved nodvs nostats; do
sleep 31
run plant-$k plant/t-$k/pokeblue.gbc plant/t-$k/pokeblue.sym runs/plant-$k.sav runs/plant-$k blue &
done
wait
