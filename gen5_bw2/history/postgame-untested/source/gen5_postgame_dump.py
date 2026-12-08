#!/usr/bin/env python3
"""Read-only check: patch IN.nds in memory and print the disassembly of every new or redirected script and of each
on-load/condition table that changed, using pokebw2's command table (BW1 battle commands are 4 higher)."""
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen5_postgame as G

T = json.load(open(os.path.expanduser("~/AI/pret/pokebw2/tools/script/field_commands.json")))["commands"]
BW1_SHIFT = {376: 372, 377: 373, 378: 374, 379: 375, 380: 376}
SZ = {"u8": 1, "u16": 2, "any": 2, "var": 2, "u32": 4}


def dec(m, p, bw1, limit=80):
    out = []
    for _ in range(limit):
        if p + 2 > len(m):
            break
        c = G.u16(m, p)
        key = BW1_SHIFT.get(c, c) if bw1 else c
        e = T.get(str(key))
        if not e:
            out.append("%04x ?%d" % (p, c))
            break
        q = p + 2
        vals = []
        for a in e["args"]:
            n = SZ.get(a, 2)
            v = int.from_bytes(m[q:q + n], "little", signed=(a == "u32"))
            q += n
            if a == "u32" and e.get("flow"):
                v = "->%04x" % (q + v)
            elif isinstance(v, int) and v > 9:
                v = hex(v)
            vals.append(v)
        name = e["handler"].split("_", 2)[-1]
        out.append("%04x %s %s" % (p, name, " ".join(map(str, vals))))
        p = q
        if name in ("VMHalt", "VMReturn"):
            break
    return out


def main():
    data = open(sys.argv[1], "rb").read()
    rom = G.Rom(data)
    p = G.Patcher(rom)
    p.run()
    bw1 = p.game == "bw1"
    for i in sorted(p.files):
        old = G.ScriptFile(p.members[i])
        new = G.ScriptFile(p.new_members[i])
        print("== script file", i, "entries", old.orig_n, "->", len(new.entries))
        starts = set()
        for k in range(len(new.entries)):
            if k >= old.orig_n or new.entries[k] != old.entries[k] + 4 * (len(new.entries) - old.orig_n):
                starts.add(new.entries[k])
        tail0 = len(p.members[i]) + 4 * (len(new.entries) - old.orig_n)
        for k, off in enumerate(new.entries):
            if off >= tail0:
                print(" -- script %d @%04x" % (k + 1, off))
                for line in dec(p.new_members[i], off, bw1):
                    print("    " + line)
        for e in p.report["edits"]:
            if e["kind"] == "item_or_champion" and e["member"] == i:
                site = e["offset"] + 4 * (len(new.entries) - old.orig_n)
                print(" -- site %04x" % site)
                for line in dec(p.new_members[i], site, bw1, 1):
                    print("    " + line)
                tgt = int(dec(p.new_members[i], site, bw1, 1)[0].split("->")[1], 16)
                for line in dec(p.new_members[i], tgt, bw1, 12):
                    print("    " + line)
    for i in sorted(p.maps):
        t = G.MapScripts(p.new_members[i])
        print("== map scripts", i, t.entries)


if __name__ == "__main__":
    main()
