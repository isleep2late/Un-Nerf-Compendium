#!/usr/bin/env python3
# UNTESTED DRAFT (lane E3 quant7; lane Z1: from live-z1's retail add-ons, LIVE + POOL, exheaders): Gen 7 hack add-ons (= the retail v1.0 add-ons, proven to apply to the hack
# folder), merged caps-signatures.json, base == q7 check for the Gen 6 hack builds.
import filecmp, hashlib, json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hacks67 as HK  # noqa: E402
P, caps67 = HK.P, HK.caps67
E3, WORK = HK.E3, HK.WORK
OUT = os.path.join(E3, "out-hack")
Z1W = os.path.dirname(E3)   # live-z1
RET = os.path.join(Z1W, "out-post", "addons")
EXH_TARGETS = ("exheader.bin", "luma/exheader.bin")
GK = {"S": "sun", "M": "moon", "US": "ultrasun", "UM": "ultramoon"}
sha1 = lambda b: hashlib.sha1(b).hexdigest()
bad = 0
man = json.load(open(os.path.join(caps67.Q7, "manifest.json")))
same = {r["key"]: r for r in man["same_code_hacks"] if r["variant"] == "all"}
retail = {r["label"] + r["key"]: r for r in man["built"] if r["variant"] == "all"}
index = json.load(open(os.path.join(OUT, "addons", "index.json")))
def merge_modes(live, pool):
    out, seen = [], {}
    for mode, rs in (("LIVE", live), ("POOL", pool)):
        for r in rs:
            kk = (r["game"], r["revision"], r["block"], r["where"], r["offset"], r["patched_hex"])
            if r["block"] in ("LEVEL255", "EVTOTAL", "FACILITY255"):
                r["livegen"] = "n/a"
                r.pop("mode", None)
            if kk in seen:
                o = seen[kk]
                if o.get("livegen") not in ("n/a", "LIVE and POOL") and o.get("livegen") != mode:
                    o["livegen"] = o["mode"] = "LIVE and POOL"
                continue
            if r.get("livegen") != "n/a":
                r.setdefault("livegen", mode)
                r["mode"] = r["livegen"]
            seen[kk] = r
            out.append(r)
    return out


rows = merge_modes(json.load(open(os.path.join(OUT, "hack-signatures-rows.json"))), json.load(open(os.path.join(OUT, "hack-signatures-rows-pool.json"))))
lefh_rows = merge_modes(json.load(open(os.path.join(Z1W, "out-post", "rows-live-LEFH.json"))), json.load(open(os.path.join(Z1W, "out-post", "rows-pool-LEFH.json"))))
allrows = json.load(open(os.path.join(Z1W, "caps-signatures.json")))
for k in HK.HACK7:
    g = HK.ROOTS[k][0]
    r = same[k]
    tid = r["titleId"]
    assert r["sameCodeAs"] == "%s v1.0" % g, r["sameCodeAs"]
    rr = retail["v1.0" + g]
    hack_ips = open(os.path.join(WORK, r["layeredfs_code_ips"]), "rb").read()
    ret_ips = open(os.path.join(WORK, rr["layeredfs_code_ips"]), "rb").read()
    assert hack_ips == ret_ips and r["base_code_sha1"] == rr["base_code_sha1"], k
    fam = caps67.FAMILY[g]
    rep = [p for p in sorted(HK.touched(fam, g)) if HK.hack_path(k, p)]
    assert not rep, (k, rep)
    src = json.load(open(os.path.join(RET, GK[g], "v1.0", "addons.json")))
    dst = os.path.join(OUT, "addons", "hack-" + k)
    entries = []
    # the hack folder's state for every target the retail add-ons touch: code = the retail v1.0 code (same code.ips),
    # RomFS = the retail files (the hack replaces none of them) -> the retail proofs carry over; re-prove here anyway
    ctx = HK.Ctx()
    base_code = caps67.ips_apply(ctx.source_code(g), hack_ips)
    state = {"code.bin": base_code}
    for e in src["addons"]:
        if e["block"].startswith("REMATCH"):
            continue
        s = os.path.join(RET, GK[g], "v1.0", e["block"], tid)
        d = os.path.join(dst, e["block"], tid)
        shutil.copytree(s, d)
        e2 = dict(e, folder="hack-%s/%s/%s" % (k, e["block"], tid), copied_from="live-z1/out-post/addons/%s/v1.0/%s/%s" % (GK[g], e["block"], tid))
        entries.append(e2)
    # re-prove: every add-on and the full set applied to the hack folder state equal the retail source builds
    proofs = []
    for combo, names in (("L", ["LEVEL255"]), ("E", ["EVTOTAL"]), ("H", ["FACILITYHACKMONS"]), ("LF", ["LEVEL255", "FACILITY255"]),
                         ("LE", ["LEVEL255", "EVTOTAL"]), ("EH", ["EVTOTAL", "FACILITYHACKMONS"]),
                         ("LEFH", ["LEVEL255", "EVTOTAL", "FACILITY255", "FACILITYHACKMONS"]),
                         ("pool:H", ["FACILITYHACKMONS-POOL"]), ("pool:EH", ["EVTOTAL", "FACILITYHACKMONS-POOL"]),
                         ("pool:LEFH", ["LEVEL255", "EVTOTAL", "FACILITY255", "FACILITYHACKMONS-POOL"])):
        for order in (names, list(reversed(names))):
            cur = {}
            for n in order:
                for f in [x for x in entries if x["block"] == n][0]["files"]:
                    rel = f["path"]
                    if rel in EXH_TARGETS:
                        cur[rel] = open(os.path.join(dst, n, tid, rel), "rb").read()
                        continue
                    tg = "code.bin" if rel == "exefs/code.ips" else rel.split("/", 1)[1][:-4]
                    if tg not in cur:
                        cur[tg] = base_code if tg == "code.bin" else (open(ctx.romfs_file(g, tg)[0], "rb").read() if tg.endswith(".cro") else P.ROM.read(g, tg)[0])
                    p = open(os.path.join(dst, n, tid, rel), "rb").read()
                    cur[tg] = caps67.ips_apply(cur[tg], p) if rel.endswith(".ips") else P.bps.apply(cur[tg], p)
            # expected = the hack folder's file with exactly the bytes the retail source build of this mix changes
            # against the retail base build (the hack folder has no Un-Nerf CRO patch, the retail base does; the
            # add-on IPS records only carry the block's bytes, so they land the same on both)
            def tstate(tree, tg):
                if tg in EXH_TARGETS:
                    return open(os.path.join(tree, tg), "rb").read()
                if tg == "code.bin":
                    return caps67.ips_apply(ctx.source_code(g), open(os.path.join(tree, "exefs", "code.ips"), "rb").read())
                pp = [os.path.join(tree, "romfs_ext", tg + x) for x in (".ips", ".bps") if os.path.exists(os.path.join(tree, "romfs_ext", tg + x))]
                srcb = open(ctx.romfs_file(g, tg)[0], "rb").read() if tg.endswith(".cro") else P.ROM.read(g, tg)[0]
                return P.apply_patch(srcb, pp[0]) if pp else srcb
            cdir = ("builds-pool/" + combo[5:]) if combo.startswith("pool:") else ("builds/" + combo)
            tree = os.path.join(Z1W, "out-post", cdir, "v1.0", tid)
            rbase = os.path.join(Z1W, "out-post", "builds", "base", "v1.0", tid)
            ok = True
            for tg, data in cur.items():
                if tg in EXH_TARGETS:
                    ok &= (data == tstate(tree, tg))
                    continue
                hb = base_code if tg == "code.bin" else (open(ctx.romfs_file(g, tg)[0], "rb").read() if tg.endswith(".cro") else P.ROM.read(g, tg)[0])
                rb_, rc_ = tstate(rbase, tg), tstate(tree, tg)
                if len(rb_) == len(rc_) == len(hb):
                    want = bytearray(hb)
                    for i in range(len(rb_)):
                        if rb_[i] != rc_[i]:
                            want[i] = rc_[i]
                    want = bytes(want)
                else:   # a growing file (growth GARC, facility GARCs): the hack folder has the retail file, as the base
                    assert rb_ == hb, (k, tg)
                    want = rc_
                ok &= (data == want)
            bad += 0 if ok else 1
            proofs.append(dict(build="retail " + combo, addons=order, ok=ok))
    doc = dict(game=P.NAMES[g], hack=k, revision="hack-" + k, title_id=tid, status="UNTESTED DRAFT",
               base_build=r["layeredfs"], hack_replaces=[],
               note=("The hack runs the retail %s v1.0 code (its code.ips is the retail one) and replaces none of the files "
                     "LEVEL255, EVTOTAL, FACILITY255 and FACILITYHACKMONS touch (growth GARC, Battle/Resort/StatusUpper CROs, "
                     "Battle Tree sets and trainers), so its add-ons are the retail v1.0 add-ons, copied here and re-proved on "
                     "the hack folder's files. FACILITYHACKMONS is LIVE (on-the-fly sets, the retail v1.0 LIVE code and exheaders); "
                     "FACILITYHACKMONS-POOL is the baked-pool variant. REMATCH is not part of the hack set (lane scope)." % g),
               addons=entries, proofs=proofs, retail_addons_json_sha1=sha1(open(os.path.join(RET, GK[g], "v1.0", "addons.json"), "rb").read()))
    json.dump(doc, open(os.path.join(dst, "addons.json"), "w"), indent=1)
    index.append(dict(game=P.NAMES[g], revision="hack-" + k, addons_json="hack-%s/addons.json" % k,
                      addons=[e["block"] for e in entries], proofs_ok=all(p["ok"] for p in proofs), proofs=len(proofs)))
    for x in lefh_rows:
        if x["game"] == P.NAMES[g] and x["revision"] == "v1.0":
            rows.append(dict(x, revision="hack-" + k, hack=k, note="same bytes as the retail v1.0 row (retail LEFH build)"))
    print(k, "add-ons", [e["block"] for e in entries], "proofs", len(proofs), "ok", all(p["ok"] for p in proofs))
json.dump(index, open(os.path.join(OUT, "addons", "index.json"), "w"), indent=1)
json.dump(allrows + rows, open(os.path.join(E3, "caps-signatures.json"), "w"), indent=1)
print("caps-signatures rows", len(allrows), "+ hack rows", len(rows))
# base build == q7 hack folder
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
                if not filecmp.cmp(os.path.join(a, p), os.path.join(b, p), shallow=False):
                    bad += 1
                    print("base differs from q7:", lab, p)
print("failures", bad)
sys.exit(1 if bad else 0)
