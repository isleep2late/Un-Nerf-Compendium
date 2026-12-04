#!/bin/bash
f=$1; base=$2; s=$3; e=$4
arm-none-eabi-objdump -D -b binary -marm -Mforce-thumb --adjust-vma=$base --start-address=$s --stop-address=$e $f | tail -n +8 | cut -c1-80
