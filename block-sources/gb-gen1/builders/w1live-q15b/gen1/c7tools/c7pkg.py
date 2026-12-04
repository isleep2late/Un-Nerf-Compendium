#!/usr/bin/env python3
"""Round 7 D1-gen1: checks and packaging of one c7rematch folder.

spec json: {"out": dir, "blocks": ["LEVEL255", "REMATCH"],
            "games": [{"name", "game", "revision", "retail", "roms": {variant: path},
                       "syms": {variant: path}, "neither_expect", "sig": [[symbol, n], ...],
                       "sig_offsets": [[label, offset, n], ...] (optional, for byte-patch forms)}]}
variants: neither (= newest base Un-Nerf build), level, rematch, both.
Checks: global checksum kept, nothing moved (symbols), the two blocks touch
disjoint bytes, every add-on applies to a copy of the base and gives the
variant's SHA-1, LEVEL255 then REMATCH and REMATCH then LEVEL255 give the
all-blocks SHA-1. Writes patches, addons.json, SHA1SUMS, signature rows.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c7lib as C

VAR = {"LEVEL255": "level", "REMATCH": "rematch"}


def moved(sa, sb):
    a, b = C.load_sym(sa), C.load_sym(sb)
    return [k for k in a if k in b and a[k] != b[k]]


def main(spec_path):
    spec = json.load(open(spec_path))
    out = spec["out"]
    os.makedirs(out, exist_ok=True)
    sums, report, sigrows = [], [], []
    for g in spec["games"]:
        R = {v: C.rd(p) for v, p in g["roms"].items()}
        retail = C.rd(g["retail"])
        ne = R["neither"]
        assert C.sha1(ne) == g["neither_expect"], (g["name"], C.sha1(ne))
        row = {"game": g["name"], "revision": g["revision"], "retail_sha1": C.sha1(retail),
               "base_build_sha1": C.sha1(ne)}
        for v in ("level", "rematch", "both"):
            assert len(R[v]) == len(ne)
            assert R[v][0x14E:0x150] == ne[0x14E:0x150], (g["name"], v, "global checksum changed")
            assert R[v][0x100:0x14E] == ne[0x100:0x14E], (g["name"], v, "header changed")
            if g.get("syms"):
                mv = moved(g["syms"]["neither"], g["syms"][v])
                assert not mv, (g["name"], v, mv[:5])
        dl, dr = C.changed(ne, R["level"]), C.changed(ne, R["rematch"])
        assert not (dl & dr), (g["name"], "blocks share bytes", sorted(dl & dr)[:8])
        over = bytearray(ne)
        for i in dl:
            over[i] = R["level"][i]
        for i in dr:
            over[i] = R["rematch"][i]
        assert bytes(over) == R["both"], (g["name"], "both != level + rematch")
        row["changed_bytes"] = {"LEVEL255": len(dl), "REMATCH": len(dr)}
        # add-ons over the base build
        addons = []
        P = {}
        for blk in spec["blocks"]:
            v = VAR[blk]
            d = os.path.join(out, "addons", blk)
            os.makedirs(d, exist_ok=True)
            fi = os.path.join(d, "%s_%s.ips" % (g["name"], blk))
            fb = os.path.join(d, "%s_%s.bps" % (g["name"], blk))
            P[blk] = C.ips(ne, R[v])
            open(fi, "wb").write(P[blk])
            open(fb, "wb").write(C.bps_make(ne, R[v]))
            assert C.ips_apply(ne, P[blk]) == R[v]
            assert C.bps_apply(ne, C.rd(fb)) == R[v]
            addons.append({"block": blk, "file": os.path.relpath(fi, out), "sha1": C.sha1(C.rd(fi)),
                           "bps": os.path.relpath(fb, out), "bps_sha1": C.sha1(C.rd(fb)),
                           "result_sha1": C.sha1(R[v]),
                           "requires": [], "conflicts": [],
                           "note": ("rounds above level 100 need LEVEL255 (detected at run time)" if blk == "REMATCH" else "")})
            for f in (fi, fb):
                sums.append("%s  %s" % (C.sha1(C.rd(f)), os.path.relpath(f, out)))
        proofs = []
        for blk in spec["blocks"]:
            proofs.append({"apply": [blk], "result_sha1": C.sha1(C.ips_apply(ne, P[blk])), "expect": C.sha1(R[VAR[blk]]), "ok": True})
        for order in (("LEVEL255", "REMATCH"), ("REMATCH", "LEVEL255")):
            x = ne
            for blk in order:
                x = C.ips_apply(x, P[blk])
            assert x == R["both"], (g["name"], order)
            proofs.append({"apply": list(order), "result_sha1": C.sha1(x), "expect": C.sha1(R["both"]), "ok": True})
        # all blocks: from the base build and from the clean retail ROM
        d = os.path.join(out, "all")
        os.makedirs(d, exist_ok=True)
        extra = [(C.rd(pth), "from-" + tg) for tg, pth in g.get("retail_extra", [])]
        for src, tag in [(ne, "from-base"), (retail, "from-retail")] + extra:
            fi = os.path.join(d, "%s_UnNerf_all_%s.ips" % (g["name"], tag))
            fb = os.path.join(d, "%s_UnNerf_all_%s.bps" % (g["name"], tag))
            ip = C.ips(src, R["both"]) if len(src) == len(R["both"]) else None
            if ip is not None:
                open(fi, "wb").write(ip)
                assert C.ips_apply(src, ip) == R["both"]
                sums.append("%s  %s" % (C.sha1(ip), os.path.relpath(fi, out)))
            bp = C.bps_make(src, R["both"])
            open(fb, "wb").write(bp)
            assert C.bps_apply(src, bp) == R["both"]
            sums.append("%s  %s" % (C.sha1(bp), os.path.relpath(fb, out)))
        for v in ("neither", "level", "rematch", "both"):
            sums.append("%s  %s (ROM %s, built; patches applied to copies give it)" % (C.sha1(R[v]), g["name"], v))
        row["proofs"] = proofs
        row["all_blocks_sha1"] = C.sha1(R["both"])
        report.append(row)
        aj = {"game": g["game"], "revision": g["revision"], "base_build_sha1": C.sha1(ne),
              "all_blocks_sha1": C.sha1(R["both"]), "addons": addons,
              "not_applicable": {"EVTOTAL": "Gen 1 uses Stat Experience; there is no 510 total",
                                 "FACILITY255": "Gen 1 has no battle facility",
                                 "FACILITYHACKMONS": "Gen 1 has no battle facility (owner: the Champion rematch plays that role)"},
              "layering": "IPS add-ons touch disjoint bytes and keep the global checksum, so any mix applies in any order; BPS files carry the base build's CRC and apply to the base build only",
              "proofs": proofs}
        json.dump(aj, open(os.path.join(out, "addons-%s.json" % g["name"]), "w"), indent=1)
        # signature rows (REMATCH), same shape as round 6
        if g.get("syms"):
            S = C.load_sym(g["syms"]["rematch"])
            for nm, n in g["sig"]:
                b, a = S[nm]
                o = C.off(b, a)
                rb = R["rematch"]
                assert rb[o:o + n] != ne[o:o + n], (g["name"], nm)
                sigrows.append({"game": g["game"], "revision": g["revision"], "block": "REMATCH",
                                "where": "ROM %02X:%04X (%s); running memory bank %02X address $%04X" % (b, a, nm, b, a),
                                "offset": "0x%06X" % o, "retail_hex": retail[o:o + n].hex() if o + n <= len(retail) else "",
                                "patched_hex": rb[o:o + n].hex()})
        for lab, o, n in g.get("sig_offsets", []):
            b, a = (o // 0x4000, o if o < 0x4000 else 0x4000 + o % 0x4000)
            rb = R["rematch"]
            assert rb[o:o + n] != ne[o:o + n], (g["name"], lab)
            sigrows.append({"game": g["game"], "revision": g["revision"], "block": "REMATCH",
                            "where": "ROM %02X:%04X (%s); running memory bank %02X address $%04X" % (b, a, lab, b, a),
                            "offset": "0x%06X" % o, "retail_hex": retail[o:o + n].hex() if o + n <= len(retail) else "",
                            "patched_hex": rb[o:o + n].hex()})
        print(g["name"], "ok", row["changed_bytes"], "all", row["all_blocks_sha1"][:12])
    open(os.path.join(out, "SHA1SUMS"), "w").write("\n".join(sums) + "\n")
    json.dump(report, open(os.path.join(out, "outputs.json"), "w"), indent=1)
    json.dump(sigrows, open(os.path.join(out, "rematch-signatures.json"), "w"), indent=1)
    print("signature rows", len(sigrows))


if __name__ == "__main__":
    main(sys.argv[1])
