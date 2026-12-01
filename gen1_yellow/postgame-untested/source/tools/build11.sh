#!/usr/bin/env bash
B=/path/to/AI/is2l-cloud/unc-gbjp/work/oak/en-rby/b11
L=$B/build11.log
rm -f $B/build11.DONE
{
echo "start $(date)"
cd $B/pokered && make -j8 2>&1; echo "pokered exit $?"
cd $B/pokeyellow && make -j8 2>&1; echo "pokeyellow exit $?"
echo "end $(date)"
} > $L 2>&1
touch $B/build11.DONE
