#!/usr/bin/env python3
"""UNTESTED DRAFT (lane K3). build.sh with every block (LIVE) gives the packaged lane LIVE set; build.sh with no block
gives the plain hack; reads each family's build reports."""
import glob, json, os, sys
W = sys.argv[1]
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-r8b/tools")
import hacklist  # noqa: E402
ok = True
for fam, rep_name, sha_key in (("fr", "build.json", "sha1"), ("em", "x2-report.json", "resultSha1"),
                               ("x3", "x3-report.json", "resultSha1")):
    idx = json.load(open(os.path.join(W, fam, "out", "addons-index.json")))
    for k, v in idx.items():
        alls = [p for p in glob.glob(os.path.join(W, fam, "out", "source", "*@REMATCH-LIVE,FACILITYHACKMONS-LIVE", k, rep_name))
                if "/none@" not in p and not os.path.basename(os.path.dirname(os.path.dirname(p))).startswith("@")]
        none = [p for p in glob.glob(os.path.join(W, fam, "out", "source", "*@REMATCH-LIVE,FACILITYHACKMONS-LIVE", k, rep_name))
                if os.path.basename(os.path.dirname(os.path.dirname(p))).startswith(("@", "none@"))]
        a = alls and json.load(open(alls[0]))[sha_key] == v["lane_blocks_live_sha1"]
        n = none and json.load(open(none[0]))[sha_key] == hacklist.BYKEY[k]["plainSha1"]
        print("%-3s %-16s build.sh all = packaged LIVE lane set: %s | build.sh none = plain hack: %s | pkg checks %d %s"
              % (fam, k, bool(a), bool(n), v["checks"], "PASS" if v["pass"] else "FAIL"))
        ok &= bool(a) and bool(n) and v["pass"]
print("BUILD.SH CHECK", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
