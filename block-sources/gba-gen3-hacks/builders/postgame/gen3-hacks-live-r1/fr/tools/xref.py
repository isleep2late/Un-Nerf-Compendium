#!/usr/bin/env python3
"""X1 helper: every script command (all maps) whose first u16 argument equals one of the given values.
usage: xref.py hack 0x5012 [...] ; prefix op: e.g. 79 to list every givemon"""
import json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h2lib as L
GBA = L.GBA
prof = json.load(open(os.path.join(L.H2, "build", "profiles.json")))
hk = sys.argv[1]
rom = L.rd(prof[hk]["plain"])
maps = L.all_maps(rom, L.map_groups(rom))
want = [int(x, 16) for x in sys.argv[2:] if not x.startswith("op")]
ops = [int(x[2:], 16) for x in sys.argv[2:] if x.startswith("op")]
nm = L.species_names(rom)
seen = set()
for g, n, k, e, s in L.every_script(rom, maps):
    for o, op, b in L.disasm_script(rom, s, limit=3000):
        if not b or (o, g, n) in seen:
            continue
        hit = (op in ops) or (len(b) >= 3 and struct.unpack_from("<H", b, 1)[0] in want and op not in (0x0F, 0x67))
        if hit:
            seen.add((o, g, n))
            ex = " [%s]" % nm(struct.unpack_from("<H", b, 1)[0]) if op in (0x79, 0xB6, 0x7A) else ""
            print("%d.%d %-8s entry %07X  %07X %-22s %s%s" % (g, n, k, GBA + s, GBA + o, L.NAME.get(op, "op%02X" % op), b.hex(), ex))
