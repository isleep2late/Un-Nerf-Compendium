#!/bin/sh
H=$(cd "$(dirname "$0")" && pwd)
B=$1
SAV=$2
cd "$B"
run() {
  name=$1; rom=$2; mode=$3; expect=$4
  cp "$SAV" "$B/$name.sav"
  TABLE="$B/b2us.bin" EXPECT=$expect python3 -I "$H/prove.py" "$B/$rom" "$B/$name.sav" "$B/$name" $mode > "$B/$name.log" 2>&1 &
}
run hook-diag b2-diag.nds diag receive
run hook-release b2-release.nds release receive
run hook-fullparty b2-diag.nds fullparty full
run plant-no-trampoline b2-plant-no-trampoline.nds diag nothing
run plant-empty-table b2-plant-empty-table.nds diag nothing
run plant-wrong-name b2-plant-wrong-name.nds diag nothing
wait
rm -f "$B"/*.sav
grep -H RESULT "$B"/*.log
