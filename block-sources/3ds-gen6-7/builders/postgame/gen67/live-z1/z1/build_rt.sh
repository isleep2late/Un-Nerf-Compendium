#!/bin/bash
# UNTESTED DRAFT (lane Z1): assemble + link the Gens 6-7 LIVE runtime (position independent, linked at 0).
set -e
cd "$(dirname "$0")"
for f in 6 7; do
  D=""; [ $f = 6 ] && D="-defsym FMT6=1"
  arm-none-eabi-as -mcpu=mpcore $D live67.s -o live$f.o
  arm-none-eabi-ld -Ttext=0 -e z1_start live$f.o -o live$f.elf
  arm-none-eabi-objcopy -O binary -j .text live$f.elf live$f.bin
  arm-none-eabi-nm live$f.elf | sort > live$f.sym
  test "$(arm-none-eabi-readelf -r live$f.elf | grep -c R_ARM || true)" = 0
done
sha1sum live67.s live6.bin live7.bin
