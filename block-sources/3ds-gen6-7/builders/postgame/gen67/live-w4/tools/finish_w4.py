#!/usr/bin/env python3
# UNTESTED DRAFT (lane W4-gen6-7): marks the POOL rows, adds the REMATCH-without-LEVEL255 clamp rows, compares with post-e1.
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.dirname(HERE); sys.path.insert(0, HERE)
import post67 as P
caps67 = P.caps67
rows = json.load(open(os.path.join(W, "caps-signatures.json")))
old = json.load(open(os.path.join(W, "..", "post-e1", "caps-signatures.json")))
k = lambda r: (r["game"], r["revision"], r["block"], r["where"], r["offset"])
for r in rows:
    if r["block"] in ("REMATCH", "FACILITYHACKMONS"):
        r["mode"] = "POOL"
        r.setdefault("with_level255", True)
man = json.load(open(os.path.join(W, "out-post", "builds", "R", "post-manifest.json")))
ctx = caps67.Ctx(); add = 0
for b in man["built"]:
    cl = (b.get("rematch") or {}).get("trainer_id_clamp")
    if not cl:
        continue
    key = b["key"]; src = ctx.source_code(key)
    tree = os.path.join(W, "out-post", "builds", "R", b["label"], b["titleId"] if "titleId" in b else "")
    code = None
    for root, _, fs in os.walk(os.path.join(W, "out-post", "builds", "R", b["label"])):
        if "code.ips" in fs:
            code = caps67.ips_apply(src, open(os.path.join(root, "code.ips"), "rb").read())
    for a in cl["sites"]:
        o = int(a, 16) - P.BASE
        rows.append(dict(game=P.NAMES[P.GAME_OF.get(key, key)], revision=b["label"], block="REMATCH", where="exefs/code.bin",
                         offset="0x%X" % o, address=a, retail_hex=src[o:o + 4].hex(), patched_hex=code[o:o + 4].hex(),
                         what="trainer-id clamp %d -> %d (REMATCH ids, REMATCH add-on without LEVEL255)" % (cl["retail_max"], cl["new_bound"]),
                         mode="POOL", with_level255=False))
        add += 1
have = {k(r): r for r in rows}
same = sum(1 for r in old if k(r) in have and have[k(r)]["patched_hex"] == r["patched_hex"] and have[k(r)]["retail_hex"] == r["retail_hex"])
missing = [r for r in old if k(r) not in have]
json.dump(rows, open(os.path.join(W, "caps-signatures.json"), "w"), indent=1)
print("rows", len(rows), "post-e1 rows", len(old), "identical", same, "missing", len(missing), "added R clamp rows", add)
sys.exit(1 if missing or same != len(old) else 0)
