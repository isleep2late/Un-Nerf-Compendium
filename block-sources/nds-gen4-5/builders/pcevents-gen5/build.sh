#!/bin/sh
set -e
H=$(cd "$(dirname "$0")" && pwd)
OUT=$1
ROM=$2
TSV=$3
GAME=${GAME:-b2us}
PGF=${PGF:-$H/../../../../PKHaX/PKHeX.Core/Resources/legality/mgdb/pgf.pkl}
addr() { python3 -I -c "import sys; sys.path.insert(0, sys.argv[1]); from games import GAMES; print(hex(GAMES[sys.argv[2]][sys.argv[3]]))" "$H" "$GAME" $1; }
HOOK_AT=$(addr hook)
DIAG_AT=$(addr diag)
mkdir -p "$OUT"
for v in release diag; do
  f=""; [ $v = diag ] && f=-DDIAG
  arm-none-eabi-gcc -mthumb -mcpu=arm946e-s -Os -ffreestanding -fno-builtin -ffunction-sections -nostdlib $f $(cat "$H/src/$GAME.defs") -DDIAG_AT=${DIAG_AT}u -c "$H/src/hook.c" -o "$OUT/hook-$v.o"
  arm-none-eabi-ld --defsym=HOOK_AT=$HOOK_AT -T "$H/src/link.ld" "$OUT/hook-$v.o" -o "$OUT/hook-$v.elf"
  arm-none-eabi-objcopy -O binary "$OUT/hook-$v.elf" "$OUT/hook-$v.bin"
done
python3 -I -c "import sys; b=open(sys.argv[1],'rb').read(); assert len(b) <= 0x1c0; open(sys.argv[1],'wb').write(b + bytes(0x1e0 - len(b)))" "$OUT/hook-diag.bin"
python3 -I "$H/table.py" "$PGF" "$TSV" 2 "$OUT/$GAME.bin" ENG $([ $GAME = b2us ] && echo 23 || echo 22) > "$OUT/table.log"
python3 -I "$H/patch.py" "$H" $GAME "$ROM" "$OUT/hook-release.bin" "$OUT/$GAME.bin" "$OUT/$GAME-release.nds"
python3 -I "$H/patch.py" "$H" $GAME "$ROM" "$OUT/hook-diag.bin" "$OUT/$GAME.bin" "$OUT/$GAME-diag.nds"
for p in no-trampoline empty-table wrong-name; do
  python3 -I "$H/patch.py" "$H" $GAME "$ROM" "$OUT/hook-diag.bin" "$OUT/$GAME.bin" "$OUT/$GAME-plant-$p.nds" $p
done
python3 -I -c "import sys; sys.path.insert(0, sys.argv[1]); import bps; s=open(sys.argv[2],'rb').read(); t=open(sys.argv[3],'rb').read(); p=bps.create(s,t); assert bps.apply(p,s)==t; open(sys.argv[4],'wb').write(p)" "$H" "$ROM" "$OUT/$GAME-release.nds" "$OUT/$GAME-PCEVENTS.bps"
