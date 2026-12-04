#!/usr/bin/env bash
# build.sh: builds livegen for every target this PC has a toolchain for, as position-independent blobs with
# the one entry point lg_generate at offset 0 (Thumb targets: call base|1). Writes build/<target>/ and
# logs/build_sizes.txt. Run through ../../../../results-logs/slot2.sh.
set -eu
cd "$(dirname "$0")"
B=build
mkdir -p "$B" logs
LOG=logs/build_sizes.txt
: > "$LOG"
CF="-std=c99 -Os -ffreestanding -fno-builtin -nostdlib -fno-jump-tables -fno-common -Wall -Wextra"
GCCNOLIB="-fno-tree-loop-distribute-patterns -fno-stack-protector -fno-asynchronous-unwind-tables -fno-unwind-tables"

note() { echo "$*" | tee -a "$LOG"; }

# linker script: lg_generate first, nothing but code (no data sections may exist)
cat > "$B/blob.ld" <<'EOF'
ENTRY(lg_generate)
SECTIONS {
  . = 0;
  .text : { KEEP(*(.text.lg_generate)) *(.text .text.*) }
  .rodata : { *(.rodata .rodata.*) }
  .data : { *(.data .data.*) }
  .bss : { *(.bss .bss.* COMMON) }
  /DISCARD/ : { *(.comment) *(.ARM.attributes) *(.note*) *(.ARM.exidx*) }
}
EOF

# host (x86-64): test runner and a size reference
gcc -std=c99 -O2 -Wall -Wextra -o "$B/lgrun" lgrun.c livegen.c 2>/dev/null || gcc -std=c99 -O2 -o "$B/lgrun" lgrun.c livegen.c
gcc $CF $GCCNOLIB -fPIC -ffunction-sections -c -o "$B/livegen.x86_64.o" livegen.c
note "host x86-64 gcc $(gcc -dumpversion): .text $(size -A "$B/livegen.x86_64.o" | awk '$1~/^\.text/{s+=$2} END{print s}') bytes (-Os, object)"

arm_blob() { # name, flags...
  local name=$1; shift
  local d="$B/$name"; mkdir -p "$d"
  arm-none-eabi-gcc $CF $GCCNOLIB -ffunction-sections "$@" -c -o "$d/livegen.o" livegen.c
  arm-none-eabi-ld -T "$B/blob.ld" --no-undefined -o "$d/livegen.elf" "$d/livegen.o"
  arm-none-eabi-objcopy -O binary -j .text "$d/livegen.elf" "$d/livegen.bin"
  local data; data=$(arm-none-eabi-size -A "$d/livegen.elf" | awk '$1~/^\.(rodata|data|bss)/{s+=$2} END{print s+0}')
  local und; und=$(arm-none-eabi-nm -u "$d/livegen.o" | wc -l)
  local rel; rel=$(arm-none-eabi-readelf -r "$d/livegen.o" | grep -cE "R_ARM_(ABS|GOT|TARGET1|REL32)" || true)
  local entry; entry=$(arm-none-eabi-nm "$d/livegen.elf" | awk '$3=="lg_generate"{print $1}')
  note "$name arm-none-eabi-gcc $(arm-none-eabi-gcc -dumpversion) $*: blob $(stat -c %s "$d/livegen.bin") bytes, entry offset 0x$entry, data sections $data, undefined symbols $und, absolute relocations $rel"
}
arm_blob gba-thumb -mthumb -mcpu=arm7tdmi
arm_blob ds-thumb -mthumb -mcpu=arm946e-s
arm_blob 3ds-arm -marm -mcpu=mpcore -mfloat-abi=soft

# AArch64 (Switch): clang target; no AArch64 linker (ld.lld / aarch64-linux-gnu-ld) on this PC, so the blob is the
# object's .text, accepted only when the object carries no relocations at all (every branch resolved in-section).
d="$B/switch-aarch64"; mkdir -p "$d"
if command -v aarch64-linux-gnu-gcc >/dev/null 2>&1; then AAC="aarch64-linux-gnu-gcc -mgeneral-regs-only"; else AAC="clang --target=aarch64-none-elf -mcmodel=tiny -mgeneral-regs-only -fno-vectorize -fno-slp-vectorize"; fi
$AAC $CF -fPIC -fno-function-sections -c -o "$d/livegen.o" livegen.c
llvm-objcopy-18 -O binary -j .text "$d/livegen.o" "$d/livegen.bin"
nrel=$(llvm-readelf-18 -r "$d/livegen.o" 2>/dev/null | grep -c "R_AARCH64" || true)
data=$(llvm-size-18 -A "$d/livegen.o" | awk '$1~/^\.(rodata|data|bss)/{s+=$2} END{print s+0}')
entry=$(llvm-nm-18 "$d/livegen.o" | awk '$3=="lg_generate"{print $1}')
und=$(llvm-nm-18 -u "$d/livegen.o" | wc -l)
note "switch-aarch64 $AAC ($(clang --version | head -1)): blob $(stat -c %s "$d/livegen.bin") bytes, entry offset 0x$entry, data sections $data, undefined symbols $und, relocations $nrel"

# Game Boy (SM83): RGBDS
mkdir -p "$B/gb-sm83"
rgbasm -Weverything -o "$B/gb-sm83/livegen.o" livegen.asm
rgblink -o "$B/gb-sm83/livegen_link.gb" -m "$B/gb-sm83/livegen.map" -n "$B/gb-sm83/livegen.sym" "$B/gb-sm83/livegen.o"
note "gb-sm83 rgbasm $(rgbasm --version | awk '{print $2}'): code $(grep -oP 'ROMX: \K[0-9]+' "$B/gb-sm83/livegen.map") bytes ROMX, WRAM $(grep -oP 'WRAM0: \K[0-9]+' "$B/gb-sm83/livegen.map") bytes (assembled and linked, not executed)"

# tables
for f in tables/*.lgt; do note "table $(basename "$f" .lgt): $(stat -c %s "$f") bytes"; done
