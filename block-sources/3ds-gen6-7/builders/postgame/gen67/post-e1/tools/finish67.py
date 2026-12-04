#!/usr/bin/env python3
# UNTESTED DRAFT (lane D5-gen6-7): caps-signatures.json (round 6 rows + the three new blocks), base == q7 check.
import collections, filecmp, hashlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
POST = os.path.dirname(HERE)
WORK = os.path.dirname(POST)
OUT = os.path.join(POST, "out-post")
rows = json.load(open(os.path.join(OUT, "post-signatures-rows.json")))
old = json.load(open(os.path.join(WORK, "caps-c5", "caps-signatures.json")))
k = lambda r: (r["game"], r["revision"], r["block"], r["where"], r["offset"])
have = {k(r) for r in rows}
missing = [r for r in old if k(r) not in have]
same = sum(1 for r in old if k(r) in have and any(k(x) == k(r) and x["patched_hex"] == r["patched_hex"] for x in rows))
json.dump(rows, open(os.path.join(POST, "caps-signatures.json"), "w"), indent=1)
print("caps-signatures rows", len(rows), dict(collections.Counter(r["block"] for r in rows)))
print("round 6 rows", len(old), "kept identical", same, "missing", len(missing))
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
