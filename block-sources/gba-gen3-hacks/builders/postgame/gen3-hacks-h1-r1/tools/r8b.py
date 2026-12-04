#!/usr/bin/env python3
"""R8b Gen 3 hacks: LEVEL255 and EVTOTAL as switchable blocks and stackable add-ons, sites found by signature.

usage: r8b.py --blocks "LEVEL255 EVTOTAL" --out DIR hack-key...
"""
import argparse
import hashlib
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import caps_hack as ch  # noqa
import em_hack  # noqa
import frfam  # noqa
import hacklist  # noqa
import scan  # noqa
import sigs  # noqa
import thumb  # noqa
from sigs import caps  # noqa

GBA = caps.GBA
romio = caps.romio
ALL = ["LEVEL255", "EVTOTAL"]
RIBBON = ("AreLeadMonEVsMaxedOut", "Special_AreLeadMonEVsMaxedOut", "ScrSpecial_AreLeadMonEVsMaxedOut")


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def fr_getters(rom):
    g, clean, funcs, syms, lv, ev = frfam.retail("fr")
    out = {}
    for n in ("GetMonData2", "GetBoxMonData2", "GetMonEVCount") + RIBBON:
        fs = [f for f in funcs if f["name"] == n]
        if not fs:
            continue
        b, m = sigs.func_mask(clean, fs[0])
        hits = sigs.find_masked(rom, b, m)
        ra = (fs[0]["addr"] & ~1) - GBA
        out[n] = [(h, len(b)) for h in hits if h == ra] or [(h, len(b)) for h in hits]
    return out


def unbound_idioms(rom, evcalls, have):
    """compiled-C idioms of the 510 total seen in CFRU hacks after GetMonEVCount:
    MOVS Rx,#254 ; ADDS Rx,#255 (509) ; MOVS Rx,#0 .. ADDS Rx,#255 .. ADDS Rx,#255 (510);
    after a 510 compare, MOVS Rx,#2 ; NEGS Rx,Rx (the u8 clamp 510 - total)."""
    out = []

    def free(k, n):
        return not any(k < t["off"] + len(t["post"]) and t["off"] < k + n for t in have + out)

    for ret in sorted(evcalls):
        win = range(ret, ret + 0x50, 2)
        for k in win:
            h = thumb.hw(rom, k)
            m = thumb.movs_imm(h)
            if m and m[1] == 254 and thumb.hw(rom, k + 2) == (0x3000 | (m[0] << 8) | 0xFF) and free(k, 4):
                out.append(ch.site(k, rom[k:k + 4], struct.pack("<HH", 0x2000 | (m[0] << 8) | 192, (m[0] << 3) | m[0] | (3 << 6)),
                                   "EVTOTAL", "EV total check 509 -> 1536 (movs #254 ; adds #255 -> movs #192 ; lsls #3)", "semantic:ev-509-movs-adds"))
            if m and m[1] == 0:
                r = m[0]
                adds = [j for j in range(k + 2, k + 0x18, 2) if thumb.hw(rom, j) == (0x3000 | (r << 8) | 0xFF)]
                if len(adds) == 2 and free(adds[0], 2) and free(adds[1], 2):
                    # rX must not be written between the two adds (no other instruction with Rd == rX in the simple formats)
                    ok = True
                    for j in range(adds[0] + 2, adds[1], 2):
                        hh = thumb.hw(rom, j)
                        if (hh & 0xE000) == 0x0000 and (hh & 7) == r and (hh & 0xF800) != 0x1800 | 0:
                            ok = False
                        if (hh & 0xE000) == 0x2000 and ((hh >> 8) & 7) == r and (hh & 0xF800) != 0x2800:
                            ok = False
                        if (hh & 0xFC00) == 0x1800 and (hh & 7) == r:
                            ok = False
                    if ok:
                        out.append(ch.site(adds[0], rom[adds[0]:adds[0] + 2], struct.pack("<H", 0x2000 | (r << 8) | 192), "EVTOTAL",
                                           "EV total 510 (movs #0 ; adds #255 ; adds #255): first adds -> movs #192", "semantic:ev-510-adds-adds"))
                        out.append(ch.site(adds[1], rom[adds[1]:adds[1] + 2], struct.pack("<H", (r << 3) | r | (3 << 6)), "EVTOTAL",
                                           "EV total 510: second adds -> lsls #3 (1536)", "semantic:ev-510-adds-adds"))
            if m and m[1] == 2 and thumb.hw(rom, k + 2) == (0x4240 | (m[0] << 3) | m[0]) and free(k, 2):
                if any(t["via"] == "semantic:ev-idiom" and "510" in t["what"] and ret <= t["off"] < k for t in have + out) or \
                        any(t["kind"] == "ev-510-movs" and ret <= t["off"] < k for t in []):
                    out.append(ch.site(k, rom[k:k + 2], struct.pack("<H", 0x2000 | (m[0] << 8)), "EVTOTAL",
                                       "u8 clamp (510 - total) -> (1536 - total): movs #2 -> movs #0 before negs", "semantic:ev-u8-clamp"))
    return out


def ev_all(rom, getters, evcount, have):
    """every 510/509 idiom next to an EV read (GetMonEVCount or GetMonData(EV field)), not already a site."""
    pts = scan.ev_read_calls(rom, getters, evcount)
    out = []
    for x in scan.ev_idioms_all(rom, pts):
        if any(x["off"] < t["off"] + len(t["post"]) and t["off"] < x["off"] + x["len"] for t in have + out):
            continue
        out.append(ch.site(x["off"], rom[x["off"]:x["off"] + x["len"]], x["post"], "EVTOTAL",
                           "EV total next to an EV read: " + x["kind"], "semantic:ev-idiom"))
    return out


def exclude_ranges(sites, ranges, blk="EVTOTAL"):
    keep, drop = [], []
    for s in sites:
        if s["block"] == blk and any(a <= s["off"] < b for a, b in ranges):
            drop.append(s)
        else:
            keep.append(s)
    return keep, drop


def build_table_from(rom, toff):
    old = [list(struct.unpack_from("<101I", rom, toff + g * 404)) for g in range(6)]
    rows = []
    for g in range(6):
        if caps.exp_formula(g, 100) != old[g][100]:
            raise ch.HackError("growth %d: formula at 100 gives %d, the hack has %d" % (g, caps.exp_formula(g, 100), old[g][100]))
        row = old[g] + [caps.exp_formula(g, n) for n in range(101, 256)]
        for n in range(1, 256):
            if row[n] < row[n - 1]:
                raise ch.HackError("growth %d not rising at %d" % (g, n))
        rows.append(row)
    return struct.pack("<%dI" % (6 * 256 + 1), *(sum(rows, []) + [0])), rows


def analyse(h, rom, others):
    """sites for LEVEL255 and EVTOTAL in this hack; raises HackError when a block cannot be completed."""
    if h["engine"] in ("expansion", "elite-redux"):
        import exp_hack
        return exp_hack.analyse_full(h, rom, others)
    notes, unresolved = [], []
    sites = []
    table = None
    skip = {}
    if h["key"] == "tre-johto":
        skip["LEVEL255"] = ("Team Rocket Edition Johto already raises the maximum level itself (its experience table has 151 levels "
                            "per curve and 8 curves, so its own maximum is 150); per the owner's rule LEVEL255 is skipped for this hack.")
    if h["base"] == "fr":
        G = fr_getters(rom)
        getters = [o for n in ("GetMonData2", "GetBoxMonData2") for o, _ in G.get(n, [])]
        evcount = [o for o, _ in G.get("GetMonEVCount", [])]
        ribbon = [(o, o + n) for k in RIBBON for o, n in G.get(k, [])]
        out, unres, nts, own, rt, big = ch.fr_sites(h, rom, others)
        notes += nts
        maxes = (100, 99, 250, 249)
        sem = ch.semantic_sites(rom, getters, evcount, 56, maxes, h["engine"] == "cfru", out)
        sites = out + sem
        if own:
            sites += ch.maxidx_sites(rom, own - GBA, sites)
            notes.append("the hack already uses its own 256-level experience table at 0x%08X (stride 1024; CFRU), so no table is added "
                          "and no pointer is moved; only the level-100 checks change" % own)
        evc = thumb.calls_to(rom, evcount)
        sites += ev_all(rom, getters, evcount, sites)
        sites += unbound_idioms(rom, evc, sites)
        sites, dropped = exclude_ranges(sites, ribbon)
        if dropped:
            notes.append("Effort Ribbon check (EV total 510 or more) left as retail: %s" % ", ".join("0x%X" % d["off"] for d in dropped))
        # resolve what fr_sites could not map, using the semantic sites at the same retail functions
        g_, clean_, funcs_, syms_, lv_, ev_ = frfam.retail("fr")
        for blk, fn, ho, pre, cur in unres:
            fr_ = [f for f in funcs_ if f["name"] == fn]
            lo_ = (fr_[0]["addr"] & ~1) - GBA if fr_ else -1
            hi_ = fr_[0]["ins"][-1]["a"] + 4 - GBA if fr_ else -1
            covered = any(s["block"] == blk and not s["via"].startswith("retail") and lo_ <= s["off"] < hi_ for s in sites)
            if fn in ("SetMonExpWithMaxLevelCheck", "BufferMonSkills") and own:
                covered = covered or (fn == "BufferMonSkills" and "ca20" in pre) or \
                    (fn == "SetMonExpWithMaxLevelCheck" and any(s["via"] == "semantic:maxlevel-index" for s in sites)) or \
                    (fn == "SetMonExpWithMaxLevelCheck" and pre in ("ca20", "4000"))
            (notes if covered else unresolved).append("%s %s: retail signature not found in the hack%s" % (
                blk, fn, "; its check is reached by the semantic scan or by the hack's own 256-level table" if covered else ""))
        if not own:
            tabs = scan.find_exp_tables(rom)
            rtab = [t for t in tabs if t["off"] == 0x253AE4]
            if not rtab:
                raise ch.HackError("retail experience table not found")
            t = rtab[0]
            tp = [s for s in sites if s.get("tableptr")]
            ptrs = set(t["ptrs"])
            mapped = {s["off"] for s in tp}
            if ptrs - mapped:
                unresolved.append("LEVEL255: table pointers not inside a matched reader: %s" % sorted(hex(p) for p in ptrs - mapped))
            table = {"old": t["off"]}
    else:
        rs = scan.refsym(h)
        if not rs:
            raise ch.HackError("no refsym table")
        getters = [x[0] for x in (scan.sym_off(rs, n) for n in ("GetMonData2", "GetMonData3", "GetBoxMonData2", "GetBoxMonData3")) if x]
        evcount = [x[0] for x in (scan.sym_off(rs, n) for n in ("GetMonEVCount",)) if x]
        ribbon = [(x[0], x[0] + (x[1] or 0x40)) for x in (scan.sym_off(rs, n) for n in RIBBON) if x]
        deferred_daycare = None
        daycare_cap = None
        tabs = [t for t in scan.find_exp_tables(rom) if t["ptrs"]]
        users0 = [u for t in tabs[:1] for p in t["ptrs"] for u in frfam.ldr_users(rom, p)]
        dl1 = scan.detect_data_level_tryinc(rom, getters, users0)
        dl2 = scan.detect_data_level(rom, getters)
        data_level = dl1 if dl1 is not None else dl2
        notes.append("MON_DATA_LEVEL in this engine: %s (read by TryIncrementMonLevel before 'next level = level + 1'; the most common "
                     "constant before a level-100 compare is %s)" % (dl1, dl2))
        if dl1 is None:
            unresolved.append("LEVEL255: MON_DATA_LEVEL could not be read from TryIncrementMonLevel")
        if not tabs:
            raise ch.HackError("experience table not found")
        if "LEVEL255" not in skip:
            t = tabs[0]
            if t["stride"] != 404:
                raise ch.HackError("experience table stride %s" % t["stride"])
            users = []
            for p in t["ptrs"]:
                u = frfam.ldr_users(rom, p)
                if not u:
                    unresolved.append("LEVEL255: table pointer 0x%X has no LDR user" % p)
                users += u
            st, per = em_hack.stride_sites(rom, users, [])
            for p in t["ptrs"]:
                us = frfam.ldr_users(rom, p)
                if us and not any(per.get(u) for u in us):
                    unresolved.append("LEVEL255: no 404 stride idiom next to the table load(s) %s" % [hex(u) for u in us])
            sites += st
            for p in t["ptrs"]:
                sites.append(dict(ch.site(p, rom[p:p + 4], b"TABLEPTR", "LEVEL255", "gExperienceTables pointer -> extended table (256 levels per curve)",
                                          "table-pointer"), tableptr=True))
            table = {"old": t["off"]}
            for name, imm, cnt, what in caps.FUNC_CMP["em"]:
                ss, err = em_hack.func_cmp_sites(rom, rs, name, imm, cnt, what, sites)
                if err and name == "ApplyDaycareExperience":
                    ss, err2 = em_hack.daycare_fallback(rom, users, sites)
                    err = err2 and (err + "; " + err2)
                    if err:
                        deferred_daycare = err
                        err = None
                if err:
                    unresolved.append("LEVEL255 " + err)
                sites += ss
            ss, err = em_hack.tryinc_sites(rom, rs, sites)
            if err:
                ss, err2 = em_hack.tryinc_fallback(rom, users, sites)
                err = err2 and (err + "; " + err2)
            if err:
                ss, capf = em_hack.levelcap_tryinc(rom, users, sites)
                if capf is not None:
                    notes.append("the hack's maximum level comes from its own level-cap function at 0x%08X (badge caps, 100 when "
                                 "uncapped); LEVEL255 raises only the uncapped value, the caps stay" % (GBA + capf))
                    err = None
                    unresolved[:] = [x for x in unresolved if "ApplyDaycareExperience" not in x]
                    daycare_cap = capf
            if err:
                unresolved.append("LEVEL255 " + err)
            sites += ss
            if deferred_daycare and not daycare_cap:
                unresolved.append("LEVEL255 " + deferred_daycare)
            elif deferred_daycare:
                notes.append("ApplyDaycareExperience: its loop runs to the hack's level-cap function, not to a constant 99, so nothing to change there")
        sem = ch.semantic_sites(rom, getters, evcount, data_level, (100, 99), False, sites)
        sites += sem
        sites += ev_all(rom, getters, evcount, sites)
        sites, dropped = exclude_ranges(sites, ribbon)
        if dropped:
            notes.append("Effort Ribbon check left as retail: %s" % ", ".join("0x%X" % d["off"] for d in dropped))
        lvl = [s for s in sites if s["block"] == "LEVEL255" and s["via"] == "semantic:getmondata-level"]
        if "LEVEL255" not in skip and len(lvl) < 6:
            unresolved.append("LEVEL255: only %d level-100 checks after GetMonData(LEVEL) (retail Emerald has 8)" % len(lvl))
    if skip.get("LEVEL255"):
        sites = [s for s in sites if s["block"] != "LEVEL255"]
        table = None
    if h["key"] == "tre-johto":
        import tre255
        ts, table = tre255.level_sites(rom)
        sites += ts
        skip.pop("LEVEL255")
        notes.append("lane R1: LEVEL255 for Team Rocket Edition Johto (tools/tre255.py): the hack's own maximum is 150 (151-level "
                     "experience table, 8 curves); with the block on, 8 curves x 256 levels (stride 1024) and every 150/149 bound "
                     "of the level code becomes 255/254 (%s); with the block off the hack's own 150 stays" % table["counts"])
    evs = [s for s in sites if s["block"] == "EVTOTAL"]
    if not evs:
        unresolved.append("EVTOTAL: no EV total site found")
    return sites, table, notes, unresolved, skip


def overlaps(sites):
    s2 = sorted(sites, key=lambda s: s["off"])
    for a, b in zip(s2, s2[1:]):
        if a["off"] + len(a["post"]) > b["off"]:
            return a, b
    return None


def finish_table(h, rom, others, sites, table):
    if table.get("tre"):
        import tre255
        newtab, rows = tre255.build_table(table)
        table.pop("vals")
        cave = ch.find_cave([rom] + others, len(newtab) + 0x400)
        if cave is None:
            raise ch.HackError("no free cave")
        ptr = struct.pack("<I", GBA + cave)
        for s in sites:
            if s.get("tableptr"):
                s["post"] = ptr
                s.pop("tableptr")
        sites.append(ch.site(cave, b"\xff" * len(newtab), newtab, "LEVEL255",
                             "extended experience table, 8 curves x 256 levels + 1 pad word (levels 0-150 the hack's own)",
                             "cave (0xFF run free in the hack and its Un-Nerf build, no ROM word points into it)"))
        table.update({"cave": cave, "len": len(newtab), "sha1": sha1(newtab), "lv255": [rows[g][255] for g in range(8)],
                      "lv150": [rows[g][150] for g in range(8)], "sig_off": cave + 4 * 151, "sig_val": rows[0][151],
                      "sig_what": "level 151 of Medium Fast"})
        return sites
    if table.get("remap"):
        import exp_hack
        return exp_hack.finish_remap(rom, others, sites, table, ch.find_cave)
    newtab, rows = build_table_from(rom, table["old"])
    cave = ch.find_cave([rom] + others, len(newtab) + 0x400)
    if cave is None:
        raise ch.HackError("no free cave")
    ptr = struct.pack("<I", GBA + cave)
    for s in sites:
        if s.get("tableptr"):
            s["post"] = ptr
            s.pop("tableptr")
    sites.append(ch.site(cave, b"\xff" * len(newtab), newtab, "LEVEL255", "extended experience table, 6 curves x 256 levels + 1 pad word",
                         "cave (0xFF run free in the hack and its Un-Nerf build, no ROM word points into it)"))
    table.update({"cave": cave, "len": len(newtab), "sha1": sha1(newtab), "lv255": [rows[g][255] for g in range(6)]})
    return sites


def apply(rom, sites):
    out = bytearray(rom)
    for s in sites:
        if bytes(out[s["off"]:s["off"] + len(s["pre"])]) != s["pre"]:
            raise ch.HackError("pre-image differs at 0x%X" % s["off"])
        out[s["off"]:s["off"] + len(s["post"])] = s["post"]
    return bytes(out)


def wr(p, b):
    caps.wr(p, b)


def run(key, blocks, outdir):
    h = hacklist.BYKEY[key]
    plain = caps.rd(h["plain"])
    if sha1(plain) != h["plainSha1"]:
        raise ch.HackError("plain SHA-1 %s" % sha1(plain))
    un = caps.rd(h["unnerf"]) if h.get("unnerf") and os.path.exists(h["unnerf"]) else None
    others = [un] if un is not None and len(un) == len(plain) else []
    sites, table, notes, unresolved, skip = analyse(h, plain, others)
    if table:
        sites = finish_table(h, plain, others, sites, table)
    sites, wn = add_width(h, plain, others, sites, table, skip)
    notes += wn
    ded = {}
    for s_ in sites:
        k_ = (s_["off"], s_["post"])
        if k_ in ded:
            ded[k_]["via"] += " + " + s_["via"]
        else:
            ded[k_] = s_
    sites = list(ded.values())
    ov = overlaps(sites)
    if ov:
        raise ch.HackError("overlapping sites 0x%X / 0x%X" % (ov[0]["off"], ov[1]["off"]))
    bad = [s for s in sites if plain[s["off"]:s["off"] + len(s["pre"])] != s["pre"]]
    if bad:
        raise ch.HackError("pre-image mismatch at %s" % [hex(s["off"]) for s in bad[:5]])
    byblk = {b: [s for s in sites if s["block"] == b] for b in ALL}
    rep = {"hack": h["key"], "name": h["name"], "base": h["base"], "engine": h["engine"], "plain": h["plain"],
           "plainSha1": sha1(plain), "unnerf": h.get("unnerf"), "unnerfSha1": sha1(un) if un else None,
           "blocks": blocks, "skipped": skip, "notes": notes, "unresolved": unresolved, "table": table,
           "sites": {b: len(v) for b, v in byblk.items()}, "outputs": {}}
    os.makedirs(outdir, exist_ok=True)
    # the recipe: every site with how it was found
    recipe = {"schema": "is2l-r8b-hack-blocks/1", "hack": h["name"], "key": key, "plainSha1": sha1(plain),
              "status": "UNTESTED DRAFT, built only, never played",
              "blocks": {b: [{"rom": "0x%06X" % s["off"], "pre": s["pre"].hex() if len(s["pre"]) <= 64 else "ff*%d" % len(s["pre"]),
                              "post": s["post"].hex() if len(s["post"]) <= 64 else "sha1:" + sha1(s["post"]),
                              "what": s["what"], "found_by": s["via"]} for s in sorted(v, key=lambda x: x["off"])]
                         for b, v in byblk.items() if b not in skip}}
    wr(os.path.join(outdir, "sites.json"), (json.dumps(recipe, indent=1) + "\n").encode())
    chosen = [s for s in sites if s["block"] in blocks and s["block"] not in skip]
    rep["unresolvedBlocking"] = [u for u in unresolved if u.split()[0] in blocks]
    if rep["unresolvedBlocking"]:
        wr(os.path.join(outdir, "report.json"), (json.dumps(rep, indent=1, default=str) + "\n").encode())
        raise ch.HackError("unresolved: %s" % rep["unresolvedBlocking"])
    res = apply(plain, chosen)
    rep["resultSha1"] = sha1(res)
    if chosen:
        wr(os.path.join(outdir, os.path.basename(h["plain"])[:-4] + " [" + "+".join(b for b in blocks if b not in skip) + "].gba"), res)
    if un is not None:
        try:
            ru = apply(un, chosen)
            rep["unnerfResultSha1"] = sha1(ru)
        except ch.HackError as e:
            rep["unnerfResultSha1"] = None
            rep["unnerfConflict"] = str(e)
    rep["siteList"] = [{"off": "0x%X" % s["off"], "block": s["block"], "what": s["what"], "via": s["via"]} for s in sorted(chosen, key=lambda x: x["off"])]
    wr(os.path.join(outdir, "report.json"), (json.dumps(rep, indent=1, default=str) + "\n").encode())
    return rep

def add_width(h, rom, others, sites, table, skip):
    """H1 part 2: R8a's wide-number fix inside LEVEL255 (see width.py)."""
    import width
    if "LEVEL255" in skip:
        return sites, []
    base = table["cave"] if table and "cave" in table else None
    used = table["len"] if table and "len" in table else 0
    ws, notes, end = width.width_sites(h, rom, others, base, used, ch.find_cave)
    if base is not None and end > base + used + 0x400:
        raise ch.HackError("width code past the reserved cave")
    return sites + ws, notes


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("hacks", nargs="+")
    ap.add_argument("--blocks", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    blocks = [b for b in a.blocks.replace(",", " ").split() if b]
    rc = 0
    for k in a.hacks:
        try:
            r = run(k, blocks, os.path.join(a.out, k))
            print("%s %s OK %s sites=%s skipped=%s" % (k, "+".join(blocks) or "none", r["resultSha1"][:8], r["sites"], list(r["skipped"])))
        except (ch.HackError, caps.CapsError) as e:
            print("%s REFUSED: %s" % (k, e))
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

