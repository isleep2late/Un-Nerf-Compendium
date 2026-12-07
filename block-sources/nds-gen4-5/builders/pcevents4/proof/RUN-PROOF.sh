#!/usr/bin/env bash
set -u
S=/tmp/claude-1000/s/187832928798/scratchpad
B=/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a47/wt-gen4/block-sources/nds-gen4-5/builders/pcevents4
L=/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a47/gen4-r2-logs
run() {
  g=$1 rom=$2 retail=$3 sav=$4 tab=$5 t=$6
  rm -rf $S/pf-$t $S/shots-$t; mkdir -p $S/pf-$t $S/shots-$t
  python3 -u $B/proof/prove_g4.py $g $rom $retail $sav $tab $S/pf-$t $S/shots-$t > $L/proof-$t.log 2>&1
  echo "rc=$?" >> $L/proof-$t.log
}
case ${1:-all} in
  pt|all)
    run PT $S/pt_pce4.nds $S/pt.nds $S/run/a.sav $S/table.tsv pt-green
    run PT $S/pt_pce4_nofree.nds $S/pt.nds $S/run/a.sav $S/table.tsv pt-plant-nofree
    run PT $S/pt_pce4_magic.nds $S/pt.nds $S/run/a.sav $S/table.tsv pt-plant-magic ;;&
  hg|all)
    run HG $S/hg_pce4.nds $S/hg.nds $S/run/hg0.sav $S/table-hg.tsv hg-green ;;&
  ss|all)
    run HG $S/ss_pce4.nds $S/ss.nds $S/run/hg0.sav $S/table-ss.tsv ss-green
    run HG $S/hg_pce4_nofree.nds $S/hg.nds $S/run/hg0.sav $S/table-hg.tsv hg-plant-nofree ;;
esac
