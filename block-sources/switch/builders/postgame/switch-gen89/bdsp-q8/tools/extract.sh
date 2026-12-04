#!/bin/bash
set -euo pipefail
T=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/tools
HT=$T/src/hactool/hactool
KD=/home/gyarados/AI/is2l-cloud/owner-bios/switch/keys
name=$1; base=$2; upd=${3:-}
O=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/bdsp-q8/extract/$name
mkdir -p "$O/nca"
hx() { HOME=/nonexistent XDG_CONFIG_HOME=/nonexistent "$HT" -k <(awk -F= '{v=$2; gsub(/[ \t\r]/,"",v); if (v ~ /^[0-9a-fA-F]+$/ && (length(v)==32 || length(v)==64)) print}' "$KD/prod.keys") --disablekeywarns --suppresskeys "$@" 2>&1 | grep -v -i -E 'key|[0-9a-f]{32}' || true; }
big() { python3 -I "$T/scripts/pfs0.py" list "$1" | grep -v cnmt | sort -n | tail -1 | awk '{print $2}'; }
ctl() { python3 -I "$T/scripts/pfs0.py" list "$1" | grep -v cnmt | grep '\.nca$' | sort -n | tail -2 | head -1 | awk '{print $2}'; }
bn=$(big "$base"); python3 -I "$T/scripts/pfs0.py" get "$base" "$bn" "$O/nca/base.nca"
cn=$(ctl "$base"); python3 -I "$T/scripts/pfs0.py" get "$base" "$cn" "$O/nca/base-control.nca"
hx --romfsdir="$O/base-control" "$O/nca/base-control.nca" > "$O/log-base-control.txt"
if [ -z "$upd" ]; then
  hx --exefsdir="$O/exefs" --romfsdir="$O/romfs" "$O/nca/base.nca" > "$O/log-extract.txt"
else
  un=$(big "$upd"); python3 -I "$T/scripts/pfs0.py" get "$upd" "$un" "$O/nca/update.nca"
  cu=$(ctl "$upd"); python3 -I "$T/scripts/pfs0.py" get "$upd" "$cu" "$O/nca/update-control.nca"
  tk=$(python3 -I "$T/scripts/pfs0.py" list "$upd" | awk '/\.tik$/{print $2}')
  python3 -I "$T/scripts/pfs0.py" get "$upd" "$tk" "$O/nca/update.tik"
  key=$(python3 -I -c "import sys;b=open(sys.argv[1],'rb').read();assert b[0x281]==0;print(b[0x180:0x190].hex())" "$O/nca/update.tik")
  hx --titlekey="$key" --romfsdir="$O/update-control" "$O/nca/update-control.nca" > "$O/log-update-control.txt"
  hx --titlekey="$key" --basenca="$O/nca/base.nca" --exefsdir="$O/exefs" --romfsdir="$O/romfs" "$O/nca/update.nca" > "$O/log-extract.txt"
  hx --exefsdir="$O/exefs-base" "$O/nca/base.nca" > "$O/log-extract-base-exefs.txt"
fi
( cd "$O" && find romfs -type f | wc -l > romfs-filecount.txt && du -sb romfs exefs > sizes.txt )
rm -rf "$O/nca"
echo done > "$O/EXTRACT-OK"
