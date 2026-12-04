#!/usr/bin/env python3
"""R8b packaging + build gate: per hack, the switchable blocks as stackable IPS add-ons (singles, pair, full set),
proved by SHA-1 on a copy of the plain hack and of its Un-Nerf build; addons.json + caps-signatures.json rows."""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import caps_hack as ch  # noqa
import hacklist  # noqa
import r8b  # noqa
from sigs import caps  # noqa

romio = caps.romio
GBA = caps.GBA


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def build_sites(key):
    h = hacklist.BYKEY[key]
    plain = caps.rd(h["plain"])
    un = caps.rd(h["unnerf"]) if h.get("unnerf") and os.path.exists(h["unnerf"]) else None
    others = [un] if un is not None and len(un) == len(plain) else []
    sites, table, notes, unresolved, skip = r8b.analyse(h, plain, others)
    if table:
        sites = r8b.finish_table(h, plain, others, sites, table)
    sites, wn = r8b.add_width(h, plain, others, sites, table, skip)
    notes = notes + wn
    ded = {}
    for s in sites:
        k = (s["off"], s["post"])
        if k not in ded:
            ded[k] = s
    sites = list(ded.values())
    if r8b.overlaps(sites):
        raise ch.HackError("overlap")
    return h, plain, un, sites, table, notes, unresolved, skip


def sig_rows(h, plain, blk, ss, table):
    rows = []
    pick = []
    if blk == "LEVEL255" and table:
        cave = table["cave"]
        rows.append({"game": h["name"], "revision": "hack plain sha1 " + h["plainSha1"], "block": blk,
                     "where": "ROM file offset, extended experience table, %s; running memory 0x%08X" % (
                         table.get("sig_what", "level 101 of Medium Fast"), GBA + table.get("sig_off", cave + 404)),
                     "offset": "0x%06X" % table.get("sig_off", cave + 404), "retail_hex": "ffffffff",
                     "patched_hex": (table.get("sig_val") or table.get("lv101", [101 ** 3])[0]).to_bytes(4, "little").hex()})
    small = [s for s in sorted(ss, key=lambda x: x["off"]) if len(s["post"]) <= 4 and s["post"] != s["pre"]]
    pick = small[:4]
    for s in pick:
        rows.append({"game": h["name"], "revision": "hack plain sha1 " + h["plainSha1"], "block": blk,
                     "where": "ROM file offset; running memory 0x%08X (%s; found by %s)" % (GBA + s["off"], s["what"][:80], s["via"]),
                     "offset": "0x%06X" % s["off"], "retail_hex": s["pre"].hex(), "patched_hex": s["post"].hex()})
    return rows


def one(key, outroot, blocks_on):
    h, plain, un, sites, table, notes, unresolved, skip = build_sites(key)
    blocks = [b for b in r8b.ALL if b in blocks_on and b not in skip]
    blocking = [u for u in unresolved if u.split()[0] in blocks]
    if blocking:
        raise ch.HackError("unresolved: %s" % blocking)
    by = {b: [s for s in sites if s["block"] == b] for b in blocks}
    od = os.path.join(outroot, key)
    if not blocks:
        if r8b.apply(plain, []) != plain:
            raise ch.HackError("no blocks but the ROM changed")
        rep = {"hack": key, "blocks": [], "checks": [("no blocks: the build is the plain hack byte for byte", True)],
               "allBlocksSha1": sha1(plain), "unnerf": None, "skipped": skip}
        os.makedirs(od, exist_ok=True)
        caps.wr(os.path.join(od, "gate.json"), (json.dumps(rep, indent=1) + "\n").encode())
        return rep, []
    ad = os.path.join(od, "addons")
    os.makedirs(ad, exist_ok=True)
    stem = os.path.basename(h["plain"])[:-4]
    checks = []

    def ok(name, cond):
        checks.append((name, bool(cond)))
        if not cond:
            raise ch.HackError("gate failed: " + name)

    built = {}
    for b in blocks:
        built[b] = r8b.apply(plain, by[b])
    full = r8b.apply(plain, [s for b in blocks for s in by[b]])
    files = {}
    addons = []
    for b in blocks:
        ips = romio.ips_make(plain, built[b])
        p = os.path.join(ad, "%s.%s.ips" % (stem, b))
        caps.wr(p, ips)
        bps = romio.bps_make(plain, built[b])
        pb = os.path.join(ad, "%s.%s.bps" % (stem, b))
        caps.wr(pb, bps)
        files[b] = (p, ips, pb)
        ok("%s single IPS on a copy of the plain hack = direct build" % b, romio.ips_apply(plain, ips) == built[b])
    # pairs both orders, full set in two orders
    if len(blocks) == 2:
        a, c = blocks
        ab = romio.ips_apply(romio.ips_apply(plain, files[a][1]), files[c][1])
        ba = romio.ips_apply(romio.ips_apply(plain, files[c][1]), files[a][1])
        ok("pair %s+%s = full build" % (a, c), ab == full)
        ok("pair %s+%s (reverse order) = full build" % (c, a), ba == full)
    fullips = romio.ips_make(plain, full)
    caps.wr(os.path.join(od, "%s.allblocks.ips" % stem), fullips)
    ok("full-set IPS on the plain hack = full build", romio.ips_apply(plain, fullips) == full)
    caps.wr(os.path.join(od, "%s [%s].gba" % (stem, "+".join(blocks))), full)
    ok("size kept", len(full) == len(plain))
    ok("GBA header checksum kept", caps.hdr_ok(full) == caps.hdr_ok(plain))
    # Un-Nerf build as base
    unres = None
    if un is not None:
        unres = {"base": h["unnerf"], "baseSha1": sha1(un)}
        try:
            ub = {b: r8b.apply(un, by[b]) for b in blocks}
            uf = r8b.apply(un, [s for b in blocks for s in by[b]])
            for b in blocks:
                ok("%s IPS (made on the plain hack) on a copy of the Un-Nerf build = direct build there" % b, romio.ips_apply(un, files[b][1]) == ub[b])
            if len(blocks) == 2:
                ok("pair on the Un-Nerf build (both orders) = full", romio.ips_apply(romio.ips_apply(un, files[blocks[0]][1]), files[blocks[1]][1]) == uf and
                   romio.ips_apply(romio.ips_apply(un, files[blocks[1]][1]), files[blocks[0]][1]) == uf)
            unres.update({"result": {b: sha1(ub[b]) for b in blocks}, "allBlocksSha1": sha1(uf)})
        except ch.HackError as e:
            unres["conflict"] = str(e)
    for b in blocks:
        p, ips, pb = files[b]
        addons.append({"block": b, "file": os.path.basename(p), "sha1": sha1(ips), "bps": os.path.basename(pb),
                       "requires": [], "conflicts": [], "result_sha1_on_base": sha1(built[b]),
                       "result_sha1_on_unnerf": (unres or {}).get("result", {}).get(b)})
    aj = {"game": h["name"], "revision": "hack plain sha1 " + h["plainSha1"], "base_build": os.path.basename(h["plain"]),
          "base_build_sha1": sha1(plain), "all_blocks_sha1": sha1(full),
          "unnerf_build": os.path.basename(h["unnerf"]) if un is not None else None,
          "unnerf_build_sha1": sha1(un) if un is not None else None,
          "unnerf_all_blocks_sha1": (unres or {}).get("allBlocksSha1"),
          "addons": addons,
          "skipped": skip,
          "not_applicable": {"REMATCH": None, "FACILITY255": None, "FACILITYHACKMONS": None},
          "notes": ["IPS add-ons write disjoint bytes: any mix applies in any order to the plain hack or to its Un-Nerf build "
                    "(the Un-Nerf build changes none of these bytes) and gives the bytes of the direct build",
                    "sites were found by signature in this hack (see sites.json found_by), never by fixed retail addresses",
                    "BPS files apply to the plain hack only"] + notes}
    caps.wr(os.path.join(ad, "addons.json"), (json.dumps(aj, indent=1) + "\n").encode())
    rows = []
    for b in blocks:
        rows += sig_rows(h, plain, b, by[b], table)
    caps.wr(os.path.join(od, "caps-signatures.json"), (json.dumps(rows, indent=1) + "\n").encode())
    recipe = {"schema": "is2l-r8b-hack-blocks/1", "hack": h["name"], "key": key, "plainSha1": sha1(plain),
              "status": "UNTESTED DRAFT, built only, never played", "table": table,
              "blocks": {b: [{"rom": "0x%06X" % s["off"], "pre": s["pre"].hex() if len(s["pre"]) <= 64 else "ff*%d" % len(s["pre"]),
                              "post": s["post"].hex() if len(s["post"]) <= 64 else "sha1:" + sha1(s["post"]),
                              "what": s["what"], "found_by": s["via"]} for s in sorted(by[b], key=lambda x: x["off"])] for b in blocks}}
    caps.wr(os.path.join(od, "sites.json"), (json.dumps(recipe, indent=1, default=str) + "\n").encode())
    rep = {"hack": key, "blocks": blocks, "skipped": skip, "notes": notes, "unresolvedNonBlocking": unresolved,
           "plainSha1": sha1(plain), "allBlocksSha1": sha1(full), "singles": {b: sha1(built[b]) for b in blocks},
           "ips": {b: sha1(files[b][1]) for b in blocks}, "unnerf": unres, "checks": checks,
           "sites": {b: len(by[b]) for b in blocks}}
    caps.wr(os.path.join(od, "gate.json"), (json.dumps(rep, indent=1, default=str) + "\n").encode())
    return rep, rows


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("hacks", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--blocks", default="LEVEL255 EVTOTAL")
    a = ap.parse_args(argv)
    blocks = a.blocks.split()
    allrows = []
    rc = 0
    for k in a.hacks:
        try:
            rep, rows = one(k, a.out, blocks)
            allrows += rows
            print("%s PASS %d checks all=%s unnerf=%s skipped=%s" % (k, len(rep["checks"]), rep["allBlocksSha1"][:8],
                                                                    (rep["unnerf"] or {}).get("allBlocksSha1", "-")[:8] if rep["unnerf"] else "-",
                                                                    list(rep["skipped"])))
        except (ch.HackError, caps.CapsError) as e:
            print("%s REFUSED: %s" % (k, e))
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
