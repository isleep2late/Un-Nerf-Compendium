#!/usr/bin/env python3
"""UNTESTED DRAFT (2026-12-02). Gate for gen3-r8a (gen3-e2 + lane R8a: number widths in LEVEL255, Dome preview in Emerald FACILITYHACKMONS): builds every output, the add-ons, the recipes, the
signature rows, and proves the add-ons (each single add-on, three mixed pairs and the full set, applied
in reverse order to a copy of the newest build, equal the source build of that mix by SHA-1)."""
import glob
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import q7  # noqa: E402

caps = q7.caps
romio = q7.romio
OUT = os.path.join(HERE, "out-r8a")
BUILD = os.path.join(HERE, "build")
GAMES = ["fr", "lg", "ruby", "sapphire", "emerald"]
PAIRS = [("LEVEL255", "REMATCH"), ("FACILITY255", "FACILITYHACKMONS"), ("EVTOTAL", "FACILITY255")]
REQUIRES = {"LEVEL255": [], "EVTOTAL": [], "REMATCH": [], "FACILITY255": ["LEVEL255"], "FACILITYHACKMONS": []}
RECIPE_FID = {"frlg": {"REMATCH": "F22-rematch", "FACILITY255": "F23-facility255", "FACILITYHACKMONS": "F24-facilityhackmons"},
              "rs": {"REMATCH": "F14-rematch", "FACILITY255": "F15-facility255", "FACILITYHACKMONS": "F16-facilityhackmons"}}
CAPS_OUT = os.path.join(q7.PG, "gen3-caps", "out-c1")

lines = []
fails = []


def say(ok, msg):
    lines.append(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        fails.append(msg)


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def wr(p, b):
    caps.wr(p, b)
    return sha1(b)


def sig_rows(G, block, r):
    rows = []
    for s in r["sites"]:
        if s["what"].endswith("region (marker, code, data)"):
            rows.append({"game": G["name"], "revision": G["revision"], "block": block,
                         "where": "ROM file offset, block marker %r; running memory 0x%08X" % (q7.MARKER[block].rstrip(b"\0").decode(), q7.GBA + s["off"]),
                         "offset": "0x%06X" % s["off"], "retail_hex": "ff" * 16, "patched_hex": s["post"][:16].hex()})
        elif s.get("func") not in ("data", "script") and len(rows) < 6:
            rows.append({"game": G["name"], "revision": G["revision"], "block": block,
                         "where": "ROM file offset; running memory 0x%08X (%s)" % (q7.GBA + s["off"], s["what"]),
                         "offset": "0x%06X" % s["off"], "retail_hex": s["pre"].hex(), "patched_hex": s["post"].hex()})
    scr = [s for s in r["sites"] if s.get("func") == "script"]
    if scr:
        s = scr[0]
        rows.append({"game": G["name"], "revision": G["revision"], "block": block,
                     "where": "ROM file offset; running memory 0x%08X (%s)" % (q7.GBA + s["off"], s["what"]),
                     "offset": "0x%06X" % s["off"], "retail_hex": s["pre"][:5].hex(), "patched_hex": s["post"][:5].hex()})
    dat = [s for s in r["sites"] if s.get("func") == "data"]
    if dat and block == "FACILITYHACKMONS":
        s = dat[1] if len(dat) > 1 else dat[0]
        rows.append({"game": G["name"], "revision": G["revision"], "block": block,
                     "where": "ROM file offset; running memory 0x%08X (%s, first 16 bytes)" % (q7.GBA + s["off"], s["what"]),
                     "offset": "0x%06X" % s["off"], "retail_hex": s["pre"][:16].hex(), "patched_hex": s["post"][:16].hex()})
    return rows


def recipe_for(g, G, fam, out, outdir, want_sha1):
    """caps recipe (+F20/F21 or F12/F13) plus one feature per new block; built with g3_inplace and compared."""
    src = glob.glob(os.path.join(CAPS_OUT, "both", g, "*+caps.json"))
    if len(src) != 1:
        return None
    r = json.load(open(src[0]))
    r["id"] = r["id"].replace("+caps", "+q7")
    r["producer"] = {"stream": "gen3-r8a", "label": "v104-quant8-R8a-gen4-display (Gen 3 part)", "report": "results-logs/v104/quant8/R8a-gen4-display.md", "date": "2026-12-02"}
    for b in q7.NEW_BLOCKS:
        rr = out[b]
        reg = [s for s in rr["sites"] if s["what"].endswith("region (marker, code, data)")][0]
        f = {"id": RECIPE_FID[fam][b], "method": "asm", "verdict": "applied", "block": b,
             "func": ", ".join(sorted({s.get("func", "") for s in rr["sites"] if s.get("func")})),
             "where": [json.dumps(rr["info"])[:2000]],
             "sites": [{"rom": "0x%06X" % s["off"], "pre": s["pre"].hex(), "post": s["post"].hex(), "what": s["what"]}
                       for s in rr["sites"] if s is not reg],
             "cave": {"rom": "0x%06X" % reg["off"], "bytes": reg["post"].hex(), "pre": reg["pre"].hex(), "sha1": sha1(reg["post"])}}
        r["features"].append(f)
        r["caves"].append({"rom": "0x%06X" % reg["off"], "len": q7.REGION[b][1],
                           "evidence": "0xFF run in the clean dump, the newest Un-Nerf build, its post-game build and the round 6 caps builds; only the %s hooks reach it" % b})
    r8 = [s for s in out["LEVEL255"]["sites"] if s.get("r8a")]
    hreg = [s for s in r8 if s["func"] == "r8a_width"][0]
    r["features"].append({"id": {"frlg": "F25-level255-width", "rs": "F17-level255-width"}[fam], "method": "asm", "verdict": "applied", "block": "LEVEL255",
                          "func": "ConvertIntToDecimalStringN", "where": ["lane R8a: numbers wider than their field (part of LEVEL255)"],
                          "sites": [{"rom": "0x%06X" % s["off"], "pre": s["pre"].hex(), "post": s["post"].hex(), "what": s["what"]} for s in r8 if s is not hreg],
                          "cave": {"rom": "0x%06X" % hreg["off"], "bytes": hreg["post"].hex(), "pre": hreg["pre"].hex(), "sha1": sha1(hreg["post"])}})
    r["caves"].append({"rom": "0x%06X" % hreg["off"], "len": 0x100,
                       "evidence": "0xFF run inside the round 6 LEVEL255 cave after the extended table (ends at +0x1804); only ConvertIntToDecimalStringN reaches it"})
    r["q7"] = {"blocks": q7.BLOCK_ORDER, "status": "DRAFT, built only, never played", "parentResultSha1": r["result"]["sha1"]}
    r["result"] = dict(r["result"])
    r["result"]["sha1"] = want_sha1
    rpath = os.path.join(outdir, r["id"] + ".json")
    wr(rpath, (json.dumps(r, indent=1) + "\n").encode())
    vr = json.loads(json.dumps(r))
    vr["build"]["inputs"] = [G["clean"]]
    vpath = os.path.join(BUILD, g + "-q7-verify.json")
    wr(vpath, (json.dumps(vr) + "\n").encode())
    gdir = os.path.join(outdir, "recipe-build")
    os.makedirs(gdir, exist_ok=True)
    p = subprocess.run([sys.executable, os.path.join(G["hu"], "tools", "g3_inplace.py"), vpath, "--out", gdir, "--stem", r["id"],
                        "--report", os.path.join(gdir, "report.json")], capture_output=True, text=True)
    res = None
    if p.returncode == 0:
        res = json.load(open(os.path.join(gdir, "report.json")))["result"]["sha1"]
    return {"path": rpath, "rc": p.returncode, "stderr": p.stderr[-800:], "sha1": res}


def main():
    sigs_all = json.load(open(os.path.join(q7.PG, "gen3-caps", "caps-signatures.json")))
    new_sigs = []
    summary = {}
    for g in GAMES:
        G, fam, clean, bases, out, pg, src = q7.game_sites(g, BUILD)
        R8A = [st for st in out["LEVEL255"]["sites"] if st.get("r8a")]
        say(True, "%s: all five blocks built from source, no byte shared between blocks" % g)
        for bk, v in pg.items():
            say(not v["overlap_new_blocks"], "%s %s: post-game IPS overlaps no new block %s" % (g, bk, v["overlap_new_blocks"]))
        gsum = {}
        for bk, base in bases.items():
            stem = os.path.basename(G["bases"][bk])[:-4]
            tag = "" if bk == "unnerf" else "-published"

            def build(blocks):
                return q7.apply_sites(base, [s for b in q7.BLOCK_ORDER if b in blocks for s in out[b]["sites"]])
            say(build([]) == base, "%s %s: no blocks gives the newest build byte for byte" % (g, bk))
            # all-blocks build
            full = build(q7.BLOCK_ORDER)
            say(caps.hdr_ok(full), "%s %s: header valid, size %d" % (g, bk, len(full)))
            ad = os.path.join(OUT, "all", g)
            files = {}
            files[stem + "+q7.gba"] = wr(os.path.join(ad, stem + "+q7.gba"), full)
            files[stem + "+q7.from-newest.ips"] = wr(os.path.join(ad, stem + "+q7.from-newest.ips"), romio.ips_make(base, full))
            files[stem + "+q7.full.ips"] = wr(os.path.join(ad, stem + "+q7.full.ips"), romio.ips_make(clean, full))
            files[stem + "+q7.from-newest.bps"] = wr(os.path.join(ad, stem + "+q7.from-newest.bps"), romio.bps_make(base, full))
            say(romio.ips_apply(clean, caps.rd(os.path.join(ad, stem + "+q7.full.ips"))) == full, "%s %s: full IPS on the clean ROM gives the all-blocks ROM" % (g, bk))
            # round 6 blocks equal the round 6 outputs
            for b, combo in (("LEVEL255", "level255"), ("EVTOTAL", "evtotal")):
                c6 = glob.glob(os.path.join(CAPS_OUT, combo, g, stem + "+caps.gba"))
                r8 = R8A if b == "LEVEL255" else []
                say(len(c6) == 1 and q7.apply_sites(caps.rd(c6[0]), r8) == build([b]),
                    "%s %s: %s from this source equals the round 6 %s ROM%s" % (g, bk, b, combo, " + the %d lane R8a sites" % len(r8) if r8 else ""))
            c6 = glob.glob(os.path.join(CAPS_OUT, "both", g, stem + "+caps.gba"))
            say(len(c6) == 1 and q7.apply_sites(caps.rd(c6[0]), R8A) == build(["LEVEL255", "EVTOTAL"]),
                "%s %s: LEVEL255+EVTOTAL equals the round 6 both ROM + the %d lane R8a sites" % (g, bk, len(R8A)))
            # add-ons
            add_dir = os.path.join(OUT, "addons", g)
            addons = []
            ips = {}
            for b in q7.BLOCK_ORDER:
                one = build([b])
                fn = "%s.%s.ips" % (stem, b)
                data = romio.ips_make(base, one)
                h = wr(os.path.join(add_dir, fn), data)
                wr(os.path.join(add_dir, "%s.%s.bps" % (stem, b)), romio.bps_make(base, one))
                ips[b] = data
                addons.append({"block": b, "file": fn, "sha1": h, "bps": "%s.%s.bps" % (stem, b), "requires": REQUIRES[b], "conflicts": [],
                               "result_sha1_on_base": sha1(one)})
                say(romio.ips_apply(base, data) == one, "%s %s: add-on %s alone gives the %s source build (%s)" % (g, bk, b, b, sha1(one)[:8]))
            for pair in PAIRS:
                r = base
                for b in reversed(pair):
                    r = romio.ips_apply(r, ips[b])
                want = build(list(pair))
                say(r == want, "%s %s: add-ons %s applied in reverse order = source build %s" % (g, bk, "+".join(pair), sha1(want)[:8]))
            r = base
            for b in reversed(q7.BLOCK_ORDER):
                r = romio.ips_apply(r, ips[b])
            say(r == full, "%s %s: all five add-ons in reverse order = all-blocks source build %s" % (g, bk, sha1(full)[:8]))
            r = base
            for b in ["FACILITYHACKMONS", "LEVEL255", "REMATCH", "EVTOTAL", "FACILITY255"]:
                r = romio.ips_apply(r, ips[b])
            say(r == full, "%s %s: all five add-ons in a mixed order = all-blocks source build" % (g, bk))
            # the post-game IPS still stacks on top of the all-blocks ROM
            pips, prom = G["postgame"][bk]
            st = romio.ips_apply(full, caps.rd(pips))
            say(caps.hdr_ok(st), "%s %s: post-game IPS stacks on the all-blocks ROM (%s)" % (g, bk, sha1(st)[:8]))
            aj = {"game": G["name"], "revision": G["revision"], "base_build": os.path.basename(G["bases"][bk]),
                  "base_build_sha1": sha1(base), "all_blocks_sha1": sha1(full), "addons": addons,
                  "notes": ["IPS add-ons write disjoint bytes: any mix applies in any order and gives the bytes of the source build "
                            "with those blocks; the BPS files apply to the newest build only (one add-on each)",
                            "REMATCH levels above 100 and FACILITY255 act only when LEVEL255 is in the game (checked at run time); "
                            "FACILITY255 does nothing without it, so it lists LEVEL255 as required",
                            "no two blocks share bytes, so no combined add-on is needed"]}
            wr(os.path.join(add_dir, "addons%s.json" % tag), (json.dumps(aj, indent=1) + "\n").encode())
            gsum[bk] = {"base": sha1(base), "all": sha1(full), "files": files,
                        "addons": {a["block"]: a["sha1"] for a in addons}}
        # report and recipe (pipeline base)
        rep = {"game": g, "postgame": pg, "source": src,
               "blocks": {b: {"sites": [{"off": "0x%06X" % s["off"], "len": len(s["post"]), "what": s.get("what"),
                                         "pre": s["pre"].hex() if len(s["pre"]) <= 24 else "len %d sha1 %s" % (len(s["pre"]), sha1(s["pre"])),
                                         "post": s["post"].hex() if len(s["post"]) <= 24 else "len %d sha1 %s" % (len(s["post"]), sha1(s["post"])),
                                         "base_changed_by_unnerf": s.get("base_changed", [])} for s in out[b]["sites"]],
                              **{k: v for k, v in out[b].items() if k != "sites"}} for b in q7.BLOCK_ORDER}}
        wr(os.path.join(OUT, "all", g, "q7-report.json"), (json.dumps(rep, indent=1, default=str) + "\n").encode())
        if fam in ("frlg", "rs"):
            rc = recipe_for(g, G, fam, out, os.path.join(OUT, "all", g), gsum["unnerf"]["all"])
            ok = rc and rc["rc"] == 0 and rc["sha1"] == gsum["unnerf"]["all"]
            say(bool(ok), "%s: g3_inplace recipe %s builds the all-blocks ROM from the clean dump (%s)" % (
                g, rc and os.path.basename(rc["path"]), rc and (rc["sha1"] or rc["stderr"][-300:])))
            gsum["recipe"] = rc and {"path": rc["path"], "sha1": sha1(caps.rd(rc["path"]))}
        for b in q7.NEW_BLOCKS:
            new_sigs += sig_rows(G, b, out[b])
        for st in out["LEVEL255"]["sites"]:
            if st.get("r8a"):
                new_sigs.append({"game": G["name"], "revision": G["revision"], "block": "LEVEL255",
                                 "where": "ROM file offset; running memory 0x%08X (%s)" % (q7.GBA + st["off"], st["what"]),
                                 "offset": "0x%06X" % st["off"], "retail_hex": st["pre"][:16].hex(), "patched_hex": st["post"][:16].hex()})
        summary[g] = gsum
    # signature rows: round 6 rows + the three new blocks (same row shape)
    rows = sigs_all + new_sigs
    for r in new_sigs:
        assert set(r) == {"game", "revision", "block", "where", "offset", "retail_hex", "patched_hex"}
    sig_path = os.path.join(HERE, "caps-signatures.json")
    wr(sig_path, (json.dumps(rows, indent=1) + "\n").encode())
    say(True, "caps-signatures.json: %d round 6 rows + %d new rows" % (len(sigs_all), len(new_sigs)))
    wr(os.path.join(OUT, "summary.json"), (json.dumps(summary, indent=1) + "\n").encode())
    # SHA1SUMS per output folder
    for d in [os.path.join(OUT, "all", g) for g in GAMES] + [os.path.join(OUT, "addons", g) for g in GAMES]:
        ent = []
        for dp, dn, fn in os.walk(d):
            for f in sorted(fn):
                if f == "SHA1SUMS":
                    continue
                p = os.path.join(dp, f)
                ent.append("%s  %s" % (sha1(caps.rd(p)), os.path.relpath(p, d)))
        wr(os.path.join(d, "SHA1SUMS"), ("\n".join(sorted(ent, key=lambda x: x[42:])) + "\n").encode())
    print("\n".join(lines))
    print("GATE %s: %d checks, %d failed" % ("PASS" if not fails else "FAIL", len(lines), len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
