#!/usr/bin/env python3
# UNTESTED DRAFT (lane Z1-gen6-7-live): caps-signatures.json from the LIVE and POOL source builds (round 7 row shape +
# "mode"/"livegen" fields: LIVE, POOL or "LIVE and POOL"; "with_level255"), base == q7 check, comparison with live-w4.
import collections, filecmp, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.dirname(HERE); WORK = os.path.dirname(W)
OUT = os.path.join(W, "out-post")
k = lambda r: (r["game"], r["revision"], r["block"], r["where"], r["offset"], r["patched_hex"], r.get("with_level255", True))
merged = collections.OrderedDict()
for fn, mode, l255 in (("rows-live-LERFH.json", "LIVE", True), ("rows-pool-LERFH.json", "POOL", True),
                       ("rows-live-R.json", "LIVE", False), ("rows-pool-R.json", "POOL", False)):
    for r in json.load(open(os.path.join(OUT, fn))):
        if not l255:
            if r["block"] != "REMATCH" and "REMATCH" not in r["block"].split("+"):
                continue
            r["with_level255"] = False
        if r["block"] in ("LEVEL255", "EVTOTAL", "FACILITY255"):
            r["livegen"] = "n/a"; r.pop("mode", None)
        else:
            r.setdefault("livegen", mode)
        key = k(r)
        if key in merged:
            o = merged[key]
            if o.get("livegen") not in ("n/a", "LIVE and POOL") and o.get("livegen") != mode:
                o["livegen"] = o["mode"] = "LIVE and POOL"
        else:
            if r.get("livegen") not in ("n/a",):
                r["mode"] = r["livegen"] if r["livegen"] != "LIVE and POOL" else "LIVE and POOL"
            merged[key] = r
rows = list(merged.values())
json.dump(rows, open(os.path.join(W, "caps-signatures.json"), "w"), indent=1)
print("caps-signatures rows", len(rows), dict(collections.Counter((r["block"], r.get("livegen")) for r in rows)))
old = json.load(open(os.path.join(WORK, "live-w4", "caps-signatures.json")))
ko = lambda r: (r["game"], r["revision"], r["block"], r["where"], r["offset"], r.get("with_level255", True))
have = {}
for r in rows:
    have.setdefault(ko(r), []).append(r)
same = sum(1 for r in old if any(x["patched_hex"] == r["patched_hex"] and x["retail_hex"] == r["retail_hex"] for x in have.get(ko(r), [])))
missing = [r for r in old if ko(r) not in have]
print("live-w4 rows", len(old), "identical (bytes)", same, "missing", len(missing))
for r in missing[:10]:
    print("  missing", ko(r))
bad = 0
q7 = os.path.join(WORK, "out-q7", "azahar-mods", "all")
base = os.path.join(OUT, "builds", "base")
for lab in sorted(os.listdir(base)):
    d = os.path.join(base, lab)
    if not os.path.isdir(d):
        continue
    for tid in sorted(os.listdir(d)):
        a, b = os.path.join(d, tid), os.path.join(q7, lab, tid)
        for root, _, files in os.walk(b):
            for f in files:
                p = os.path.relpath(os.path.join(root, f), b)
                if not os.path.exists(os.path.join(a, p)) or not filecmp.cmp(os.path.join(a, p), os.path.join(b, p), shallow=False):
                    bad += 1
                    print("base differs from q7:", lab, tid, p)
print("base == q7 all:", bad == 0)
sys.exit(1 if (bad or missing) else 0)
