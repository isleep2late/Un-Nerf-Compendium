#!/usr/bin/env python3
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from amx3ds import Garc, Script, decode, fmt, lz11_decompress, mini_unpack, u16, u32

WORK = os.path.dirname(HERE)


def zone_entities(f):
    ln = u32(f, 0)
    nf, nn, nw, nt1 = f[4], f[5], f[6], f[7]
    nt2 = u32(f, 8)
    p = 12
    ents = []
    for _ in range(nf):
        ents.append(("furniture", f[p:p + 0x14]))
        p += 0x14
    for _ in range(nn):
        ents.append(("npc", f[p:p + 0x30]))
        p += 0x30
    for _ in range(nw):
        ents.append(("warp", f[p:p + 0x18]))
        p += 0x18
    for _ in range(nt1):
        ents.append(("trigger1", f[p:p + 0x18]))
        p += 0x18
    for _ in range(nt2):
        ents.append(("trigger2", f[p:p + 0x18]))
        p += 0x18
    return ln, ents, f[ln + 4:]


def describe(kind, raw):
    if kind == "npc":
        return "npc id=%d model=%d spawnflag=%d script=%d face=%d x=%d y=%d" % (
            u16(raw, 0), u16(raw, 2), u16(raw, 8), u16(raw, 0x0A), u16(raw, 0x0C), u16(raw, 0x28), u16(raw, 0x2A))
    if kind == "furniture":
        return "furniture script=%d x=%d y=%d" % (u16(raw, 0), u16(raw, 8), u16(raw, 0x0A))
    if kind.startswith("trigger"):
        return "%s script=%d const=%d u6=%d x=%d y=%d" % (kind, u16(raw, 0), u16(raw, 4), u16(raw, 6), u16(raw, 0x0C), u16(raw, 0x0E))
    return "warp dest=%d" % u16(raw, 0)


NAT = {}
_np = os.path.join(HERE, "natnames.json")
if os.path.exists(_np):
    NAT = {int(k, 16): v for k, v in json.load(open(_np)).items()}


def natives(S):
    r = S.raw
    return [u32(r, o + 4) for o in range(u32(r, 0x24), u32(r, 0x28), 8)]


def dump_script(S, out):
    nat = natives(S)
    out.append("hdr ins=%#x mov=%#x final=%#x alloc=%#x ptr_off=%#x ptr_count=%d" % (
        S.ins_start, S.mov_start, S.final, S.alloc, S.ptr_off, S.ptr_count))
    out.append("publics " + " ".join("%d:%#x" % p for p in S.publics()))
    out.append("rawhdr " + S.header[0x1C:S.ins_start].hex())
    for ins in decode(S.code()):
        line = fmt(ins)
        if ins[1] == 0x87:
            h = nat[ins[2][0]]
            line += "   ; %s" % NAT.get(h, "%08x" % h)
        out.append(line)
    d = S.data()
    out.append("data %d words: %s" % (len(d), " ".join("%x" % w for w in d[:400])))


def main():
    game, path = sys.argv[1], sys.argv[2]
    src = sys.argv[3] if len(sys.argv) > 3 else os.path.join(WORK, "romfs-q5", game, path)
    G = Garc(open(src, "rb").read())
    od = os.path.join(WORK, "romfs-q5", "dis", game)
    os.makedirs(od, exist_ok=True)
    for i in range(G.count()):
        raw = G.get(i)
        if raw[:1] != b"\x11":
            continue
        d = lz11_decompress(raw)
        if d[:2] != b"ZO":
            continue
        _, files = mini_unpack(d)
        out = ["zone %d zd=%s" % (i, files[0][:0x20].hex())]
        ln, ents, sc = zone_entities(files[1])
        for k, (kind, r) in enumerate(ents):
            out.append("ent %d %s" % (k, describe(kind, r)))
        out.append("== entity script")
        dump_script(Script(sc), out)
        out.append("== map script")
        dump_script(Script(files[2]), out)
        open(os.path.join(od, "%03d.txt" % i), "w").write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
