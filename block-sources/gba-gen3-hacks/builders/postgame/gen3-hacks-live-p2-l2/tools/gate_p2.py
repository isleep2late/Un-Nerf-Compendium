#!/usr/bin/env python3
"""UNTESTED DRAFT (lane P2). Final gate checks: build.sh all = the packaged LIVE lane set, build.sh none = the plain
hack, the unicorn results; writes the x3 family's caps-signatures.json and addons-index.json (lane K3's rows for
SoulGold and Elite Redux, Heart & Soul's from this lane)."""
import glob
import json
import os
import sys

W = sys.argv[1]
K3 = os.path.join(os.path.dirname(W), "gen3-hacks-live-l2", "x3", "out")
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-r8b/tools")
import hacklist  # noqa: E402
ok = True
k = "heart-and-soul"
aj = json.load(open(os.path.join(W, "out", "hacks", k, "addons", "addons.json")))
g = json.load(open(os.path.join(W, "out", "hacks", k, "gate.json")))
src = os.path.join(W, "x3", "out", "source")
alls = glob.glob(os.path.join(src, "REMATCH+FACILITY255+FACILITYHACKMONS+PIECES+CHOICES@REMATCH-LIVE,FACILITYHACKMONS-LIVE", k, "x3-report.json"))
none = glob.glob(os.path.join(src, "none@REMATCH-LIVE,FACILITYHACKMONS-LIVE", k, "x3-report.json"))
a = bool(alls) and json.load(open(alls[0]))["resultSha1"] == aj["lane_blocks_live_sha1"]
n = bool(none) and json.load(open(none[0]))["resultSha1"] == hacklist.BYKEY[k]["plainSha1"]
print("build.sh all = packaged LIVE lane set: %s | build.sh none = plain hack: %s | pkg checks %d failed %d" % (
    a, n, len(g["checks"]), g["failed"]))
ok &= a and n and g["pass"]
ul = json.load(open(os.path.join(W, "out", "uc-live.json")))
up = json.load(open(os.path.join(W, "out", "uc-p2.json")))
print("unicorn K3 cases: %s (%d cases, %d calls) | Dome/Factory: %s (%d cases, %d calls, stack %d B)" % (
    ul["pass"], ul["cases"], ul["calls"], up["pass"], up["cases"], up["generator_calls"], up["stack_bytes_max"]))
ok &= ul["pass"] and up["pass"]
for f in ("p2-offsets.json", "p2-ewram.json"):
    j = json.load(open(os.path.join(W, "out", f)))
    ok &= bool(j.get("layout_ok", j.get("pass")))
k3caps = json.load(open(os.path.join(K3, "caps-signatures.json")))
mine = json.load(open(os.path.join(W, "out", "hacks", k, "caps-signatures.json")))
hn = hacklist.BYKEY[k]["name"]
rows = [r for r in k3caps if r["game"] != hn] + mine
open(os.path.join(W, "out", "caps-signatures.json"), "w").write(json.dumps(rows, indent=1, ensure_ascii=False) + "\n")
idx = json.load(open(os.path.join(K3, "addons-index.json")))
idx[k] = {"addons": "hacks/%s/addons/addons.json" % k, "all_blocks_live_sha1": aj["all_blocks_live_sha1"],
          "all_blocks_pool_sha1": aj["all_blocks_pool_sha1"], "unnerf_all_blocks_live_sha1": aj["unnerf_all_blocks_live_sha1"],
          "lane_blocks_live_sha1": aj["lane_blocks_live_sha1"], "lane_blocks_pool_sha1": aj["lane_blocks_pool_sha1"],
          "checks": len(g["checks"]), "pass": g["pass"], "lane": "P2 (Heart & Soul); the other two rows are lane K3's"}
for kk in idx:
    if kk != k:
        idx[kk]["addons"] = os.path.relpath(os.path.join(K3, "hacks", kk, "addons", "addons.json"), os.path.join(W, "out"))
open(os.path.join(W, "out", "addons-index.json"), "w").write(json.dumps(idx, indent=1) + "\n")
print("x3 caps-signatures rows: %d (K3 %d, Heart & Soul %d -> %d)" % (
    len(rows), len(k3caps), sum(1 for r in k3caps if r["game"] == hn), len(mine)))
print("P2 CHECK", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
