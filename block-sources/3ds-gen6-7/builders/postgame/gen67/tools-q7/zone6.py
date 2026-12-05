import struct

from amx3ds import (I, L, Prog, Script, fnv, lz11_compress, lz11_decompress, mini_pack, mini_unpack,
                    script_add_native, u16, u32)


class Zone6:
    def __init__(self, raw):
        self.ident, self.files = mini_unpack(lz11_decompress(raw), "ZO")
        f = self.files[1]
        ln = u32(f, 0)
        self.counts = list(f[4:12])
        self.ents = bytearray(f[12:ln + 4])
        self.ent_script = Script(f[ln + 4:])
        self.map_script = Script(self.files[2])

    def layout(self):
        nf, nn, nw, nt1 = self.counts[0:4]
        nt2 = struct.unpack_from("<I", bytes(self.counts[4:8]), 0)[0]
        return dict(furniture=(0, nf, 0x14), npc=(nf * 0x14, nn, 0x30),
                    warp=(nf * 0x14 + nn * 0x30, nw, 0x18),
                    trigger1=(nf * 0x14 + nn * 0x30 + nw * 0x18, nt1, 0x18),
                    trigger2=(nf * 0x14 + nn * 0x30 + nw * 0x18 + nt1 * 0x18, nt2, 0x18))

    def npc(self, npc_id):
        off, n, sz = self.layout()["npc"]
        for k in range(n):
            o = off + k * sz
            if u16(self.ents, o) == npc_id:
                return o
        raise KeyError(npc_id)

    def set_npc_script(self, npc_id, script):
        o = self.npc(npc_id)
        old = u16(self.ents, o + 0x0A)
        struct.pack_into("<H", self.ents, o + 0x0A, script)
        return old

    def add_furniture(self, script, x, y, w, h, elev):
        off, n, sz = self.layout()["furniture"]
        e = struct.pack("<HHHHHHhhI", script, 0, 0, 0, x, y, w, h, elev)
        self.ents[off + n * sz:off + n * sz] = e
        self.counts[0] += 1

    def build(self, ent_script_bytes=None, map_script_bytes=None):
        es = ent_script_bytes if ent_script_bytes is not None else self.ent_script.raw[:self.ent_script.length]
        ms = map_script_bytes if map_script_bytes is not None else self.files[2]
        body = bytes(self.counts) + bytes(self.ents)
        f1 = struct.pack("<I", len(body)) + body + es
        while len(f1) % 4:
            f1 += b"\0"
        files = list(self.files)
        files[1] = f1
        files[2] = ms
        return mini_pack("ZO", files)


def push(v):
    return I("PUSH.P.C", v) if -0x8000 <= v < 0x8000 else I("PUSH.C", v)


class Asm:
    def __init__(self, script):
        self.S = script
        self.P = Prog(script.code())
        self.cip = self.P.at.get(u32(script.header, 0x1C))
        self.pubs = [(o, self.P.at.get(u32(script.header, o))) for o in range(u32(script.header, 0x20), u32(script.header, 0x24), 8)]

    def nat(self, name, *args):
        h = name if isinstance(name, int) else fnv(name)
        idx = script_add_native(self.S, h)
        out = [push(a) if isinstance(a, int) else a for a in reversed(args)]
        out.append(I("SYSREQ.N", idx, 4 * len(args)))
        return out

    def dispatch(self, ids):
        for x in self.P.ins:
            if x.op == 0x82 and all(any(v == i for v, _ in x.crefs) for i in ids):
                return x
        raise KeyError(ids)

    def case_target(self, tbl, value):
        for v, t in tbl.crefs:
            if v == value:
                return t
        raise KeyError(value)

    def add_case(self, tbl, value, label):
        tbl.crefs = sorted(tbl.crefs + [(value, label)], key=lambda c: c[0])

    def append(self, ins):
        self.P.ins.extend(ins)

    def build(self):
        code = self.P.encode()
        if self.cip is not None:
            hd = bytearray(self.S.header)
            struct.pack_into("<I", hd, 0x1C, self.cip.pos)
            self.S.header = bytes(hd)
        if self.pubs:
            hd = bytearray(self.S.header)
            base = u32(hd, 0x20)
            for o, x in self.pubs:
                if x is None:
                    raise ValueError("public at header %#x does not start an instruction" % o)
                struct.pack_into("<I", hd, base + (o - self.pubs[0][0]), x.pos)
            self.S.header = bytes(hd)
        return self.S.build(code, self.S.data())
