#!/usr/bin/env bash
W=/path/to/AI/is2l-cloud/unc-gbjp/work/postgame/platinum
rm -f $W/build/DONE-queue
VARIANT=relaxed bash $W/build.sh; echo "relaxed exit $?" > $W/build/queue-status.txt
VARIANT=natdex bash $W/build.sh; echo "natdex exit $?" >> $W/build/queue-status.txt
touch $W/build/DONE-queue
