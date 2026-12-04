#!/bin/bash
# Lane W1: every variant, LIVE and POOL configs, plus the C (round 7 bytes) checks
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/w1live-q15b/gsc/c7variants
for V in default all_optin rulings_off togepi_egg bills_grandpa phone_gifts kurt_lure_ball elm_everstone metal_coat nugget_bridge; do
  : > $W/$V/build.log
  $W/tools/build.sh $W/$V n L R F H LR RF FH LRFH RP HP LRP RFP FHP LRFHP RPC LRPC RFPC LRFHPC
  echo "$V: $(grep -c 'exit 0' $W/$V/build.log) ok, $(grep 'exit' $W/$V/build.log | grep -vc 'exit 0') failed"
done
