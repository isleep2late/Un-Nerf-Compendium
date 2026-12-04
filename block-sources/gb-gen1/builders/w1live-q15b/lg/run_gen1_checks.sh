#!/bin/bash
# runs w1_sm83.py gen1 on every LIVE Gen 1 ROM of this lane (65 cases each: 5 per leader, levels 100-255)
export W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/w1live-q15b
export T=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/livegen-q15/tables
N=${N:-65}
{
for v in live bothlive; do
echo "gen1/en-rby/roms/$v/pokered.gbc red"
echo "gen1/en-rby/roms/$v/pokeblue.gbc blue"
echo "gen1/en-rby/roms/$v/pokeyellow.gbc yellow"
echo "gen1/rgb-en/roms/$v/pocketred.gbc red"
echo "gen1/rgb-en/roms/$v/pocketgreen.gbc red"
echo "gen1/rgb-en/roms/$v/pocketblue.gbc blue"
for r in pokeyellow pokeyellow11 pokeyellow12 pokeyellow13; do echo "gen1/yellow-jp/roms/$v/$r.gb yellow"; done
for k in midori:red ao:blue aka:red; do echo "gen1/formA/roms/$v/${k%%:*}.gb ${k#*:}"; done
done
} | xargs -P 8 -L 1 bash -c 'r=$0; t=$1; o=$W/logs/sm83_$(echo $r | tr / _).txt; python3 $W/lg/w1_sm83.py gen1 $W/$r ${W}/${r%.*}.sym $T/$t.lgt '$N' ca7d > $o 2>&1; echo "$r rc=$? $(tail -1 $o)"'
