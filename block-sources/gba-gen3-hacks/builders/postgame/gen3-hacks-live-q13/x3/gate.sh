#!/usr/bin/env bash
# UNTESTED DRAFT. Run as: /home/gyarados/AI/is2l-cloud/results-logs/slot2.sh bash gate.sh
# 1. SoulGold LEVEL255/EVTOTAL rebuilt with lane K1's fixes (h1fix/: lane H1's tools, copied; clamp + EV ids)
# 2. packaging + gate of the five blocks (singles, pairs, full set; plain hack and Un-Nerf build; with LEVEL255/EVTOTAL)
# 3. SoulGold add-on mixes re-proved (tools/mix_sg.py); 4. build.sh all = gate full, build.sh none = plain hack
# 5. host-side hook checks with unicorn (tools/k1check.py; the python with unicorn is $UPY)
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-live-q13/x3
H="heart-and-soul soulgold-gba elite-redux"
UPY=${UPY:-/tmp/claude-1000/uvenv/bin/python}
export TMPDIR=${TMPDIR:-/tmp}
{
  echo "== SoulGold LEVEL255/EVTOTAL (h1fix) $(date '+%F %T')"
  python3 -I "$W/h1fix/pkg.py" --out "$W/out/h1fix" --blocks "LEVEL255 EVTOTAL" soulgold-gba
  echo "== packaging + gate"
  python3 -I "$W/tools/pkg_k1.py" --gen "$W/out/gen" --build "$W/build" --out "$W/out" $H
  echo "== SoulGold add-on mixes"
  python3 -I "$W/tools/mix_sg.py" "$W/out"
} > "$W/gate.out" 2>&1; rc=$?
for combo in "REMATCH FACILITY255 FACILITYHACKMONS PIECES CHOICES" "" ; do
  K1_BLOCKS="$combo" K1_HACKS="$H" bash "$W/build.sh" >> "$W/gate.out" 2>&1
done
echo "== unicorn hook checks" >> "$W/gate.out"
(cd "$TMPDIR" && "$UPY" -I "$W/tools/k1check.py" "$W/out/source/REMATCH+FACILITY255+FACILITYHACKMONS+PIECES+CHOICES") >> "$W/gate.out" 2>&1
python3 -I - "$W" >> "$W/gate.out" 2>&1 <<'PY'
import json, sys
W = sys.argv[1]
sys.path.insert(0, W + "/tools")
import x3data as X
ok = True
for k in "heart-and-soul soulgold-gba elite-redux".split():
    g = json.load(open(f"{W}/out/hacks/{k}/gate.json"))
    rep = json.load(open(f"{W}/out/source/REMATCH+FACILITY255+FACILITYHACKMONS+PIECES+CHOICES/{k}/x3-report.json"))
    none = json.load(open(f"{W}/out/source/none/{k}/x3-report.json"))
    a = rep["resultSha1"] == g["allblocks_sha1"]
    b = none["identity"] and none["resultSha1"] == X.hacklist.BYKEY[k]["plainSha1"]
    print(k, "build.sh all = gate full:", a, "| build.sh none = plain hack:", b, "| checks", len(g["checks"]), g["pass"])
    ok &= a and b and g["pass"]
h = json.load(open(f"{W}/out/h1fix/soulgold-gba/gate.json"))
m = json.load(open(f"{W}/out/mix-soulgold.json"))
c = json.load(open(f"{W}/out/source/REMATCH+FACILITY255+FACILITYHACKMONS+PIECES+CHOICES/k1check.json"))
hok = all(x[1] for x in h["checks"])
print("h1fix soulgold", h["allBlocksSha1"][:8], "checks", len(h["checks"]), hok, "| mixes", m["checks"], m["pass"],
      "| unicorn", c["pass"])
ok &= hok and m["pass"] and c["pass"]
print("GATE", "PASS" if ok else "FAIL")
PY
find "$W/out/hacks" "$W/out/h1fix" -type f \( -name '*.ips' -o -name '*.bps' \) -print0 | sort -z | xargs -0 sha1sum > "$W/out/SHA1SUMS"
tail -14 "$W/gate.out"; exit $rc
