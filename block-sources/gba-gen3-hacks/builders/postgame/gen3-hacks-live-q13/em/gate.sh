#!/usr/bin/env bash
# UNTESTED DRAFT. Run as: /home/gyarados/AI/is2l-cloud/results-logs/slot2.sh bash gate.sh
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-live-q13/em
H="inclement lazarus seaglass scorched-silver tre-johto super-mariomon"
export TMPDIR=${TMPDIR:-/tmp}
{
  echo "== generator (rosters, teams, pools) $(date '+%F %T')"
  python3 -I "$W/tools/x2gen.py" "$W/out/gen" $H
  echo "== packaging + gate"
  python3 -I "$W/tools/pkg_x2.py" --gen "$W/out/gen" --build "$W/build" --out "$W/out" $H
} > "$W/gate.out" 2>&1; rc=$?
for combo in "PIECES REMATCH FACILITY255 FACILITYHACKMONS" "" ; do
  X2_BLOCKS="$combo" X2_HACKS="$H" bash "$W/build.sh" >> "$W/gate.out" 2>&1
done
python3 -I - "$W" >> "$W/gate.out" 2>&1 <<'PY'
import hashlib, json, os, sys
W = sys.argv[1]
sys.path.insert(0, W + "/tools")
import hackdata as H
ok = True
for k in "inclement lazarus seaglass scorched-silver tre-johto super-mariomon".split():
    g = json.load(open(f"{W}/out/hacks/{k}/gate.json"))
    rep = json.load(open(f"{W}/out/source/PIECES+REMATCH+FACILITY255+FACILITYHACKMONS/{k}/x2-report.json"))
    none = json.load(open(f"{W}/out/source/none/{k}/x2-report.json"))
    a = rep["resultSha1"] == g["allblocks_sha1"]
    b = none["identity"] and none["resultSha1"] == H.hacklist.BYKEY[k]["plainSha1"]
    print(k, "build.sh all = gate full:", a, "| build.sh none = plain hack:", b)
    ok &= a and b and g["pass"]
print("GATE", "PASS" if ok else "FAIL")
PY
# K2: host-side unicorn run of the PIECES FlagGet hook on every legend pair (no game run)
python3 "$W/tools/uc_flagget.py" "$W/out/source" $H >> "$W/gate.out" 2>&1 || rc=1
find "$W/out/hacks" -type f \( -name '*.ips' -o -name '*.bps' \) | sort | xargs sha1sum > "$W/out/SHA1SUMS"
tail -30 "$W/gate.out"; exit $rc
