#!/bin/bash
# w1_sm83.py on every LIVE Gen 2 build of this lane (REMATCH: 154 cases = 22 leaders x 7 rounds; tower: 50)
export W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/w1live-q15b
export T=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/livegen-q15/tables
D=${D:-gsc/c7blocks/roms}
{
for c in R LR; do for r in pokecrystal:crystal pokecrystal11:crystal; do echo "gen2 $D/$c/${r%%:*} ${r#*:} ${NG:-154} wUNCLGReq"; done; done
for c in R LR; do for r in pokegold:gold pokesilver:silver; do [ -f $W/$D/$c/${r%%:*}.gbc ] && echo "gen2 $D/$c/${r%%:*} ${r#*:} ${NG:-154} wUNCLGReq"; done; done
for c in H FH LRFH; do for r in pokecrystal pokecrystal11; do echo "tower $D/$c/$r crystal ${NT:-50} wUNCLGFReq"; done; done
} | xargs -P 8 -L 1 bash -c 'o=$W/logs/sm83_$(echo $1 | tr / _)_$0.txt; python3 $W/lg/w1_sm83.py $0 $W/$1.gbc $W/$1.sym $T/$2.lgt $3 sym:$4 > $o 2>&1; echo "$0 $1 rc=$? $(tail -1 $o)"'
