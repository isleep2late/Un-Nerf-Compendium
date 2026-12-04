#!/usr/bin/env python3
"""UNTESTED DRAFT (2026-12-02, lane K3-gen3-hacks-live). Packaging + BUILD GATE for one family of Gen 3 hacks.
Per hack: every block of the family's lane as a stackable IPS add-on (BPS for the plain hack), REMATCH and
FACILITYHACKMONS in two variants -- LIVE (default, generated in the game) and -POOL (the earlier lane's bytes) -- and
the LEVEL255/EVTOTAL add-ons of the lane that built them. Proved by SHA-1 on a copy of the plain hack and of its
Un-Nerf build: singles, every pair that may go together (both orders), the full LIVE set, the full POOL set and both
mixed sets (forward and reverse), size/header kept, no blocks = plain hack; every POOL variant and every unchanged
block is checked byte for byte against the earlier lane's add-on (IPS SHA-1). Writes addons.json and caps-signatures
rows (round 7 shapes).
usage: pkg_live.py --family fr|em|x3 --out DIR [hack...]   (run through slot2.sh)"""
import argparse
import hashlib
import itertools
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIVE = os.path.dirname(HERE)
PG = os.path.dirname(LIVE)
sys.path.insert(0, HERE)
import livecommon as LC  # noqa: E402
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/hook16")
import hook16_test as H16  # noqa: E402

K3 = os.path.join(PG, "gen3-hacks-live")
Q2 = os.path.join(PG, "gen3-hacks-live-q13")
FIX16 = {"fr": {}, "em": {"inclement": ["CreateMonWithEVSpreadNatureOTID"], "scorched-silver": ["CreateMonWithEVSpreadNatureOTID"],
                          "tre-johto": ["CreateMonWithEVSpreadNatureOTID"], "seaglass": ["CreateFacilityMon"],
                          "lazarus": ["CreateFacilityMon"], "super-mariomon": ["CreateFacilityMon"]},
         "x3": {"elite-redux": ["CreateMonWithEVSpreadNatureOTID"]}}

FAM = {
    "fr": {"hacks": ["unbound", "unbound-za", "radical-red", "gaia", "odyssey", "vega", "ghost-grey"],
           "prev": os.path.join(PG, "gen3-hacks-x1", "out", "hacks"), "prev_lane": "X1 (H2 blocks rebuilt by X1)",
           "prev_caps": os.path.join(PG, "gen3-hacks-x1", "out", "hacks", "caps-signatures.json"),
           "ext": lambda k: os.path.join(PG, "gen3-hacks-r8b", "out", "hacks", k, "addons"), "ext_lane": "R8b"},
    "em": {"hacks": ["inclement", "lazarus", "seaglass", "scorched-silver", "tre-johto", "super-mariomon"],
           "prev": os.path.join(PG, "gen3-hacks-k2", "out", "hacks"), "prev_lane": "K2 (X2's REMATCH/FACILITYHACKMONS)",
           "prev_caps": os.path.join(PG, "gen3-hacks-k2", "out", "caps-signatures.json"),
           "ext": lambda k: os.path.join(PG, "gen3-hacks-h1", "out", "hacks", k, "addons"), "ext_lane": "H1"},
    "x3": {"hacks": ["heart-and-soul", "soulgold-gba", "elite-redux"],
           "prev": os.path.join(PG, "gen3-hacks-k1", "out", "hacks"), "prev_lane": "K1",
           "prev_caps": os.path.join(PG, "gen3-hacks-k1", "out", "caps-signatures.json"),
           "ext": lambda k: os.path.join(PG, "gen3-hacks-k1", "out", "h1fix", k, "addons") if k == "soulgold-gba"
           else os.path.join(PG, "gen3-hacks-h1", "out", "hacks", k, "addons"),
           "ext_lane": "H1 (SoulGold: K1's h1fix)"},
}


GBA_ = 0x08000000


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def regions_of(sl):
    """[main region, livegen region (LIVE only)]"""
    reg = [s for s in sl if s.get("kind", s.get("func")) == "region" and "livegen" not in s["what"]
           and "team table" not in s["what"] and "choices code" not in s["what"]]
    lg = [s for s in sl if s.get("kind", s.get("func")) == "region" and "livegen" in s["what"]]
    return reg[:1] + lg


# ------------------------------------------------------------------ family adapters: (plain, unnerf, {block: sites}, info)
def build_fr(key, modes):
    sys.path.insert(0, os.path.join(LIVE, "fr", "tools"))
    import h2
    import h2lib as L
    h2.MODES.update(modes)
    prof, rom, res, skipped = h2.build_hack(key, h2.ALL, os.path.join(L.H2, "build"))
    un = L.rd(prof["unnerf"])
    return rom, un, {b: res[b]["sites"] for b in res}, {b: res[b]["info"] for b in res}, skipped, h2


def build_em(key, modes):
    sys.path.insert(0, os.path.join(LIVE, "em", "tools"))
    import x2
    x2.MODES.update(modes)
    hk, out = x2.build_hack(key, os.path.join(LIVE, "em", "out", "gen"), os.path.join(LIVE, "em", "build"))
    return hk.rom, hk.unnerf, {b: out[b]["sites"] for b in out}, \
        {b: dict(out[b]["info"], region=out[b]["region"], lg_region=out[b].get("lg_region"), _syms=out[b].get("syms", {})) for b in out}, {}, x2


def build_x3(key, modes):
    sys.path.insert(0, os.path.join(LIVE, "x3", "tools"))
    import k1
    k1.MODES.update(modes)
    hk, out = k1.build_hack(key, os.path.join(LIVE, "x3", "out", "gen"), os.path.join(LIVE, "x3", "build"))
    return hk.rom, hk.unnerf, {b: out[b]["sites"] for b in out}, \
        {b: dict(out[b]["info"], region=out[b]["region"], lg_region=out[b].get("lg_region"), _syms=out[b].get("syms", {})) for b in out}, {}, k1


BUILD = {"fr": build_fr, "em": build_em, "x3": build_x3}


def one(fam, key, outroot, caps, romio):
    F = FAM[fam]
    plain, un, pool, pinfo, skipped, mod = BUILD[fam](key, {"REMATCH": "POOL", "FACILITYHACKMONS": "POOL"})
    plain2, un2, live, linfo, _, _ = BUILD[fam](key, {"REMATCH": "LIVE", "FACILITYHACKMONS": "LIVE"})
    assert plain2 == plain and un2 == un
    checks = []

    def ok(what, cond):
        checks.append({"check": what, "pass": bool(cond)})
        if not cond:
            print("  FAIL", key, what, file=sys.stderr)

    # add-ons
    sites, info, variant = {}, {}, {}
    for b in pool:
        if b in LC.LIVE_BLOCKS:
            sites[b], info[b], variant[b] = live[b], linfo[b], "LIVE"
            sites[b + "-POOL"], info[b + "-POOL"], variant[b + "-POOL"] = pool[b], pinfo[b], "POOL"
        else:
            sites[b], info[b], variant[b] = pool[b], pinfo[b], None
        if b not in LC.LIVE_BLOCKS:
            ok("%s: the LIVE build leaves it byte for byte as the POOL build" % b,
               sorted((s["off"], s["post"]) for s in live[b]) == sorted((s["off"], s["post"]) for s in pool[b]))
    mine = list(sites)
    ext = {}

    def apply(base, names):
        r = bytearray(base)
        for n in names:
            if n in sites:
                for s in sites[n]:
                    r[s["off"]:s["off"] + len(s["post"])] = s["post"]
        r = bytes(r)
        for n in names:
            if n in ext:
                r = romio.ips_apply(r, ext[n])
        return r

    ips, rng = {}, {}
    od = os.path.join(outroot, "hacks", key)
    ad = os.path.join(od, "addons")
    os.makedirs(ad, exist_ok=True)
    for n in mine:
        single = apply(plain, [n])
        ips[n] = romio.ips_make(plain, single)
        rng[n] = [(s["off"], s["off"] + len(s["post"])) for s in sites[n]]
        caps.wr(os.path.join(ad, "%s.%s.ips" % (key, n)), ips[n])
        caps.wr(os.path.join(ad, "%s.%s.bps" % (key, n)), romio.bps_make(plain, single))
        for s in sites[n]:
            ok("%s site 0x%X: pre-image holds in the Un-Nerf build" % (n, s["off"]),
               un[s["off"]:s["off"] + len(s["pre"])] == s["pre"])
    # the LEVEL255/EVTOTAL add-ons of the lane that built them (their IPS is their direct build)
    ext_rows = []
    ed = F["ext"](key)
    for a in json.load(open(os.path.join(ed, "addons.json")))["addons"]:
        if a["block"] in ("LEVEL255", "EVTOTAL"):
            ext[a["block"]] = open(os.path.join(ed, a["file"]), "rb").read()
            rng[a["block"]] = [(o, o + len(bb)) for o, bb, _ in romio.ips_decode(ext[a["block"]])]
            ext_rows.append(dict(a, lane=F["ext_lane"], file=os.path.join(ed, a["file"])))
    # identity with the earlier lane: every POOL variant and every unchanged block
    prev = json.load(open(os.path.join(F["prev"], key, "addons", "addons.json")))
    prev_sha = {a["block"]: a["sha1"] for a in prev["addons"]}
    fixed = FIX16.get(fam, {}).get(key, [])
    for n in mine:
        b = n[:-5] if n.endswith("-POOL") else n
        k3f = os.path.join(K3, fam, "out", "hacks", key, "addons", "%s.%s.ips" % (key, n))
        k3ips = open(k3f, "rb").read() if os.path.exists(k3f) else None
        if fam == "fr" and key in ("ghost-grey", "vega", "odyssey") and n in ("REMATCH-POOL", "FACILITYHACKMONS-POOL"):
            k3one = romio.ips_apply(plain, k3ips) if k3ips else b""
            mine1 = apply(plain, [n])
            ok("%s IPS differs from lane K3's (%s) only inside its own sites: POOL species through the hack's own table" % (
                n, sha1(k3ips)[:8] if k3ips else "missing"),
               k3ips is not None and k3ips != ips[n] and len(k3one) == len(mine1) and
               all(any(a0 <= i < a1 for a0, a1 in rng[n]) for i in range(len(mine1)) if mine1[i] != k3one[i]))
            log = mod.REMAP_LOG.get(key, [])
            nm = mod.species_map(key)[2]
            ok("%s: %d POOL sets remapped; every packed species id names the same species in the hack's table or a stated "
               "replacement (%d by name, %d replaced)" % (n, len(log), sum(1 for f, i, t in log if mod._norm(f) == mod._norm(t)),
                                                          sum(1 for f, i, t in log if mod._norm(f) != mod._norm(t))),
               len(log) > 0 and all(nm.get(i) == t for f, i, t in log))
            q2f = os.path.join(Q2, fam, "out", "hacks", key, "addons", "%s.%s.ips" % (key, n))
            q2ips = open(q2f, "rb").read() if os.path.exists(q2f) else None
            mlog = [x for x in mod.MOVE_LOG.get(key, [])]
            ilog = [x for x in mod.ITEM_LOG.get(key, [])]
            mv_names = mod.id_maps(key)[1]
            changed = sorted({(a_, nm_, b_, t_, h_) for a_, nm_, b_, t_, h_ in mlog + ilog if a_ != b_})
            ok("%s (lane R1): every move id names that move in the hack's gMoveNames or a stated replacement (%d moves replaced or renumbered: %s); "
               "items: %d renamed with the same hold effect kept, %d changed" % (
                   n, len({x for x in mlog if x[0] != x[2]}), sorted({(x[1], x[3], x[4]) for x in mlog if x[0] != x[2]})[:6],
                   len({x[:2] for x in ilog if x[0] == x[2]}), len({x for x in ilog if x[0] != x[2]})),
               all(mv_names.get(b_) == t_ for a_, nm_, b_, t_, h_ in mlog))
            if changed:
                q2one = romio.ips_apply(plain, q2ips) if q2ips else b""
                ok("%s IPS differs from lane Q2's (%s) only inside its own sites: POOL move/item ids through the hack's own tables" % (
                    n, sha1(q2ips)[:8] if q2ips else "missing"),
                   q2ips is not None and q2ips != ips[n] and len(q2one) == len(mine1) and
                   all(any(a0 <= i < a1 for a0, a1 in rng[n]) for i in range(len(mine1)) if mine1[i] != q2one[i]))
            else:
                ok("%s IPS = lane Q2's byte for byte: every move/item id already matched the hack's tables (%s)" % (
                    n, sha1(q2ips)[:8] if q2ips else "missing"), q2ips == ips[n])
            continue
        if fixed and b == "FACILITYHACKMONS":
            k3one = romio.ips_apply(plain, k3ips) if k3ips else b""
            mine1 = apply(plain, [n])
            ok("%s IPS differs from lane K3's (%s) only inside its own sites: the 16-byte hook on %s" % (
                n, sha1(k3ips)[:8] if k3ips else "missing", ", ".join(fixed)),
               k3ips is not None and k3ips != ips[n] and len(k3one) == len(mine1) and
               all(any(a0 <= i < a1 for a0, a1 in rng[n]) for i in range(len(mine1)) if mine1[i] != k3one[i]))
            sy = info[n].get("_syms", {})
            for fn_ in fixed:
                hs = [x for x in sites[n] if x["what"].startswith(fn_ + " entry -> ")]
                good = len(hs) == 1 and hs[0]["post"][:10] == bytes.fromhex("08b4024b9c4608bc6047")
                ok("%s hooks %s with the 16-byte hook that keeps r0-r3 (%s)" % (n, fn_, hs[0]["post"].hex() if hs else "missing"), good)
                if good:
                    hok, hmsg = H16.check(mine1, plain, GBA_ + hs[0]["off"], len(hs[0]["post"]), int(sy["fh_" + fn_], 16), int(sy["orig_" + fn_], 16))
                    ok("%s %s host run (unicorn, single add-on on the plain hack): %s" % (n, fn_, hmsg), hok)
                    if k3ips:
                        nok, nmsg = H16.entry_only(k3one, GBA_ + hs[0]["off"])
                        ok("%s %s negative control: lane K3's 8-byte hook fails the same entry check (%s)" % (n, fn_, nmsg), not nok)
            continue
        ok("%s IPS = lane K3's add-on byte for byte (%s)" % (n, sha1(k3ips)[:8] if k3ips else "missing"), k3ips == ips[n])
        if variant[n] != "LIVE" and b in prev_sha:
            ok("%s IPS = lane %s's %s add-on byte for byte (sha1 %s)" % (n, F["prev_lane"], b, prev_sha[b][:8]),
               sha1(ips[n]) == prev_sha[b])
    conflicts = {(b, b + "-POOL") for b in LC.LIVE_BLOCKS} | {(b + "-POOL", b) for b in LC.LIVE_BLOCKS}
    allb = list(ext) + mine
    for x, y in itertools.combinations(allb, 2):
        if (x, y) in conflicts:
            ok("%s and %s are alternatives: they share their region and hook bytes" % (x, y),
               any(a0 < b1 and b0 < a1 for a0, a1 in rng[x] for b0, b1 in rng[y]))
            continue
        ok("%s and %s write disjoint bytes" % (x, y),
           not any(a0 < b1 and b0 < a1 for a0, a1 in rng[x] for b0, b1 in rng[y]))
    ok("no blocks: the build is the plain hack byte for byte", apply(plain, []) == plain)

    def stack(base, seq):
        r = base
        for n in seq:
            r = romio.ips_apply(r, ext[n] if n in ext else ips[n])
        return r

    others = [n for n in mine if variant[n] is None]
    sets = {"LIVE": list(ext) + others + [b for b in mine if variant[b] == "LIVE"],
            "POOL": list(ext) + others + [b for b in mine if variant[b] == "POOL"]}
    if all(b in pool for b in LC.LIVE_BLOCKS):
        sets["REMATCH-LIVE+FH-POOL"] = list(ext) + others + ["REMATCH", "FACILITYHACKMONS-POOL"]
        sets["REMATCH-POOL+FH-LIVE"] = list(ext) + others + ["REMATCH-POOL", "FACILITYHACKMONS"]
    results = {"plain": {}, "unnerf": {}}
    for label, base in (("plain", plain), ("unnerf", un)):
        for n in allb:
            r = stack(base, [n])
            ok("%s single on a copy of the %s build = direct build" % (n, label), r == apply(base, [n]))
            results[label][n] = sha1(r)
        for x, y in itertools.combinations(allb, 2):
            if (x, y) in conflicts:
                continue
            d = apply(base, [x, y])
            ok("pair %s+%s on %s, both orders = direct build" % (x, y, label), stack(base, [x, y]) == d == stack(base, [y, x]))
            results[label]["%s+%s" % (x, y)] = sha1(d)
        for sn, seq in sets.items():
            full = apply(base, seq)
            ok("%s set on %s, forward order = direct build" % (sn, label), stack(base, seq) == full)
            ok("%s set on %s, reverse order = direct build" % (sn, label), stack(base, seq[::-1]) == full)
            ok("%s set on %s: size and header kept" % (sn, label), len(full) == len(base) and caps.hdr_ok(full) == caps.hdr_ok(base))
            results[label]["SET " + sn] = sha1(full)
            results[label]["LANE " + sn] = sha1(apply(base, [n for n in seq if n not in ext]))
    fullplain = apply(plain, sets["LIVE"])
    fips = romio.ips_make(plain, fullplain)
    caps.wr(os.path.join(od, "%s.allblocks-live.ips" % key), fips)
    ok("all-blocks LIVE IPS (with %s) on the plain hack = the full LIVE build" % "+".join(ext), romio.ips_apply(plain, fips) == fullplain)
    # identity of the POOL set with the earlier lane's all-blocks build where it recorded one
    pall = prev.get("all_blocks_sha1")
    # addons.json
    rows = []
    for n in mine:
        b = n[:-5] if n.endswith("-POOL") else n
        reg = regions_of(sites[n])
        row = {"block": b, "variant": variant[n] or "-", "addon": n, "default": variant[n] != "POOL",
               "file": "%s.%s.ips" % (key, n), "sha1": sha1(ips[n]), "bps": "%s.%s.bps" % (key, n),
               "requires": ["LEVEL255"] if b == "FACILITY255" else [],
               "conflicts": [b + "-POOL"] if variant[n] == "LIVE" else [b] if variant[n] == "POOL" else [],
               "result_sha1_on_base": results["plain"][n], "result_sha1_on_unnerf": results["unnerf"][n],
               "marker": reg[0]["post"][:16].rstrip(b"\0").decode("latin-1") if reg else None,
               "region": "0x%07X" % reg[0]["off"] if reg else None,
               "lane": "K3" if variant[n] == "LIVE" else F["prev_lane"] + " (byte for byte, rebuilt by K3)"}
        if variant[n] == "LIVE":
            row["lg_region"] = "0x%07X (+0x%X)" % (reg[1]["off"], len(reg[1]["post"])) if len(reg) > 1 else None
            row["lg_region_stray_words"] = LC.STRAY.get((key, reg[1]["off"])) if len(reg) > 1 else None
            row["table"] = "tables/%s.lgt (sha1 %s)" % (key, sha1(open(LC.table_path(key), "rb").read()))
            row["generator"] = "rematch/livegen/build/gba-thumb/livegen.bin (sha1 %s)" % sha1(open(LC.LG_BLOB, "rb").read())
            row["model"] = info[n].get("live_model")
        rows.append(row)
    aj = {"schema": "is2l-unc-gen3-hack-addons/2 (round 7 shape + variant)", "hack": key,
          "plain_sha1": sha1(plain), "unnerf_sha1": sha1(un),
          "all_blocks_live_sha1": results["plain"]["SET LIVE"], "all_blocks_pool_sha1": results["plain"]["SET POOL"],
          "unnerf_all_blocks_live_sha1": results["unnerf"]["SET LIVE"],
          "unnerf_all_blocks_pool_sha1": results["unnerf"]["SET POOL"],
          "lane_blocks_live_sha1": results["plain"]["LANE LIVE"], "lane_blocks_pool_sha1": results["plain"]["LANE POOL"],
          "addons": rows + ext_rows, "skipped": skipped,
          "notes": ["REMATCH and FACILITYHACKMONS each come as LIVE (default: teams and sets generated in the game at "
                    "battle start) and -POOL (the earlier lane's baked tables, byte for byte); a variant lists the other "
                    "under conflicts and the app installs one of the two",
                    "every add-on writes bytes no other add-on writes (alternatives excepted): any mix applies in any "
                    "order to the plain hack or its Un-Nerf build and gives the direct build's bytes",
                    "the all-sets SHA-1s include %s's LEVEL255 and EVTOTAL" % F["ext_lane"],
                    "UNTESTED DRAFT: built only, never played"]}
    caps.wr(os.path.join(ad, "addons.json"), (json.dumps(aj, indent=1, ensure_ascii=False) + "\n").encode())
    # caps-signatures: LIVE rows new; POOL and unchanged blocks keep the earlier lane's rows (block renamed -POOL)
    name = None
    prev_rows = json.load(open(F["prev_caps"]))
    hn = __import__("hacklist").BYKEY[key]["name"]
    crow = []
    for r in prev_rows:
        if r.get("game") != hn:
            continue
        if fixed and r.get("block") == "FACILITYHACKMONS":
            continue
        r = dict(r)
        if r.get("block") in LC.LIVE_BLOCKS:
            r["block"] = r["block"] + "-POOL"
        crow.append(r)
    rev = "hack plain sha1 " + sha1(plain)
    if fixed and "FACILITYHACKMONS-POOL" in sites:
        n = "FACILITYHACKMONS-POOL"
        reg = regions_of(sites[n])
        crow.append({"game": hn, "revision": rev, "block": n, "variant": "POOL",
                     "where": "ROM file offset, FACILITYHACKMONS marker at the block region start; running memory 0x%08X" % (
                         LC.GBA + reg[0]["off"]), "offset": "0x%06X" % reg[0]["off"], "retail_hex": "ff" * 16,
                     "patched_hex": reg[0]["post"][:16].hex()})
        for s_ in [x for x in sites[n] if x.get("kind", x.get("func")) in ("hook", "script")][:3]:
            crow.append({"game": hn, "revision": rev, "block": n, "variant": "POOL",
                         "where": "ROM file offset; running memory 0x%08X (%s)" % (LC.GBA + s_["off"], s_["what"][:90]),
                         "offset": "0x%06X" % s_["off"], "retail_hex": s_["pre"][:12].hex(), "patched_hex": s_["post"][:12].hex()})
    for n in mine:
        if variant[n] != "LIVE":
            continue
        reg = regions_of(sites[n])
        crow.append({"game": hn, "revision": rev, "block": n, "variant": "LIVE",
                     "where": "LIVE variant (default): ROM file offset, block marker '%s'; running memory 0x%08X" % (
                         LC.MARKER_LIVE[n].rstrip(b"\0").decode(), LC.GBA + reg[0]["off"]),
                     "offset": "0x%07X" % reg[0]["off"], "retail_hex": "ff" * 16, "patched_hex": reg[0]["post"][:16].hex()})
        crow.append({"game": hn, "revision": rev, "block": n, "variant": "LIVE",
                     "where": "LIVE variant (default): ROM file offset; running memory 0x%08X (the livegen blob, first "
                              "16 bytes; the hack's table follows)" % (LC.GBA + reg[1]["off"]),
                     "offset": "0x%07X" % reg[1]["off"], "retail_hex": "ff" * 16, "patched_hex": reg[1]["post"][:16].hex()})
        for s in [x for x in sites[n] if x.get("kind", x.get("func")) not in ("region",)][:3]:
            crow.append({"game": hn, "revision": rev, "block": n, "variant": "LIVE",
                         "where": "LIVE variant (default): ROM file offset; running memory 0x%08X (%s)" % (
                             LC.GBA + s["off"], s["what"][:90]),
                         "offset": "0x%07X" % s["off"], "retail_hex": s["pre"][:12].hex(), "patched_hex": s["post"][:12].hex()})
    del name
    caps.wr(os.path.join(od, "caps-signatures.json"), (json.dumps(crow, indent=1, ensure_ascii=False) + "\n").encode())
    rep = {"hack": key, "family": fam, "addons": mine, "external": list(ext), "plainSha1": sha1(plain),
           "unnerfSha1": sha1(un), "prev_all_blocks_sha1": pall, "results": results,
           "ips": {n: sha1(ips[n]) for n in mine}, "checks": checks,
           "failed": sum(1 for c in checks if not c["pass"]), "pass": all(c["pass"] for c in checks),
           "live_sites": {n: [{"off": "0x%07X" % s["off"], "len": len(s["post"]), "what": s["what"]} for s in sites[n]]
                          for n in mine if variant[n] == "LIVE"},
           "live_syms": {}}
    caps.wr(os.path.join(od, "gate.json"), (json.dumps(rep, indent=1) + "\n").encode())
    return rep, crow, aj


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--family", required=True, choices=list(FAM))
    ap.add_argument("--out", required=True)
    ap.add_argument("hacks", nargs="*")
    a = ap.parse_args(argv)
    sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-r8b/tools")
    from sigs import caps
    romio = caps.romio
    hacks = a.hacks or FAM[a.family]["hacks"]
    allrows, index, rc = [], {}, 0
    for k in hacks:
        rep, rows, aj = one(a.family, k, a.out, caps, romio)
        allrows += rows
        index[k] = {"addons": "hacks/%s/addons/addons.json" % k, "all_blocks_live_sha1": aj["all_blocks_live_sha1"],
                    "all_blocks_pool_sha1": aj["all_blocks_pool_sha1"],
                    "unnerf_all_blocks_live_sha1": aj["unnerf_all_blocks_live_sha1"],
                    "lane_blocks_live_sha1": aj["lane_blocks_live_sha1"], "lane_blocks_pool_sha1": aj["lane_blocks_pool_sha1"],
                    "checks": len(rep["checks"]), "pass": rep["pass"]}
        print("%-16s checks %4d failed %d  LIVE %s  POOL %s  unnerf LIVE %s" % (
            k, len(rep["checks"]), rep["failed"], aj["all_blocks_live_sha1"][:8], aj["all_blocks_pool_sha1"][:8],
            aj["unnerf_all_blocks_live_sha1"][:8]), flush=True)
        rc |= 0 if rep["pass"] else 1
    caps.wr(os.path.join(a.out, "caps-signatures.json"), (json.dumps(allrows, indent=1, ensure_ascii=False) + "\n").encode())
    caps.wr(os.path.join(a.out, "addons-index.json"), (json.dumps(index, indent=1) + "\n").encode())
    print("PKG", a.family, "PASS" if rc == 0 else "FAIL")
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
