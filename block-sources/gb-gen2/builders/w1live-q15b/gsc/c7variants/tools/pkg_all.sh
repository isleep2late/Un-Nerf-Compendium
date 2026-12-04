#!/bin/bash
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/w1live-q15b/gsc/c7variants
export PATH=/home/gyarados/.local/bin:$PATH
for V in default all_optin rulings_off togepi_egg bills_grandpa phone_gifts kurt_lure_ball elm_everstone metal_coat nugget_bridge; do
  rm -rf $W/$V/out
  python3 -I $W/tools/pkgv_w1.py $W/$V > $W/$V/pkg.log 2>&1; echo "$V pkg rc=$? $(grep -c MATCH $W/$V/pkg.log) MATCH lines, $(grep -c MISMATCH $W/$V/pkg.log) mismatch"
done
