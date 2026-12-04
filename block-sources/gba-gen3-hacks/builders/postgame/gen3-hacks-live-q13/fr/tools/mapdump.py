#!/usr/bin/env python3
"""X1 helper: dump every script on one map of a hack (commands, args, texts). usage: mapdump.py hack g.n [g.n...]
   or mapdump.py hack @0xSCRIPT"""
import json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h2lib as L
GBA = L.GBA
prof = json.load(open(os.path.join(L.H2, "build", "profiles.json")))
hk = sys.argv[1]
rom = L.rd(prof[hk]["plain"])
nm = L.species_names(rom)
def show(s, tag):
    print("  --- %s script 0x%07X" % (tag, GBA + s))
    for o, op, b in sorted(L.disasm_script(rom, s, limit=600)):
        if b is None:
            print("    %07X  ?? %02X" % (GBA + o, op)); continue
        extra = ""
        for k in range(1, len(b) - 3):
            p = struct.unpack_from("<I", b, k)[0]
            if L.isptr(p, rom) and op in (0x0F, 0x67, 0x5C):
                t = L.gtext(rom, p - GBA, 90).replace("\n", "|")
                if t and op != 0x5C: extra += ' "%s"' % t
        if op in (0x79, 0xB6, 0x7A, 0x7B):  # givemon / setwildbattle / giveegg
            extra += " [%s]" % nm(struct.unpack_from("<H", b, 1)[0])
        print("    %07X  %-16s %s%s" % (GBA + o, L.NAME.get(op, "op%02X" % op), b.hex(), extra))
if sys.argv[2].startswith("@"):
    show(int(sys.argv[2][1:], 16) & 0x1FFFFFF, "direct"); sys.exit()
maps = L.all_maps(rom, L.map_groups(rom))
idx = {(g, n): h for g, n, h in maps}
for a in sys.argv[2:]:
    g, n = map(int, a.split("."))
    ev = L.map_events(rom, idx[(g, n)])
    print("MAP %d.%d" % (g, n))
    for k in ("mapscripts", "objects", "coords", "bgs"):
        for e in ev[k]:
            if e.get("script") is None: continue
            tag = "%s %s" % (k, {x: e[x] for x in e if x in ("i", "localId", "x", "y", "flag", "var", "val", "type", "gfx")})
            show(e["script"], tag)
