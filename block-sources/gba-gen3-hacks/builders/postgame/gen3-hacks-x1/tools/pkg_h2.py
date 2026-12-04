#!/usr/bin/env python3
"""H2 packaging + BUILD GATE. Per hack: each H2 block as a stackable IPS add-on (and BPS on the plain hack), proved
by SHA-1 together with R8b's LEVEL255 / EVTOTAL add-ons: singles, every pair in both orders, the full set in two
orders, on a copy of the plain hack and of its Un-Nerf build; addons.json and caps-signatures.json rows."""
import argparse, itertools, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import h2  # noqa: E402
import h2lib as L  # noqa: E402
from sigs import caps  # noqa: E402

romio = caps.romio
sha1 = h2.sha1
R8B = os.path.join(L.PG, "gen3-hacks-r8b", "out", "hacks")
REQUIRES = {"FACILITY255": ["LEVEL255"]}


def ranges_of_ips(ips):
    return [(o, o + len(b)) for o, b, _ in romio.ips_decode(ips)] if hasattr(romio, "ips_decode") else []


def overlap(a, b):
    return any(x0 < y1 and y0 < x1 for x0, x1 in a for y0, y1 in b)


def sig_rows(name, rev, blk, sites, info):
    rows = []
    reg = [s for s in sites if s["func"] == "region"][0]
    rows.append({"game": name, "revision": rev, "block": blk,
                 "where": "ROM file offset, block marker '%s'; running memory 0x%08X" % (h2.MARKER[blk].rstrip(b"\0").decode(), 0x08000000 + reg["off"]),
                 "offset": "0x%07X" % reg["off"], "retail_hex": "ff" * 16, "patched_hex": reg["post"][:16].hex()})
    for s in sites:
        if s["func"] == "hook":
            rows.append({"game": name, "revision": rev, "block": blk, "where": "ROM file offset; running memory 0x%08X (%s)" % (0x08000000 + s["off"], s["what"]),
                         "offset": "0x%07X" % s["off"], "retail_hex": s["pre"].hex(), "patched_hex": s["post"].hex()})
    sc = [s for s in sites if s["func"] == "script"]
    if sc:
        s = sc[0]
        rows.append({"game": name, "revision": rev, "block": blk, "where": "ROM file offset; running memory 0x%08X (first script site: %s)" % (0x08000000 + s["off"], s["what"]),
                     "offset": "0x%07X" % s["off"], "retail_hex": s["pre"].hex(), "patched_hex": s["post"].hex()})
    return rows


def one(hk, outroot):
    hl = [h for h in L.hacks_fr() if h["key"] == hk][0]
    prof, plain, res, skipped = h2.build_hack(hk, h2.ALL, os.path.join(L.H2, "build"))
    un = L.rd(hl["unnerf"])
    od = os.path.join(outroot, hk)
    ad = os.path.join(od, "addons")
    os.makedirs(ad, exist_ok=True)
    stem = os.path.basename(hl["plain"])[:-4]
    checks = []

    def ok(name, cond):
        checks.append((name, bool(cond)))
        if not cond:
            raise h2.H2Error("%s gate failed: %s" % (hk, name))

    mine = list(res)
    # my blocks' pre-images must hold in the Un-Nerf build too (so the same IPS stacks there)
    for b in mine:
        for s in res[b]["sites"]:
            ok("%s pre-image at 0x%X also in the Un-Nerf build" % (b, s["off"]), un[s["off"]:s["off"] + len(s["pre"])] == s["pre"])
    ips, direct, rng = {}, {}, {}
    for b in mine:
        direct[b] = h2.apply(plain, res[b]["sites"])
        ips[b] = romio.ips_make(plain, direct[b])
        rng[b] = [(s["off"], s["off"] + len(s["post"])) for s in res[b]["sites"]]
        caps.wr(os.path.join(ad, "%s.%s.ips" % (stem, b)), ips[b])
        caps.wr(os.path.join(ad, "%s.%s.bps" % (stem, b)), romio.bps_make(plain, direct[b]))
    r8a = json.load(open(os.path.join(R8B, hk, "addons", "addons.json")))
    for a in r8a["addons"]:
        ips[a["block"]] = L.rd(os.path.join(R8B, hk, "addons", a["file"]))
        rng[a["block"]] = [(o, o + len(bb)) for o, bb, _ in romio.ips_decode(ips[a["block"]])]
    allb = [a["block"] for a in r8a["addons"]] + mine
    for x, y in itertools.combinations(allb, 2):
        ok("%s and %s write disjoint bytes" % (x, y), not overlap(rng[x], rng[y]))
    ok("no blocks: the build is the plain hack byte for byte", h2.apply(plain, []) == plain)

    def stack(base, seq):
        r = base
        for b in seq:
            r = romio.ips_apply(r, ips[b])
        return r

    def direct_of(base, seq):
        sites = [s for b in seq if b in res for s in res[b]["sites"]]
        r = h2.apply(base, sites)
        for b in seq:
            if b not in res:
                r = romio.ips_apply(r, ips[b])   # R8b blocks: their own IPS is their direct build (R8b gate)
        return r

    results = {"plain": {}, "unnerf": {}}
    for label, base in (("plain", plain), ("unnerf", un)):
        for b in allb:
            r = stack(base, [b])
            ok("%s single on a copy of the %s build = direct build" % (b, label), r == direct_of(base, [b]))
            results[label][b] = sha1(r)
        for x, y in itertools.combinations(allb, 2):
            d = direct_of(base, [x, y])
            ok("pair %s+%s on %s, both orders = direct build" % (x, y, label), stack(base, [x, y]) == d and stack(base, [y, x]) == d)
            results[label]["%s+%s" % (x, y)] = sha1(d)
        full = direct_of(base, allb)
        ok("full set on %s, forward order" % label, stack(base, allb) == full)
        ok("full set on %s, reverse order" % label, stack(base, allb[::-1]) == full)
        ok("full set on %s: size kept" % label, len(full) == len(base))
        ok("full set on %s: GBA header checksum kept" % label, caps.hdr_ok(full) == caps.hdr_ok(base))
        results[label]["ALL"] = sha1(full)
        if label == "plain":
            fullplain = full
    fips = romio.ips_make(plain, fullplain)
    caps.wr(os.path.join(od, "%s.allblocks-h2+r8b.ips" % stem), fips)
    ok("all-blocks IPS (H2 + R8b) on the plain hack = full build", romio.ips_apply(plain, fips) == fullplain)
    caps.wr(os.path.join(od, "%s [%s].gba" % (stem, "+".join(allb))), fullplain)
    rev = "hack plain sha1 " + hl["plainSha1"]
    addons = []
    for b in mine:
        addons.append({"block": b, "file": "%s.%s.ips" % (stem, b), "sha1": sha1(ips[b]), "bps": "%s.%s.bps" % (stem, b),
                       "requires": REQUIRES.get(b, []), "conflicts": [], "result_sha1_on_base": results["plain"][b],
                       "result_sha1_on_unnerf": results["unnerf"][b], "lane": "X1" if b == "CHOICES" else "H2 (rebuilt by X1)"})
    for a in r8a["addons"]:
        addons.append(dict(a, lane="R8b", file="../../../../gen3-hacks-r8b/out/hacks/%s/addons/%s" % (hk, a["file"])))
    aj = {"game": hl["name"], "revision": rev, "base_build": os.path.basename(hl["plain"]), "base_build_sha1": sha1(plain),
          "all_blocks_sha1": results["plain"]["ALL"], "unnerf_build": os.path.basename(hl["unnerf"]),
          "unnerf_build_sha1": sha1(un), "unnerf_all_blocks_sha1": results["unnerf"]["ALL"], "addons": addons,
          "skipped": skipped, "not_applicable": {b: skipped[b] for b in skipped},
          "notes": ["IPS add-ons write disjoint bytes (checked against each other and R8b's LEVEL255/EVTOTAL): any mix "
                    "applies in any order to the plain hack or to its Un-Nerf build and gives the bytes of the direct build",
                    "FACILITY255 needs LEVEL255 at run time (it checks R8b's first LEVEL255 site); REMATCH rounds above 100 "
                    "also need LEVEL255, without it every round is level 100",
                    "BPS files apply to the plain hack only", "UNTESTED DRAFT: built only, never played"]}
    caps.wr(os.path.join(ad, "addons.json"), (json.dumps(aj, indent=1, ensure_ascii=False) + "\n").encode())
    rows = []
    for b in mine:
        rows += sig_rows(hl["name"], rev, b, res[b]["sites"], res[b]["info"])
    caps.wr(os.path.join(od, "caps-signatures.json"), (json.dumps(rows, indent=1, ensure_ascii=False) + "\n").encode())
    caps.wr(os.path.join(od, "sites.json"), (json.dumps({
        "schema": "is2l-h2-hack-blocks/1", "hack": hl["name"], "key": hk, "plainSha1": hl["plainSha1"],
        "status": "UNTESTED DRAFT, built only, never played",
        "blocks": {b: {"info": res[b]["info"], "sites": [{"rom": "0x%07X" % s["off"], "len": len(s["post"]),
                                                           "pre": s["pre"].hex() if len(s["pre"]) <= 64 else "ff*%d" % len(s["pre"]),
                                                           "post": s["post"].hex() if len(s["post"]) <= 64 else "sha1:" + sha1(s["post"]),
                                                           "what": s["what"]} for s in res[b]["sites"]]} for b in mine}},
        indent=1, ensure_ascii=False, default=str) + "\n").encode())
    rep = {"hack": hk, "blocks_h2": mine, "blocks_r8b": [a["block"] for a in r8a["addons"]], "skipped": skipped,
           "plainSha1": sha1(plain), "unnerfSha1": sha1(un), "results": results, "ips": {b: sha1(ips[b]) for b in allb},
           "checks": checks, "failed": sum(1 for _, c in checks if not c)}
    caps.wr(os.path.join(od, "gate.json"), (json.dumps(rep, indent=1) + "\n").encode())
    return rep, rows, aj


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("hacks", nargs="+")
    a = ap.parse_args(argv)
    allrows, index = [], {}
    for hk in a.hacks:
        rep, rows, aj = one(hk, a.out)
        allrows += rows
        index[hk] = {"addons": "%s/addons/addons.json" % hk, "all_blocks_sha1": aj["all_blocks_sha1"],
                     "unnerf_all_blocks_sha1": aj["unnerf_all_blocks_sha1"], "skipped": aj["skipped"]}
        print("%-12s checks %4d failed %d  all %s  unnerf-all %s  skipped %s" % (
            hk, len(rep["checks"]), rep["failed"], rep["results"]["plain"]["ALL"][:12], rep["results"]["unnerf"]["ALL"][:12],
            list(rep["skipped"])))
    caps.wr(os.path.join(a.out, "caps-signatures.json"), (json.dumps(allrows, indent=1, ensure_ascii=False) + "\n").encode())
    caps.wr(os.path.join(a.out, "addons-index.json"), (json.dumps(index, indent=1) + "\n").encode())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
