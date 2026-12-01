#!/bin/bash
B=/path/to/AI/is2l-cloud/unc-gbjp/work/oak/yellow-jp/b8
L=$B/diffcheck.log
rm -f $B/diffcheck.DONE
rm -rf $B/diffcheck && mkdir -p $B/diffcheck/full $B/diffcheck/inc
: > $L
cd $B/mod && git archive HEAD | tar -x -C $B/diffcheck/full
cd $B/diffcheck/full && patch -p1 -s < $B/out/source/pokeyellow-jp_f282e72a_unnerf.diff >> $L 2>&1 && make yellow yellow11 yellow12 yellow13 >> $L 2>&1
for r in pokeyellow pokeyellow11 pokeyellow12 pokeyellow13; do cmp -s $B/diffcheck/full/$r.gb $B/mod/$r.gb && echo "full $r SAME" >> $L || echo "full $r DIFF" >> $L; done
cd /path/to/AI/is2l-cloud/unc-gbjp/work/oak/yellow-jp/mod && git archive HEAD | tar -x -C $B/diffcheck/inc
cd $B/diffcheck/inc && patch -p1 -s < /path/to/AI/is2l-cloud/unc-gbjp/work/oak/yellow-jp/out/source/pokeyellow-jp_f282e72a_unnerf.diff >> $L 2>&1 && patch -p1 -s < $B/out/source/postgame_build8_vs_build7.diff >> $L 2>&1 && make yellow yellow11 yellow12 yellow13 >> $L 2>&1
for r in pokeyellow pokeyellow11 pokeyellow12 pokeyellow13; do cmp -s $B/diffcheck/inc/$r.gb $B/mod/$r.gb && echo "inc $r SAME" >> $L || echo "inc $r DIFF" >> $L; done
rm -rf $B/diffcheck/full/*.o $B/diffcheck/inc/*.o
date > $B/diffcheck.DONE
