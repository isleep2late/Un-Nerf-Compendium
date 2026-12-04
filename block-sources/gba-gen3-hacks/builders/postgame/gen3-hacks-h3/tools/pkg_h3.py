#!/usr/bin/env python3
"""UNTESTED DRAFT (lane H3). Packaging + BUILD GATE: per hack, every block as a stackable IPS add-on (and a BPS for the
plain hack), proved by SHA-1 on a copy of the plain hack and of its Un-Nerf build: singles, every pair in both
orders, the full set in two orders, the full IPS, size/header kept, no-block build = plain hack, and the stack with
lane R8b's LEVEL255/EVTOTAL all-blocks IPS in both orders where R8b built that hack. addons.json and
caps-signatures.json rows in the round 7 shapes."""
import argparse
import hashlib
import itertools
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import h3  # noqa: E402

romio = h3.romio
caps = h3.caps
GBA = h3.GBA
R8B = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-r8b/out/hacks"


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def sig_rows(hk, blk, r):
    rows = []
    name = hk.h["name"]
    rev = "hack plain sha1 " + hk.h["plainSha1"]
    reg = r["sites"][0]
    rows.append({"game": name, "revision": rev, "block": blk,
                 "where": "ROM file offset, %s marker at the block region start; running memory 0x%08X" % (blk, GBA + reg["off"]),
                 "offset": "0x%06X" % reg["off"], "retail_hex": "ff" * 16, "patched_hex": reg["post"][:16].hex()})
    for s in [x for x in r["sites"] if x["kind"] in ("hook", "script")][:3]:
        rows.append({"game": name, "revision": rev, "block": blk,
                     "where": "ROM file offset; running memory 0x%08X (%s)" % (GBA + s["off"], s["what"][:90]),
                     "offset": "0x%06X" % s["off"], "retail_hex": s["pre"][:12].hex(), "patched_hex": s["post"][:12].hex()})
    return rows


def one(key, gen, build, outroot):
    hk, out = h3.build_hack(key, gen, build)
    blocks = [b for b in h3.BLOCK_ORDER if b in out]
    plain = hk.rom
    un = hk.unnerf
    checks = []

    def ok(what, cond):
        checks.append({"check": what, "pass": bool(cond)})
        if not cond:
            print("  FAIL", key, what, file=sys.stderr)

    def direct(base, bl):
        return h3.apply_sites(base, [s for b in h3.BLOCK_ORDER if b in bl for s in out[b]["sites"]])

    od = os.path.join(outroot, "hacks", key)
    ad = os.path.join(od, "addons")
    os.makedirs(ad, exist_ok=True)
    stem = key
    files = {}
    for b in blocks:
        single = direct(plain, [b])
        ips = romio.ips_make(plain, single)
        bps = romio.bps_make(plain, single)
        p = os.path.join(ad, "%s.%s.ips" % (stem, b))
        caps.wr(p, ips)
        caps.wr(p[:-4] + ".bps", bps)
        files[b] = ips
        ok("%s single IPS on a copy of the plain hack = direct build" % b, romio.ips_apply(plain, ips) == single)
        ok("%s keeps size and header" % b, len(single) == len(plain) and caps.hdr_ok(single))
    for a, c in itertools.combinations(blocks, 2):
        want = direct(plain, [a, c])
        ok("pair %s+%s, both orders = direct pair build" % (a, c),
           romio.ips_apply(romio.ips_apply(plain, files[a]), files[c]) == want ==
           romio.ips_apply(romio.ips_apply(plain, files[c]), files[a]))
    full = direct(plain, blocks)
    fwd, rev = plain, plain
    for b in blocks:
        fwd = romio.ips_apply(fwd, files[b])
    for b in reversed(blocks):
        rev = romio.ips_apply(rev, files[b])
    ok("full set stacked in order and in reverse = full build", fwd == full == rev)
    fullips = romio.ips_make(plain, full)
    caps.wr(os.path.join(od, "%s.allblocks.ips" % stem), fullips)
    ok("full-set IPS on the plain hack = full build", romio.ips_apply(plain, fullips) == full)
    ok("no blocks = the plain hack byte for byte", direct(plain, []) == plain)
    unres = None
    if un:
        ufull = direct(un, blocks)
        for b in blocks:
            ok("%s IPS (made on the plain hack) on a copy of the Un-Nerf build = direct build there" % b,
               romio.ips_apply(un, files[b]) == direct(un, [b]))
        for a, c in itertools.combinations(blocks, 2):
            ok("pair %s+%s on the Un-Nerf build, both orders" % (a, c),
               romio.ips_apply(romio.ips_apply(un, files[a]), files[c]) == direct(un, [a, c]) ==
               romio.ips_apply(romio.ips_apply(un, files[c]), files[a]))
        ok("full-set IPS on the Un-Nerf build = direct full build there", romio.ips_apply(un, fullips) == ufull)
        unres = {"file": os.path.basename(hk.h["unnerf"]), "sha1": sha1(un), "allblocks_sha1": sha1(ufull)}
    # stack with lane R8b's LEVEL255/EVTOTAL (built in parallel lanes, not an input of this lane's blocks)
    r8 = os.path.join(R8B, key, "%s.allblocks.ips" % os.path.basename(hk.h["plain"])[:-4])
    stack = None
    if os.path.exists(r8):
        r8ips = open(r8, "rb").read()
        a1 = romio.ips_apply(romio.ips_apply(plain, r8ips), fullips)
        a2 = romio.ips_apply(romio.ips_apply(plain, fullips), r8ips)
        ok("with R8b LEVEL255+EVTOTAL: R8b then H3 = H3 then R8b", a1 == a2)
        stack = {"r8b_ips": r8, "r8b_ips_sha1": sha1(r8ips), "result_sha1": sha1(a1)}
    addons = []
    for b in blocks:
        single = direct(plain, [b])
        addons.append({"game": hk.h["name"], "block": b, "file": "%s.%s.ips" % (stem, b), "sha1": sha1(files[b]),
                       "bps": "%s.%s.bps" % (stem, b), "base_build_sha1": hk.h["plainSha1"],
                       "result_sha1_on_base": sha1(single),
                       "result_sha1_on_unnerf": sha1(direct(un, [b])) if un else None,
                       "unnerf_build_sha1": sha1(un) if un else None,
                       "requires": ["LEVEL255"] if b == "FACILITY255" else [], "conflicts": [],
                       "marker_offset": "0x%06X" % out[b]["sites"][0]["off"], "region": out[b]["region"],
                       "stacks_with": "R8b/H1 LEVEL255 and EVTOTAL in any order (disjoint bytes); the H3 blocks need "
                                      "no other block at build time; FACILITY255 and the REMATCH levels above 100 act "
                                      "only when the game's maximum level is above 100 (checked while the game runs)"})
    caps.wr(os.path.join(ad, "addons.json"), (json.dumps({"schema": "is2l-unc-addons/1", "hack": key, "addons": addons},
                                                           indent=1) + "\n").encode())
    rows = [row for b in blocks for row in sig_rows(hk, b, out[b])]
    caps.wr(os.path.join(od, "caps-signatures.json"), (json.dumps(rows, indent=1) + "\n").encode())
    gate = {"hack": key, "plainSha1": sha1(plain), "blocks": blocks, "allblocks_sha1": sha1(full),
            "ips": {b: sha1(files[b]) for b in blocks}, "unnerf": unres, "r8b_stack": stack, "checks": checks,
            "pass": all(c["pass"] for c in checks)}
    caps.wr(os.path.join(od, "gate.json"), (json.dumps(gate, indent=1) + "\n").encode())
    return gate, addons, rows


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("hacks", nargs="+")
    ap.add_argument("--gen", required=True)
    ap.add_argument("--build", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    allrows, index, rc = [], [], 0
    for key in a.hacks:
        try:
            g, addons, rows = one(key, a.gen, a.build, a.out)
        except h3.H3Error as e:
            print("%s REFUSED: %s" % (key, e))
            rc = 1
            continue
        allrows += rows
        index.append({"hack": key, "addons": "hacks/%s/addons/addons.json" % key, "allblocks_sha1": g["allblocks_sha1"],
                      "pass": g["pass"], "checks": len(g["checks"])})
        print("%s %s checks %d pass %s full %s" % (key, "+".join(g["blocks"]), len(g["checks"]), g["pass"], g["allblocks_sha1"][:8]))
        rc |= 0 if g["pass"] else 1
    caps.wr(os.path.join(a.out, "caps-signatures.json"), (json.dumps(allrows, indent=1) + "\n").encode())
    caps.wr(os.path.join(a.out, "addons-index.json"), (json.dumps(index, indent=1) + "\n").encode())
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
