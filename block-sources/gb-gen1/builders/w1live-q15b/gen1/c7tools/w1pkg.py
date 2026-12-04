#!/usr/bin/env python3
"""Lane W1 (quant9): checks and packaging of the Gen 1 REMATCH LIVE / POOL builds.

  w1pkg.py <d1 pkg.json> [<d1 pkg.json> ...] --roms <lane folder> --out <out dir> [--formA-work <dir>]

Takes the round 7 (lane D1 / E3) package spec for the names, retail dumps and
signature symbols, and this lane's builds in <lane folder>/roms/<variant>/:
neither, level, live (REMATCH LIVE), bothlive (LEVEL255 + REMATCH LIVE),
rematch (REMATCH POOL), both (LEVEL255 + REMATCH POOL).
Checks: header and global checksum kept, no symbol moved, LEVEL255 disjoint
from either REMATCH form, both = level + rematch byte for byte (LIVE and
POOL), every add-on (IPS and BPS) applied to a copy of the base gives its
build, both orders of each pair give the all-blocks SHA-1.
Writes add-ons, all-blocks patches, addons-<game>.json, outputs.json,
rematch-signatures.json (rows marked "livegen": LIVE / POOL / LIVE and POOL)
and SHA1SUMS. Refuses an existing out dir.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c7lib as C

VARS = ("neither", "level", "live", "bothlive", "rematch", "both")
BLK = {"LEVEL255": "level", "REMATCH": "live", "REMATCH_POOL": "rematch"}
FULL = {"REMATCH": "bothlive", "REMATCH_POOL": "both"}


def moved(sa, sb):
    a, b = C.load_sym(sa), C.load_sym(sb)
    return [k for k in a if k in b and a[k] != b[k]]


def remap(p, lane, ext_key):
    """roms/<v>/<file> of the round 7 spec -> this lane's roms/<v>/<file>"""
    rel = p.split("roms/", 1)[1]
    return os.path.join(lane, "roms", rel)


def main():
    a = sys.argv[1:]
    specs = a[:a.index("--roms")]
    lane = a[a.index("--roms") + 1]
    out = a[a.index("--out") + 1]
    fw = a[a.index("--formA-work") + 1] if "--formA-work" in a else None
    assert not os.path.exists(out), "refusing to overwrite " + out
    os.makedirs(out)
    sums, report, sigrows = [], [], []
    for sp in specs:
        spec = json.load(open(sp))
        sd = os.path.dirname(os.path.abspath(sp))
        for g in spec["games"]:
            key = os.path.basename(g["roms"]["neither"]).rsplit(".", 1)[0]
            rp = {v: remap(g["roms"]["neither"].replace("/neither/", "/%s/" % v), lane, key) for v in VARS}
            R = {v: C.rd(p) for v, p in rp.items()}
            sy = None
            if g.get("syms"):
                sy = {v: rp[v].rsplit(".", 1)[0] + ".sym" for v in VARS}
            retail = C.rd(os.path.join(sd, g["retail"]))
            ne = R["neither"]
            assert C.sha1(ne) == g["neither_expect"], (g["name"], C.sha1(ne))
            row = {"game": g["name"], "revision": g["revision"], "retail_sha1": C.sha1(retail),
                   "base_build_sha1": C.sha1(ne)}
            for v in VARS[1:]:
                assert len(R[v]) == len(ne)
                assert R[v][0x14E:0x150] == ne[0x14E:0x150], (g["name"], v, "global checksum changed")
                assert R[v][0x100:0x14E] == ne[0x100:0x14E], (g["name"], v, "header changed")
                if sy:
                    mv = moved(sy["neither"], sy[v])
                    assert not mv, (g["name"], v, mv[:5])
            D = {b: C.changed(ne, R[v]) for b, v in BLK.items()}
            for b in ("REMATCH", "REMATCH_POOL"):
                assert not (D["LEVEL255"] & D[b]), (g["name"], "LEVEL255 and %s share bytes" % b)
                over = bytearray(ne)
                for i in D["LEVEL255"]:
                    over[i] = R["level"][i]
                for i in D[b]:
                    over[i] = R[BLK[b]][i]
                assert bytes(over) == R[FULL[b]], (g["name"], b, "all != level + block")
            row["changed_bytes"] = {b: len(d) for b, d in D.items()}
            addons, P = [], {}
            for blk, v in BLK.items():
                d = os.path.join(out, "addons", blk)
                os.makedirs(d, exist_ok=True)
                fi = os.path.join(d, "%s_%s.ips" % (g["name"], blk))
                fb = os.path.join(d, "%s_%s.bps" % (g["name"], blk))
                P[blk] = C.ips(ne, R[v])
                open(fi, "wb").write(P[blk])
                open(fb, "wb").write(C.bps_make(ne, R[v]))
                assert C.ips_apply(ne, P[blk]) == R[v]
                assert C.bps_apply(ne, C.rd(fb)) == R[v]
                note = {"LEVEL255": "",
                        "REMATCH": "LIVE (default): every rematch team is generated in the game at battle start "
                                   "(rematch/livegen, seeded from the game's Random); rounds above level 100 need LEVEL255 (detected at run time)",
                        "REMATCH_POOL": "POOL: the round 7 REMATCH (teams picked from the baked tables); same hooks as REMATCH, "
                                        "so take one of the two; rounds above level 100 need LEVEL255"}[blk]
                addons.append({"block": blk, "file": os.path.relpath(fi, out), "sha1": C.sha1(C.rd(fi)),
                               "bps": os.path.relpath(fb, out), "bps_sha1": C.sha1(C.rd(fb)),
                               "result_sha1": C.sha1(R[v]), "requires": [],
                               "conflicts": {"REMATCH": ["REMATCH_POOL"], "REMATCH_POOL": ["REMATCH"]}.get(blk, []),
                               "default": blk != "REMATCH_POOL", "note": note})
                for f in (fi, fb):
                    sums.append("%s  %s" % (C.sha1(C.rd(f)), os.path.relpath(f, out)))
            proofs = []
            for blk, v in BLK.items():
                proofs.append({"apply": [blk], "result_sha1": C.sha1(C.ips_apply(ne, P[blk])), "expect": C.sha1(R[v]), "ok": True})
            for rb in ("REMATCH", "REMATCH_POOL"):
                for order in (("LEVEL255", rb), (rb, "LEVEL255")):
                    x = ne
                    for blk in order:
                        x = C.ips_apply(x, P[blk])
                    assert x == R[FULL[rb]], (g["name"], order)
                    proofs.append({"apply": list(order), "result_sha1": C.sha1(x), "expect": C.sha1(R[FULL[rb]]), "ok": True})
            d = os.path.join(out, "all")
            os.makedirs(d, exist_ok=True)
            extra = [(C.rd(os.path.join(sd, pth)), "from-" + tg) for tg, pth in g.get("retail_extra", [])]
            for full, tagf in (("bothlive", ""), ("both", "_POOL")):
                for src, tag in [(ne, "from-base"), (retail, "from-retail")] + extra:
                    fi = os.path.join(d, "%s_UnNerf_all%s_%s.ips" % (g["name"], tagf, tag))
                    fb = os.path.join(d, "%s_UnNerf_all%s_%s.bps" % (g["name"], tagf, tag))
                    if len(src) == len(R[full]):
                        ip = C.ips(src, R[full])
                        open(fi, "wb").write(ip)
                        assert C.ips_apply(src, ip) == R[full]
                        sums.append("%s  %s" % (C.sha1(ip), os.path.relpath(fi, out)))
                    bp = C.bps_make(src, R[full])
                    open(fb, "wb").write(bp)
                    assert C.bps_apply(src, bp) == R[full]
                    sums.append("%s  %s" % (C.sha1(bp), os.path.relpath(fb, out)))
            for v in VARS:
                sums.append("%s  %s (ROM %s, built; patches applied to copies give it)" % (C.sha1(R[v]), g["name"], v))
            row["proofs"] = proofs
            row["all_blocks_sha1"] = C.sha1(R["bothlive"])
            row["all_blocks_pool_sha1"] = C.sha1(R["both"])
            report.append(row)
            aj = {"game": g["game"], "revision": g["revision"], "base_build_sha1": C.sha1(ne),
                  "all_blocks_sha1": C.sha1(R["bothlive"]), "all_blocks_is": "LEVEL255 + REMATCH (LIVE, default)",
                  "all_blocks_pool_sha1": C.sha1(R["both"]), "addons": addons,
                  "not_applicable": {"EVTOTAL": "Gen 1 uses Stat Experience; there is no 510 total",
                                     "FACILITY255": "Gen 1 has no battle facility",
                                     "FACILITYHACKMONS": "Gen 1 has no battle facility (owner: the Champion rematch plays that role)"},
                  "layering": "IPS add-ons touch disjoint bytes and keep the global checksum, so LEVEL255 with either REMATCH form "
                              "applies in any order; REMATCH (LIVE) and REMATCH_POOL share their hooks and exclude each other; "
                              "BPS files carry the base build's CRC and apply to the base build only",
                  "proofs": proofs}
            json.dump(aj, open(os.path.join(out, "addons-%s.json" % g["name"]), "w"), indent=1)

            def add(off, n, where, lab):
                b, a_ = (off // 0x4000, off if off < 0x4000 else 0x4000 + off % 0x4000)
                lv, po = R["live"][off:off + n], R["rematch"][off:off + n]
                rows = []
                if lv != ne[off:off + n]:
                    rows.append(("LIVE and POOL" if lv == po else "LIVE", lv))
                if po != ne[off:off + n] and po != lv:
                    rows.append(("POOL", po))
                for mode, pb in rows:
                    sigrows.append({"game": g["game"], "revision": g["revision"], "block": "REMATCH", "livegen": mode,
                                    "where": "ROM %02X:%04X (%s); running memory bank %02X address $%04X" % (b, a_, lab, b, a_),
                                    "offset": "0x%06X" % off, "retail_hex": retail[off:off + n].hex() if off + n <= len(retail) else "",
                                    "patched_hex": pb.hex()})
            if sy:
                SL, SP = C.load_sym(sy["live"]), C.load_sym(sy["rematch"])
                for nm, n in g["sig"]:
                    for S_ in (SL, SP):
                        if nm in S_:
                            add(C.off(*S_[nm]), n, nm, nm)
                add(C.off(*SL["UncRematchLiveParty"]), 16, "UncRematchLiveParty (LIVE)", "")
                add(C.off(*SP["UncRematchTeams_brock"]), 16, "UncRematchTeams_brock (POOL baked teams)", "")
            else:
                for lab, o, n in g.get("sig_offsets", []):
                    add(o, n, lab, lab)
                for wd, nm in ((key, "UncRematchLiveParty"), (key + "-pool", "UncRematchTeams_brock")):
                    s_ = C.load_sym(os.path.join(fw, wd, "out.sym"))
                    add(C.off(*s_[nm]), 16, nm, nm)
            print(g["name"], "ok", row["changed_bytes"], "all LIVE", row["all_blocks_sha1"][:12], "POOL", row["all_blocks_pool_sha1"][:12])
    # de-duplicate rows (a symbol at the same place in both builds)
    seen, rows = set(), []
    for r in sigrows:
        k = (r["game"], r["revision"], r["offset"], r["patched_hex"])
        if k not in seen:
            seen.add(k)
            rows.append(r)
    open(os.path.join(out, "SHA1SUMS"), "w").write("\n".join(sums) + "\n")
    json.dump(report, open(os.path.join(out, "outputs.json"), "w"), indent=1)
    json.dump(rows, open(os.path.join(out, "rematch-signatures.json"), "w"), indent=1)
    print("signature rows", len(rows))


if __name__ == "__main__":
    main()
