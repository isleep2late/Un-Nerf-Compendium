cd /home/gyarados/AI/is2l-cloud/results-logs/v105/takeall-g123/work
S=/home/gyarados/AI/is2l-cloud/results-logs/slot2.sh
for x in ${ONLY:-g2c/pokegold g2c/pokesilver c2/pokecrystal c2/pokecrystal11}; do
  n=$(basename $x); d=$(dirname $x)
  ( timeout 3000 $S python3 ../tools/g2verify.py $x.gbc $x.sym $d v2/$n $n > v2-$n.log 2>&1; tail -1 v2-$n.log ) &
  sleep 31
done
wait
