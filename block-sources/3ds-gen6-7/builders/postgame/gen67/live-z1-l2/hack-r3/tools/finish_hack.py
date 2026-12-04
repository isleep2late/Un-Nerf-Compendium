#!/usr/bin/env python3
# UNTESTED DRAFT (2026-12-03, lane R3-rom-g67hacks quant14; earlier lanes E3 quant7 and Z1 quant10): caps-signatures.json for the ten
# Gens 6-7 hacks (retail live-z1 rows + the hack rows of the LERFH and R builds, LIVE and POOL, round 7 row shape with mode/livegen/
# with_level255), base == q7 check for every hack build, v1.0 base check for Supernova Sun / Penumbra Moon.
import collections, filecmp, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hacks67 as HK  # noqa: E402
caps67 = HK.caps67
R3 = HK.E3
Z1W = os.path.dirname(R3)
OUT = os.path.join(R3, "out-hack")
k = lambda r: (r["game"], r["revision"], r["block"], r["where"], r["offset"], r["patched_hex"], r.get("with_level255", True))
merged = collections.OrderedDict()
for fn, mode, l255 in (("hack-rows-live-LERFH.json", "LIVE", True), ("hack-rows-pool-LERFH.json", "POOL", True),
                       ("hack-rows-live-R.json", "LIVE", False), ("hack-rows-pool-R.json", "POOL", False)):
    for r in json.load(open(os.path.join(OUT, fn))):
        if not l255:
            if r["block"] != "REMATCH" and "REMATCH" not in r["block"].split("+"):
                continue
            r["with_level255"] = False
        if r["block"] in ("LEVEL255", "EVTOTAL", "FACILITY255"):
            r["livegen"] = "n/a"
            r.pop("mode", None)
        else:
            r.setdefault("livegen", mode)
        key = k(r)
        if key in merged:
            o = merged[key]
            if o.get("livegen") not in ("n/a", "LIVE and POOL") and o.get("livegen") != mode:
                o["livegen"] = o["mode"] = "LIVE and POOL"
        else:
            if r.get("livegen") != "n/a":
                r["mode"] = r["livegen"]
            r["hack"] = r["revision"][5:] if str(r.get("revision", "")).startswith("hack-") else r.get("hack")
            merged[key] = r
rows = list(merged.values())
retail = json.load(open(os.path.join(Z1W, "caps-signatures.json")))
json.dump(retail + rows, open(os.path.join(R3, "caps-signatures.json"), "w"), indent=1)
print("caps-signatures rows", len(retail), "+ hack rows", len(rows),
      dict(collections.Counter((r["revision"], r["block"]) for r in rows if "REMATCH" in r["block"])))
bad = 0
missing = sorted(set(HK.ROOTS) - set(r["hack"] for r in rows if "REMATCH" in r["block"]))
if missing:
    bad += 1
    print("no REMATCH rows for", missing)
q7 = os.path.join(caps67.Q7, "azahar-mods", "all")
base = os.path.join(OUT, "builds", "base")
for lab in sorted(os.listdir(base)):
    d = os.path.join(base, lab)
    if not os.path.isdir(d):
        continue
    for tid in os.listdir(d):
        a, b = os.path.join(d, tid), os.path.join(q7, lab, tid)
        for root, _, files in os.walk(b):
            for f in files:
                p = os.path.relpath(os.path.join(root, f), b)
                if not os.path.exists(os.path.join(a, p)) or not filecmp.cmp(os.path.join(a, p), os.path.join(b, p), shallow=False):
                    bad += 1
                    print("base differs from q7:", lab, p)
b10 = os.path.join(OUT, "builds-v10", "base")
for lab in sorted(os.listdir(b10)) if os.path.isdir(b10) else []:
    if not os.path.isdir(os.path.join(b10, lab)):
        continue
    for tid in os.listdir(os.path.join(b10, lab)):
        a, b = os.path.join(b10, lab, tid), os.path.join(q7, lab, tid)
        for root, _, files in os.walk(b):
            for f in files:
                p = os.path.relpath(os.path.join(root, f), b)
                want = p.replace("romfs_ext-for-v1.0/", "romfs_ext/", 1)
                if p.startswith("romfs_ext/") and os.path.exists(os.path.join(b, p.replace("romfs_ext/", "romfs_ext-for-v1.0/", 1))):
                    continue
                if not os.path.exists(os.path.join(a, want)) or not filecmp.cmp(os.path.join(a, want), os.path.join(b, p), shallow=False):
                    bad += 1
                    print("v1.0 base differs from q7 (v1.0 patch in romfs_ext):", lab, p)
print("failures", bad)
sys.exit(1 if bad else 0)
