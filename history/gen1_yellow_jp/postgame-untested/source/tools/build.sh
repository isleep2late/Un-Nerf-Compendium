#!/bin/bash
B=/path/to/AI/is2l-cloud/unc-gbjp/work/oak/yellow-jp/b8
LOG=$B/build.log
rm -f $B/build.DONE
: > $LOG
cd $B/mod
ok=0
for it in 1 2 3 4; do
  echo "== iteration $it $(date)" >> $LOG
  if make -k yellow yellow11 yellow12 yellow13 > $B/make.out 2>&1; then
    cat $B/make.out >> $LOG
    ok=1
    break
  fi
  cat $B/make.out >> $LOG
  python3 -B $B/fixsizes.py $B/make.out >> $LOG 2>&1 || break
done
echo "RESULT ok=$ok" >> $LOG
if [ $ok = 1 ]; then
  sha1sum pokeyellow.gb pokeyellow11.gb pokeyellow12.gb pokeyellow13.gb | cut -c1-12 >> $LOG
fi
date > $B/build.DONE
