#!/bin/bash
# the Gen 2 checks on every post-game variant's LIVE builds (44 REMATCH cases = 22 leaders x 2 rounds, 20 tower cases)
for V in default all_optin rulings_off togepi_egg bills_grandpa phone_gifts kurt_lure_ball elm_everstone metal_coat nugget_bridge; do
  D=gsc/c7variants/$V/roms NG=44 NT=20 /home/gyarados/AI/is2l-cloud/unc-gbjp/work/w1live-q15b/lg/run_gen2_checks.sh
done
