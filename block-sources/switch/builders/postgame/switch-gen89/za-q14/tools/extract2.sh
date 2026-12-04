#!/bin/bash
# UNTESTED DRAFT (2026-12-03). Legends: Z-A: hactool 1.4.0 rejects the 1.0.1 update's BKTR romfs ("Invalid BKTR layout!"),
# so this takes the 1.0.1 ExeFS from the update NCA alone (titlekey from the update ticket) and the 1.0.0 RomFS from the base NCA.
# Works on extract/za/nca left by tools/scripts/extract.sh; deletes the NCA copies at the end. Keys read in place, never printed.
set -euo pipefail
T=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/tools
HT=$T/src/hactool/hactool
KD=/home/gyarados/AI/is2l-cloud/owner-bios/switch/keys
O=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/extract/za
hx() { HOME=/nonexistent XDG_CONFIG_HOME=/nonexistent "$HT" -k <(awk -F= '{v=$2; gsub(/[ \t\r]/,"",v); if (v ~ /^[0-9a-fA-F]+$/ && (length(v)==32 || length(v)==64)) print}' "$KD/prod.keys") --disablekeywarns --suppresskeys "$@" 2>&1 | grep -v -i -E 'key|[0-9a-f]{32}' || true; }
key=$(python3 -I -c "import sys;b=open(sys.argv[1],'rb').read();assert b[0x281]==0;print(b[0x180:0x190].hex())" "$O/nca/update.tik")
hx --titlekey="$key" --exefsdir="$O/exefs" "$O/nca/update.nca" > "$O/log-extract-update-exefs.txt"
hx --romfsdir="$O/romfs-base" "$O/nca/base.nca" > "$O/log-extract-base-romfs.txt"
( cd "$O" && find romfs-base -type f | wc -l > romfs-filecount.txt && du -sb romfs-base exefs exefs-base > sizes.txt )
rm -rf "$O/nca"
echo done > "$O/EXTRACT-OK"
