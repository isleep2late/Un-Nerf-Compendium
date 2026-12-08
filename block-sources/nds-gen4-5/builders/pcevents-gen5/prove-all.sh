#!/bin/sh
H=$(cd "$(dirname "$0")" && pwd)
B=$1
SAV=$2
GAME=${GAME:-b2us}
cd "$B"
run() {
  name=$1; rom=$2; mode=$3; expect=$4
  cp "$SAV" "$B/$name.sav"
  GAME=$GAME TABLE="$B/$GAME.bin" EXPECT=$expect python3 -I "$H/prove.py" "$B/$rom" "$B/$name.sav" "$B/$name" $mode > "$B/$name.log" 2>&1 &
}
run hook-diag $GAME-diag.nds diag receive
run hook-release $GAME-release.nds release receive
run hook-fullparty $GAME-diag.nds fullparty full
run plant-no-trampoline $GAME-plant-no-trampoline.nds diag nothing
run plant-empty-table $GAME-plant-empty-table.nds diag nothing
run plant-wrong-name $GAME-plant-wrong-name.nds diag nothing
wait
rm -f "$B"/*.sav
grep -H RESULT "$B"/*.log
