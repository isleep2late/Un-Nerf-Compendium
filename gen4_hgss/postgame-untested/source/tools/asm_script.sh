#!/bin/bash
set -euo pipefail
R="$1"; G="$2"; OUT="$3"; shift 3
mkdir -p "$OUT"
INC=(-I"$R/include" -I"$R/files" -I"$G" -I"$R/asm/include" -I"$R/asm" -I"$R")
D=(-DSDK_ASM -DPM_ASM -DSDK_ARM9 -DSDK_CODE_ARM -DSDK_FINALROM -DPM_KEEP_ASSERTS)
for f in "$@"; do
  b=$(basename "${f%.*}")
  arm-none-eabi-gcc -g -E -x assembler-with-cpp "${INC[@]}" "$f" "${D[@]}" | arm-none-eabi-gcc -x assembler-with-cpp -o "$OUT/$b.o" -c - "${D[@]}"
  arm-none-eabi-objcopy -O binary --file-alignment 4 "$OUT/$b.o" "$OUT/$b.bin"
  rm -f "$OUT/$b.o"
done
