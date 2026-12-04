#!/usr/bin/env python3
"""Survey: where do the retail LEVEL255/EVTOTAL functions sit in each hack (masked-signature search)."""
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hacklist  # noqa
import sigs  # noqa
from sigs import caps  # noqa

R8 = os.path.dirname(HERE)
BUILD = os.path.join(R8, "build")
RET = {"fr": "fr", "em": "emerald"}


def retail(game):
    g = caps.GAMES[game]
    clean = caps.rd(g["clean"])
    funcs = caps.disasm(g["elf"], os.path.join(BUILD, game + ".dis"))
    syms = caps.symbols(g["elf"])
    lv, _ = caps.level255_sites(g, clean, funcs, syms, caps.GBA + g["cave"])
    ev, _ = caps.evtotal_sites(g, clean, funcs)
    return g, clean, funcs, syms, lv, ev


def main():
    out = {}
    cache = {}
    for h in hacklist.HACKS:
        game = RET[h["base"]]
        if game not in cache:
            cache[game] = retail(game)
        g, clean, funcs, syms, lv, ev = cache[game]
        byname = {f["name"]: f for f in funcs}
        rom = caps.rd(h["plain"])
        rs = json.load(gzip.open(h["refsym"]))["symbols"] if h["refsym"] else {}
        names = sorted({s["func"] for s in lv.list + ev.list if s["func"] in byname})
        res = {}
        for n in names:
            b, m = sigs.func_mask(clean, byname[n])
            hits = sigs.find_masked(rom, b, m)
            r = rs.get(n, {})
            res[n] = {"retail": "0x%X" % (byname[n]["addr"] & ~1), "len": len(b),
                      "hits": ["0x%X" % (x + caps.GBA) for x in hits], "refsym": r.get("addr"), "conf": r.get("conf")}
        tab = syms["gExperienceTables"]
        res["gExperienceTables"] = {"retail": "0x%X" % tab, "sameBytes": clean[tab - caps.GBA:tab - caps.GBA + 2424] == rom[tab - caps.GBA:tab - caps.GBA + 2424],
                                    "found": ["0x%X" % (x + caps.GBA) for x in [rom.find(clean[tab - caps.GBA + 4:tab - caps.GBA + 404])]],
                                    "refsym": rs.get("gExperienceTables", {}).get("addr")}
        out[h["key"]] = {"size": len(rom), "funcs": res}
        print(h["key"], len(rom), " ".join("%s:%d%s" % (n[:18], len(v["hits"]), "R" if v.get("refsym") else "")
                                       for n, v in res.items() if n != "gExperienceTables"), res["gExperienceTables"])
    caps.wr(os.path.join(BUILD, "survey.json"), json.dumps(out, indent=1).encode())


if __name__ == "__main__":
    main()
