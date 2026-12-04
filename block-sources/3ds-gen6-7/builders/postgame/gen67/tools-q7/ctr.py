import struct, hashlib, os, sys, json

MU = 0x200
def u16(b, o): return struct.unpack_from("<H", b, o)[0]
def u32(b, o): return struct.unpack_from("<I", b, o)[0]
def u64(b, o): return struct.unpack_from("<Q", b, o)[0]
def align(x, a): return (x + a - 1) & ~(a - 1)

def blz_decompress(data):
    top = u32(data, len(data) - 8); extra = u32(data, len(data) - 4)
    out = bytearray(len(data) + extra); out[:len(data)] = data
    i = len(data) - (top >> 24); stop = len(data) - (top & 0xFFFFFF); o = len(out)
    while i > stop:
        i -= 1; flags = data[i]
        for _ in range(8):
            if i <= stop: break
            if flags & 0x80:
                i -= 2; v = data[i] | (data[i + 1] << 8)
                ln = (v >> 12) + 3; disp = (v & 0xFFF) + 3
                for _ in range(ln):
                    o -= 1; out[o] = out[o + disp]
            else:
                i -= 1; o -= 1; out[o] = data[i]
            flags = (flags << 1) & 0xFF
    return bytes(out)

class Ncch:
    def __init__(self, f, base):
        self.f = f; self.base = base
        f.seek(base); self.h = f.read(0x200)
        assert self.h[0x100:0x104] == b"NCCH", "no NCCH"
        self.tid = u64(self.h, 0x108); self.pid = u64(self.h, 0x118)
        self.version = u16(self.h, 0x112)
        self.product = self.h[0x150:0x160].rstrip(b"\0").decode()
        self.flags = self.h[0x188:0x190]
        self.nocrypto = bool(self.flags[7] & 4)
        self.exh_size = u32(self.h, 0x180)
        f.seek(base + 0x200); self.exh = f.read(0x800) if self.exh_size else b""
        self.compressed = bool(self.exh and self.exh[0xD] & 1)
        self.remaster = u16(self.exh, 0xE) if self.exh else None
        self.exefs = u32(self.h, 0x1A0) * MU; self.exefs_size = u32(self.h, 0x1A4) * MU
        self.romfs = u32(self.h, 0x1B0) * MU; self.romfs_size = u32(self.h, 0x1B4) * MU
        self.text = (u32(self.exh, 0x10), u32(self.exh, 0x18), u32(self.exh, 0x1C)) if self.exh else None
        self.ro = (u32(self.exh, 0x20), u32(self.exh, 0x28), u32(self.exh, 0x2C)) if self.exh else None
        self.data = (u32(self.exh, 0x30), u32(self.exh, 0x38), u32(self.exh, 0x3C)) if self.exh else None
        self.bss = u32(self.exh, 0x3C) if self.exh else None
        self.appname = self.exh[:8].rstrip(b"\0").decode("latin-1") if self.exh else None
        self.deps = [u64(self.exh, 0x40 + 8 * i) for i in range(48) if self.exh and u64(self.exh, 0x40 + 8 * i)]
        self.savesize = u64(self.exh, 0x1C0) if self.exh else None

    def exefs_entries(self):
        self.f.seek(self.base + self.exefs); hd = self.f.read(0x200)
        out = []
        for i in range(10):
            nm = hd[i * 16:i * 16 + 8].rstrip(b"\0").decode("ascii")
            if nm: out.append((nm, u32(hd, i * 16 + 8), u32(hd, i * 16 + 12)))
        return out

    def exefs_file(self, name):
        for nm, off, sz in self.exefs_entries():
            if nm == name:
                self.f.seek(self.base + self.exefs + 0x200 + off); return self.f.read(sz)
        return None

    def code(self):
        raw = self.exefs_file(".code")
        return blz_decompress(raw) if self.compressed else raw, raw

class RomFS:
    def __init__(self, f, base):
        self.f = f; self.base = base
        f.seek(base); iv = f.read(0x60)
        assert iv[:4] == b"IVFC", "no IVFC"
        self.master_size = u32(iv, 8)
        lv = [(u64(iv, 0x0C + 0x18 * k + 8), 1 << u32(iv, 0x0C + 0x18 * k + 16)) for k in range(3)]
        (self.l1_size, self.b1), (self.l2_size, self.b2), (self.l3_size, self.b3) = lv
        self.l3 = base + align(0x60 + self.master_size, self.b3)
        f.seek(self.l3); hh = struct.unpack("<10I", f.read(0x28))
        self.dmo, self.dml, self.fmo, self.fml, self.fdo = hh[3], hh[4], hh[7], hh[8], hh[9]

    def files(self):
        f = self.f
        f.seek(self.l3 + self.dmo); dm = f.read(self.dml)
        f.seek(self.l3 + self.fmo); fm = f.read(self.fml)
        out = {}
        def walk(doff, prefix):
            fo = u32(dm, doff + 0xC)
            while fo != 0xFFFFFFFF:
                n = u32(fm, fo + 0x1C)
                out[prefix + fm[fo + 0x20:fo + 0x20 + n].decode("utf-16le")] = (self.l3 + self.fdo + u64(fm, fo + 8), u64(fm, fo + 0x10))
                fo = u32(fm, fo + 4)
            co = u32(dm, doff + 8)
            while co != 0xFFFFFFFF:
                n = u32(dm, co + 0x14)
                walk(co, prefix + dm[co + 0x18:co + 0x18 + n].decode("utf-16le") + "/")
                co = u32(dm, co + 4)
        walk(0, "")
        return out

    def read(self, ent):
        self.f.seek(ent[0]); return self.f.read(ent[1])

class Image:
    def __init__(self, path):
        self.f = open(path, "rb")
        h = self.f.read(0x200)
        assert h[0x100:0x104] == b"NCSD", "not NCSD"
        self.parts = [(u32(h, 0x120 + 8 * i) * MU, u32(h, 0x124 + 8 * i) * MU) for i in range(8)]
        self.media_size = u32(h, 0x104) * MU
        self.media_id = u64(h, 0x108)
        self.ncch = Ncch(self.f, self.parts[0][0])
        self.romfs = RomFS(self.f, self.parts[0][0] + self.ncch.romfs)
        self.f.seek(0x1000); self.card_info = self.f.read(0x200)
