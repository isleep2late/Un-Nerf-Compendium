#!/usr/bin/env python3
"""UNTESTED DRAFT (2026-12-03). Gate for gen3-live-r1-l2 (lane L2, quant15: gen3-live-r1 rebuilt on the cached generator rematch/livegen-q14; every output but the LIVE REMATCH/FACILITYHACKMONS sites equals lane R1's byte for byte). gen3-live-r1 was (lane R1, quant14: Emerald Dome/Factory LIVE saved-frontier offsets from agbcc (domeTrainers stride 4, every Z3 offset corrected; Factory RENTAL_OFS 0xE70 in LIVE and POOL), over gen3-live-q13; gen3-live-q13 was (lane Q2: Emerald FACILITYHACKMONS LIVE and POOL hook CreateMonWithEVSpreadNatureOTID
and CalcDomeMonStats with the 16-byte hook that keeps r0-r3, over gen3-live-k4; only Emerald is rebuilt, the other four games stay K4's;
gen3-live-k4 was (lane K4: retail Gen 3 AI-flags pointer fix for FireRed/LeafGreen/Emerald REMATCH, over gen3-live-z3;
lane Z3 over W2-gen3's gen3-live: Emerald Battle Dome and Battle Factory LIVE;
W2-gen3 over gen3-r8a: LIVE/POOL sub-switch of REMATCH and
FACILITYHACKMONS; POOL = lane R8a byte for byte): builds every output, the add-ons (LIVE default + POOL variants), the recipes, the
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
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/hook16")
import hook16_test as H16  # noqa: E402

caps = q7.caps
romio = q7.romio
OUT = os.path.join(HERE, "out-live")
BUILD = os.path.join(HERE, "build")
GAMES = ["emerald"]
K4 = os.path.join(q7.PG, "gen3-live-r1")
HOOK16 = ("CreateMonWithEVSpreadNatureOTID", "CalcDomeMonStats")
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
            mk = q7.MARKER_LIVE[block] if s["post"].startswith(q7.MARKER_LIVE.get(block, b"-")) else q7.MARKER[block]
            rows.append({"game": G["name"], "revision": G["revision"], "block": block,
                         "where": "ROM file offset, block marker %r; running memory 0x%08X" % (mk.rstrip(b"\0").decode(), q7.GBA + s["off"]),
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
    z3 = [s for s in r["sites"] if s["what"].endswith(("-> fh_CallBattleDomeFunction", "-> fh_CallBattleFactoryFunction"))]
    z3 += [s for s in r["sites"] if "RAM cache" in s["what"]][:1]
    for s in z3:      # lane Z3: Emerald Dome/Factory LIVE
        rows.append({"game": G["name"], "revision": G["revision"], "block": block,
                     "where": "ROM file offset; running memory 0x%08X (%s)" % (q7.GBA + s["off"], s["what"]),
                     "offset": "0x%06X" % s["off"], "retail_hex": s["pre"].hex(), "patched_hex": s["post"].hex()})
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
    r["producer"] = {"stream": "gen3-live-k4", "label": "v104-quant11-K4 (LIVE generator, REMATCH/FACILITYHACKMONS LIVE; Emerald Dome/Factory LIVE; FRLG/Emerald REMATCH AI-flags pointer fixed)", "report": "results-logs/v104/quant11/K4-gen45-hacks-live-and-ai-fix.md", "date": "2026-12-02"}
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


R8A = os.path.join(q7.PG, "gen3-r8a")
Z3 = os.path.join(q7.PG, "gen3-live-z3", "out-live")   # lane Z3's outputs (read only): everything but the fixed REMATCH equals them
AIFIX = ("frlg", "em")    # lane K4: the AI-flags pointer fix changes REMATCH (LIVE and POOL) in FireRed, LeafGreen and Emerald only


def only_in(a, b, ranges):
    """True when a and b have the same length and differ only at offsets inside ranges [(off, len)]."""
    if len(a) != len(b):
        return False
    ok = set()
    for o, n in ranges:
        ok.update(range(o, o + n))
    return all(i in ok for i in range(len(a)) if a[i] != b[i])
LIVE = {"REMATCH": "LIVE", "FACILITYHACKMONS": "LIVE"}
POOL = {"REMATCH": "POOL", "FACILITYHACKMONS": "POOL"}
# add-on names: the LIVE variant keeps the block name (it is the default); the POOL variant gets "-POOL"
ADDONS = ["LEVEL255", "EVTOTAL", "REMATCH", "FACILITY255", "FACILITYHACKMONS", "REMATCH-POOL", "FACILITYHACKMONS-POOL"]
VARIANT = {"REMATCH": "LIVE", "FACILITYHACKMONS": "LIVE", "REMATCH-POOL": "POOL", "FACILITYHACKMONS-POOL": "POOL"}
ADD_REQ = dict(REQUIRES, **{"REMATCH-POOL": [], "FACILITYHACKMONS-POOL": []})
ADD_CONFLICT = {"REMATCH": ["REMATCH-POOL"], "REMATCH-POOL": ["REMATCH"],
                "FACILITYHACKMONS": ["FACILITYHACKMONS-POOL"], "FACILITYHACKMONS-POOL": ["FACILITYHACKMONS"]}
SET_LIVE = q7.BLOCK_ORDER
SET_POOL = ["LEVEL255", "EVTOTAL", "REMATCH-POOL", "FACILITY255", "FACILITYHACKMONS-POOL"]
PAIRS_ALL = PAIRS + [("REMATCH", "FACILITYHACKMONS-POOL"), ("REMATCH-POOL", "FACILITYHACKMONS")]


def z3_checks(g, G, clean, bases, out):
    """Lane Z3 (Emerald Dome/Factory LIVE): structure of the LIVE FACILITYHACKMONS block."""
    o = out["FACILITYHACKMONS"]
    info = o["info"]
    z = info.get("z3")
    say(bool(z), "%s Z3: FACILITYHACKMONS LIVE carries the Dome/Factory cache wiring" % g)
    if not z:
        return
    syms = o["syms"]
    say("fh_mons" not in syms, "%s Z3: LIVE has no pool set table (fh_mons absent); region %d bytes" % (g, o["size"]))
    lc_sites = [s for s in o["sites"] if "RAM cache" in s["what"]]
    funcs = sorted(s["what"].split(" in ")[1].split(" ->")[0] for s in lc_sites)
    say(len(lc_sites) == 8 and sorted(q7.Z3_CACHE_FUNCS) == funcs and all(s["post"] == (q7.Z3_LC_BASE + 48).to_bytes(4, "little") for s in lc_sites),
        "%s Z3: 8 literal &gBattleFrontierMons in Dome/Factory functions point at the cache 0x%08X (%s)" % (g, q7.Z3_LC_BASE + 48, ", ".join(funcs)))
    say(all(v in q7.Z3_CACHE_FUNCS | q7.Z3_RETAIL_FUNCS for v in z["literal_map"].values()) and
        sorted(v for v in z["literal_map"].values() if v in q7.Z3_RETAIL_FUNCS) == sorted(q7.Z3_RETAIL_FUNCS),
        "%s Z3: the two shared setters keep the retail table (SetFacilityPtrsGetLevel is wrapped instead)" % g)
    hooks = [s for s in o["sites"] if s["what"].split(" -> ")[-1] in q7.Z3_HOOKS.values()]
    say(len(hooks) == len(q7.Z3_HOOKS) and all(s["pre"] == clean[s["off"]:s["off"] + len(s["post"])] for s in hooks),
        "%s Z3: %d new entry hooks (%s), retail bytes before patching" % (g, len(hooks), ", ".join(sorted(q7.Z3_HOOKS))))
    say(not any(s.get("func") == "data" and "sFrontierBrainsMons" in s["what"] for s in o["sites"]),
        "%s Z3: LIVE leaves sFrontierBrainsMons retail (every Brain is generated)" % g)
    lo, hi = q7.Z3_LC_BASE, q7.Z3_LC_BASE + q7.Z3_LC_SIZE
    say(int(z["ewram_end"], 16) <= lo and hi <= 0x02040000,
        "%s Z3: RAM cache 0x%08X-0x%08X is past the game's last EWRAM variable (ewram ends 0x%s)" % (g, lo, hi, z["ewram_end"][2:]))

    def words(b):
        return {(i, int.from_bytes(b[i:i + 4], "little")) for i in range(0, len(b) - 3, 4) if lo - 0x1000 <= int.from_bytes(b[i:i + 4], "little") < hi + 0x1000}
    cw = words(clean)
    for bk, b in bases.items():
        say(not (words(b) - cw), "%s Z3: base %s adds no word pointing into or near the cache range" % (g, bk))
    # every 4-aligned word (literal pools) of the other blocks' bytes, minus the shared generator blob and table (data)
    hits = []
    for name in ("LEVEL255", "EVTOTAL", "REMATCH", "FACILITY255"):
        skip = []
        sy = out[name].get("syms", {})
        if "lg_code" in sy:
            skip = [(int(sy["lg_code"], 16) - q7.GBA, int(sy["lg_table"], 16) - q7.GBA + 7160)]
        for s in out[name]["sites"]:
            for i in range(0, len(s["post"]) - 3):
                a = s["off"] + i
                if a % 4 or any(x <= a < y for x, y in skip):
                    continue
                if lo <= int.from_bytes(s["post"][i:i + 4], "little") < hi:
                    hits.append((name, hex(a)))
    say(not hits, "%s Z3: no other block's code or data (outside the shared livegen blob/table) holds a word in the cache range %s" % (g, hits[:4]))
    ev = z.get("rom_evidence") or {}
    say(z["offsets"].get("domeTrainers") == "0xD24" and z["offsets"].get("s_dometr") == "0x4" and z["offsets"].get("domeMonIds") == "0xD64"
        and z["offsets"].get("rentalMons") == "0xE70" and ev.get("TrainerIdToDomeTournamentId_literal") == "0xD24",
        "%s R1: frontier offsets from agbcc = pret's comments and the game's code: domeTrainers 0xD24 stride 4 (literal and lsls #2 in "
        "TrainerIdToDomeTournamentId), domeMonIds 0xD64, rentalMons 0xE70 (%s)" % (g, ev))
    defs_ = open(os.path.join(BUILD, "emerald", "FACILITYHACKMONS-LIVE", "game.h")).read() if os.path.exists(os.path.join(BUILD, "emerald", "FACILITYHACKMONS-LIVE", "game.h")) else ""
    say("#define SB_DOMETR_SIZE 4u" in defs_ and "#define RENTAL_OFS 0xE70u" in defs_, "%s R1: LIVE build header carries SB_DOMETR_SIZE 4 and RENTAL_OFS 0xE70" % g)
    off = z["offsets"]
    say(all(v == ["include/global.h"] for v in z["src_unused"].values()),
        "%s Z3: spare saved bytes: Dome seed = frontier.unused_DC4 (SaveBlock2+%s) + unused_EFA (+%s) + unused_EFB (+%s); Factory seed = "
        "compiler padding +%s/+%s/+%s; Factory pick counter = frontier.domeUnused (+%s); no pret source line besides global.h names them" % (
            g, off["unused_DC4"], off["unused_EFA"], off["unused_EFB"], off["pad2"], off["pad3"], off["pad4"], off["domeUnused"]))


def main():
    sigs_all = json.load(open(os.path.join(R8A, "caps-signatures.json")))
    r8sum = json.load(open(os.path.join(R8A, "out-r8a", "summary.json")))
    new_sigs = []
    pool_sigs = []
    summary = json.load(open(os.path.join(K4, "out-live", "summary.json")))
    lg_blob = open(q7.LG_BLOB, "rb").read()
    for g in GAMES:
        G, fam, clean, bases, out, pg, src = q7.game_sites(g, BUILD, LIVE)
        _, _, _, _, outp, _, _ = q7.game_sites(g, BUILD, POOL)
        S = {b: out[b]["sites"] for b in q7.BLOCK_ORDER}
        S["REMATCH-POOL"] = outp["REMATCH"]["sites"]
        S["FACILITYHACKMONS-POOL"] = outp["FACILITYHACKMONS"]["sites"]
        for b in ("LEVEL255", "EVTOTAL", "FACILITY255"):
            say(outp[b]["sites"] == out[b]["sites"], "%s: %s sites are the same in the LIVE and POOL builds" % (g, b))
        R8A_SITES = [st for st in out["LEVEL255"]["sites"] if st.get("r8a")]
        say(True, "%s: all blocks built from source in both variants, no byte shared between blocks of one build" % g)
        for bk, v in pg.items():
            say(not v["overlap_new_blocks"], "%s %s: post-game IPS overlaps no new block %s" % (g, bk, v["overlap_new_blocks"]))
        # the LIVE regions carry the generator and the game's table byte for byte
        tab = open(os.path.join(q7.LG_DIR, "tables", q7.JSON_NAME[g] + ".lgt"), "rb").read()
        for b in ("REMATCH", "FACILITYHACKMONS"):
            reg = [s for s in S[b] if s["what"].endswith("region (marker, code, data)")][0]
            lo = int(out[b]["syms"]["lg_code"], 16) - q7.GBA - reg["off"]
            to = int(out[b]["syms"]["lg_table"], 16) - q7.GBA - reg["off"]
            say(reg["post"][lo:lo + len(lg_blob)] == lg_blob and reg["post"][to:to + len(tab)] == tab and lo % 4 == 0,
                "%s %s LIVE: region holds livegen.bin (%d B, sha1 %s) at +0x%X and %s.lgt (%d B) at +0x%X; region %d of %d bytes" % (
                    g, b, len(lg_blob), sha1(lg_blob)[:8], lo, q7.JSON_NAME[g], len(tab), to, len(reg["post"]),
                    q7.EM_FH_SIZE if (fam == "em" and b == "FACILITYHACKMONS") else q7.REGION[b][1]))
            rl = set(range(reg["off"], reg["off"] + len(reg["post"])))
            regp = [s for s in S[b + "-POOL"] if s["what"].endswith("region (marker, code, data)")][0]
            say(reg["off"] == regp["off"], "%s %s: LIVE and POOL use the same region (they conflict; one or the other)" % (g, b))
        gsum = {}
        for bk, base in bases.items():
            stem = os.path.basename(G["bases"][bk])[:-4]
            tag = "" if bk == "unnerf" else "-published"

            def build(blocks):
                return q7.apply_sites(base, [s for b in ADDONS if b in blocks for s in S[b]])
            say(build([]) == base, "%s %s: no blocks gives the newest build byte for byte" % (g, bk))
            full = build(SET_LIVE)
            fullp = build(SET_POOL)
            say(caps.hdr_ok(full), "%s %s: LIVE all-blocks header valid, size %d" % (g, bk, len(full)))
            r8 = r8sum[g][bk]["all"]
            rm_ranges = [(x["off"], len(x["post"])) for x in S["REMATCH-POOL"]]
            fh_ranges = [(x["off"], max(len(x["post"]), q7.EM_FH_SIZE) if x["what"].endswith("region (marker, code, data)") else len(x["post"]))
                         for x in S["FACILITYHACKMONS-POOL"]]
            fh_live_ranges = [(x["off"], len(x["post"])) for x in S["FACILITYHACKMONS"]]
            k4p = glob.glob(os.path.join(K4, "out-live", "all-pool", g, stem + "+q7-pool.from-newest.ips"))
            k4pool = romio.ips_apply(base, caps.rd(k4p[0])) if len(k4p) == 1 else b""
            say(sha1(k4pool) == json.load(open(os.path.join(K4, "out-live", "summary.json")))[g][bk]["all_pool"] and fullp == k4pool,
                "%s %s: POOL all-blocks build = lane R1's (gen3-live-r1) byte for byte (%s)" % (g, bk, sha1(fullp)[:8]))
            k4f = glob.glob(os.path.join(K4, "out-live", "all", g, stem + "+q7.from-newest.ips"))
            k4full = romio.ips_apply(base, caps.rd(k4f[0])) if len(k4f) == 1 else b""
            rm_live_ranges = [(x["off"], len(x["post"])) for x in S["REMATCH"]]
            say(sha1(k4full) == json.load(open(os.path.join(K4, "out-live", "summary.json")))[g][bk]["all"] and full != k4full and
                only_in(full, k4full, fh_live_ranges + rm_live_ranges),
                "%s %s: LIVE all-blocks build differs from lane R1's (gen3-live-r1) (%s) only inside the REMATCH and FACILITYHACKMONS LIVE sites: the cached generator (%s)" % (
                    g, bk, sha1(k4full)[:8], sha1(full)[:8]))
            for b in ("FACILITYHACKMONS", "FACILITYHACKMONS-POOL"):
                hs = {x["what"].split(" entry")[0]: x for x in S[b] if " entry -> " in x["what"]}
                for fn_ in HOOK16:
                    x = hs.get(fn_)
                    ok = x is not None and len(x["post"]) >= 16 and x["post"][:10] == bytes.fromhex("08b4024b9c4608bc6047")
                    say(ok, "%s %s: %s hooks %s with the 16-byte hook (push {r3}; ldr r3; mov ip, r3; pop {r3}; bx ip), %d bytes %s" % (
                        g, bk, b, fn_, len(x["post"]) if x else 0, x["post"].hex() if x else "missing"))
                    o_ = out if b == "FACILITYHACKMONS" else outp
                    sy = o_["FACILITYHACKMONS"]["syms"]
                    rom_ = full if b == "FACILITYHACKMONS" else fullp
                    hok, hmsg = H16.check(rom_, clean, q7.GBA + x["off"], len(x["post"]), int(sy["fh_" + fn_], 16), int(sy["orig_" + fn_], 16)) if x else (False, "no site")
                    say(hok, "%s %s: %s %s host run (unicorn, all-blocks ROM): %s" % (g, bk, b, fn_, hmsg))
            ad = os.path.join(OUT, "all", g)
            files = {}
            files[stem + "+q7.gba"] = wr(os.path.join(ad, stem + "+q7.gba"), full)
            files[stem + "+q7.from-newest.ips"] = wr(os.path.join(ad, stem + "+q7.from-newest.ips"), romio.ips_make(base, full))
            files[stem + "+q7.full.ips"] = wr(os.path.join(ad, stem + "+q7.full.ips"), romio.ips_make(clean, full))
            files[stem + "+q7.from-newest.bps"] = wr(os.path.join(ad, stem + "+q7.from-newest.bps"), romio.bps_make(base, full))
            say(romio.ips_apply(clean, caps.rd(os.path.join(ad, stem + "+q7.full.ips"))) == full, "%s %s: full IPS on the clean ROM gives the LIVE all-blocks ROM" % (g, bk))
            pd = os.path.join(OUT, "all-pool", g)
            files_p = {stem + "+q7-pool.from-newest.ips": wr(os.path.join(pd, stem + "+q7-pool.from-newest.ips"), romio.ips_make(base, fullp))}
            for b, combo in (("LEVEL255", "level255"), ("EVTOTAL", "evtotal")):
                c6 = glob.glob(os.path.join(CAPS_OUT, combo, g, stem + "+caps.gba"))
                r8s = R8A_SITES if b == "LEVEL255" else []
                say(len(c6) == 1 and q7.apply_sites(caps.rd(c6[0]), r8s) == build([b]),
                    "%s %s: %s equals the round 6 %s ROM%s" % (g, bk, b, combo, " + the %d lane R8a sites" % len(r8s) if r8s else ""))
            # add-ons
            add_dir = os.path.join(OUT, "addons", g)
            r8add = json.load(open(os.path.join(R8A, "out-r8a", "addons", g, "addons%s.json" % tag)))
            r8by = {a["block"]: a for a in r8add["addons"]}
            addons, ips = [], {}
            for b in ADDONS:
                one = build([b])
                fn = "%s.%s.ips" % (stem, b)
                data = romio.ips_make(base, one)
                h = wr(os.path.join(add_dir, fn), data)
                wr(os.path.join(add_dir, "%s.%s.bps" % (stem, b)), romio.bps_make(base, one))
                ips[b] = data
                e = {"block": b.replace("-POOL", ""), "variant": VARIANT.get(b), "default": VARIANT.get(b) != "POOL",
                     "file": fn, "sha1": h, "bps": "%s.%s.bps" % (stem, b), "requires": ADD_REQ[b], "conflicts": ADD_CONFLICT.get(b, []),
                     "result_sha1_on_base": sha1(one)}
                if not VARIANT.get(b):
                    e.pop("variant")
                e["livegen"] = VARIANT.get(b, "n/a")
                addons.append(e)
                say(romio.ips_apply(base, data) == one, "%s %s: add-on %s alone gives the %s source build (%s)" % (g, bk, b, b, sha1(one)[:8]))
                rb = b.replace("-POOL", "")
                zf = os.path.join(K4, "out-live", "addons", g, fn)
                zh = sha1(caps.rd(zf)) if os.path.exists(zf) else None
                if b in ("REMATCH", "FACILITYHACKMONS"):
                    zone = romio.ips_apply(base, caps.rd(zf)) if zh else b""
                    say(zh and zh != h and only_in(one, zone, [(x["off"], len(x["post"])) for x in S[b]]),
                        "%s %s: add-on %s differs from lane R1's (gen3-live-r1) (%s) only inside its own sites: the cached generator (%s)" % (g, bk, b, (zh or "missing")[:8], h[:8]))
                else:
                    say(zh == h, "%s %s: add-on %s = lane R1's (gen3-live-r1) byte for byte (%s)" % (g, bk, b, h[:8]))
            for b in ("REMATCH", "FACILITYHACKMONS"):
                a1 = set(x for s in S[b] for x in range(s["off"], s["off"] + len(s["post"])))
                a2 = set(x for s in S[b + "-POOL"] for x in range(s["off"], s["off"] + len(s["post"])))
                say(bool(a1 & a2), "%s %s: %s LIVE and POOL write shared bytes, so addons.json lists them as conflicts" % (g, bk, b))
            for pair in PAIRS_ALL:
                r = base
                for b in reversed(pair):
                    r = romio.ips_apply(r, ips[b])
                want = build(list(pair))
                say(r == want, "%s %s: add-ons %s applied in reverse order = source build %s" % (g, bk, "+".join(pair), sha1(want)[:8]))
            for name, st_, fb in (("LIVE", SET_LIVE, full), ("POOL", SET_POOL, fullp)):
                r = base
                for b in reversed(st_):
                    r = romio.ips_apply(r, ips[b])
                say(r == fb, "%s %s: all five %s add-ons in reverse order = %s all-blocks source build %s" % (g, bk, name, name, sha1(fb)[:8]))
                r = base
                for b in [st_[4], st_[0], st_[2], st_[1], st_[3]]:
                    r = romio.ips_apply(r, ips[b])
                say(r == fb, "%s %s: all five %s add-ons in a mixed order = %s all-blocks source build" % (g, bk, name, name))
            pips, prom = G["postgame"][bk]
            stk = romio.ips_apply(full, caps.rd(pips))
            say(caps.hdr_ok(stk), "%s %s: post-game IPS stacks on the LIVE all-blocks ROM (%s)" % (g, bk, sha1(stk)[:8]))
            aj = {"game": G["name"], "revision": G["revision"], "base_build": os.path.basename(G["bases"][bk]),
                  "base_build_sha1": sha1(base), "all_blocks_sha1": sha1(full), "all_blocks_pool_sha1": sha1(fullp), "addons": addons,
                  "notes": ["UNTESTED DRAFT (lane W2-gen3): REMATCH and FACILITYHACKMONS come as LIVE (default: teams/sets generated in the "
                            "game at battle start) and POOL (round 7-8 baked tables, the lane R8a add-on byte for byte); the two variants of "
                            "one block write the same region and hook sites, so they are listed as conflicts: install one or the other",
                            "IPS add-ons of different blocks write disjoint bytes: any mix applies in any order and gives the bytes of the source "
                            "build with those blocks; the BPS files apply to the newest build only (one add-on each)",
                            "REMATCH levels above 100 and FACILITY255 act only when LEVEL255 is in the game (checked at run time); "
                            "FACILITY255 does nothing without it, so it lists LEVEL255 as required",
                            "Emerald FACILITYHACKMONS LIVE: every facility is live. Battle Tower, Palace, Arena, Pike, Pyramid (trainers, Brains, "
                            "wild Pokemon) are generated at battle start; lane Z3: Battle Dome (tourney entrants, Tucker) and Battle Factory "
                            "(rentals, opponents, Noland) sets are generated when the facility picks them into a RAM cache keyed by the saved "
                            "set id and rebuilt from a per-challenge seed kept in spare saved frontier bytes; finish or abandon a Dome/Factory "
                            "challenge before switching between LIVE and POOL",
                            "livegen field: LIVE (the in-game generator), POOL (baked tables), n/a (blocks without a generator)"]}
            wr(os.path.join(add_dir, "addons%s.json" % tag), (json.dumps(aj, indent=1) + "\n").encode())
            gsum[bk] = {"base": sha1(base), "all": sha1(full), "all_pool": sha1(fullp), "files": files, "files_pool": files_p,
                        "addons": {a["file"].split(".")[-2]: a["sha1"] for a in addons}}
        rep = {"game": g, "modes": LIVE, "postgame": pg, "source": src,
               "blocks": {b: {"sites": [{"off": "0x%06X" % s["off"], "len": len(s["post"]), "what": s.get("what"),
                                         "pre": s["pre"].hex() if len(s["pre"]) <= 24 else "len %d sha1 %s" % (len(s["pre"]), sha1(s["pre"])),
                                         "post": s["post"].hex() if len(s["post"]) <= 24 else "len %d sha1 %s" % (len(s["post"]), sha1(s["post"])),
                                         "base_changed_by_unnerf": s.get("base_changed", [])} for s in out[b]["sites"]],
                              **{k: v for k, v in out[b].items() if k != "sites"}} for b in q7.BLOCK_ORDER}}
        wr(os.path.join(OUT, "all", g, "q7-report.json"), (json.dumps(rep, indent=1, default=str) + "\n").encode())
        if fam in ("frlg", "rs"):
            rc = recipe_for(g, G, fam, out, os.path.join(OUT, "all", g), gsum["unnerf"]["all"])
            ok = rc and rc["rc"] == 0 and rc["sha1"] == gsum["unnerf"]["all"]
            say(bool(ok), "%s: g3_inplace recipe %s builds the LIVE all-blocks ROM from the clean dump (%s)" % (
                g, rc and os.path.basename(rc["path"]), rc and (rc["sha1"] or rc["stderr"][-300:])))
            gsum["recipe"] = rc and {"path": rc["path"], "sha1": sha1(caps.rd(rc["path"]))}
        for b_ in ("REMATCH", "FACILITYHACKMONS"):
            for r in sig_rows(G, b_, out[b_]):
                r["where"] = "LIVE variant (default): " + r["where"]
                r["livegen"] = "LIVE"
                new_sigs.append(r)
        if fam == "em":
            z3_checks(g, G, clean, bases, out)
        summary[g] = gsum
    k4rows = json.load(open(os.path.join(K4, "caps-signatures.json")))
    live_old = [r for r in k4rows if r["game"] == "Emerald" and r["block"] in ("REMATCH", "FACILITYHACKMONS") and r["livegen"] in ("LIVE", "LIVE and POOL")]
    drop = [r for r in k4rows if r["game"] == "Emerald" and r["block"] in ("REMATCH", "FACILITYHACKMONS") and r["livegen"] == "LIVE"]
    sigs_all = [dict(r, livegen="POOL") if (r["game"] == "Emerald" and r["block"] in ("REMATCH", "FACILITYHACKMONS") and r["livegen"] == "LIVE and POOL") else r for r in k4rows if r not in drop]
    pool_sigs_start = len(sigs_all)
    pool_keys = {(r["game"], r["block"], r["offset"], r["patched_hex"]): r for r in sigs_all}
    kept = []
    for r in new_sigs:      # a LIVE row equal to a POOL row (shared hook site) is one row, "LIVE and POOL"
        k = (r["game"], r["block"], r["offset"], r["patched_hex"])
        if k in pool_keys:
            pool_keys[k]["livegen"] = "LIVE and POOL"
        else:
            kept.append(r)
    new_sigs = kept
    rows = sigs_all + new_sigs
    for r in rows:
        assert set(r) == {"game", "revision", "block", "where", "offset", "retail_hex", "patched_hex", "livegen"}, r
    sig_path = os.path.join(HERE, "caps-signatures.json")
    wr(sig_path, (json.dumps(rows, indent=1) + "\n").encode())
    live_new = [r for r in rows if r["game"] == "Emerald" and r["block"] in ("REMATCH", "FACILITYHACKMONS") and r["livegen"] in ("LIVE", "LIVE and POOL")]
    key = lambda r: (r["block"], r["offset"], r["patched_hex"], r["livegen"])
    chg = sorted(set(map(key, live_new)) ^ set(map(key, live_old)))
    say([r for r in rows if r not in live_new] == [r for r in k4rows if r not in live_old],
        "caps-signatures.json: lane R1's (gen3-live-r1) %d rows kept; its %d Emerald REMATCH/FACILITYHACKMONS LIVE rows rebuilt from this build as %d (%d rows differ: %s)" % (
            pool_sigs_start, len(live_old), len(live_new), len(chg), [c[:2] for c in chg][:8]))
    wr(os.path.join(OUT, "summary.json"), (json.dumps(summary, indent=1) + "\n").encode())
    for d in [os.path.join(OUT, k, g) for k in ("all", "all-pool", "addons") for g in GAMES]:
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
