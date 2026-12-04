import struct

from amx3ds import u16, u32


class LazyGarc:
    def __init__(self, f, off, size):
        self.f = f
        self.off = off
        self.size = size
        f.seek(off)
        h = f.read(0x24)
        assert h[:4] == b"CRAG"
        self.hsize = u32(h, 4)
        self.version = u16(h, 0x0A)
        self.data_off = u32(h, 0x10)
        f.seek(off)
        head = f.read(self.data_off)
        self.head = head
        self.pad = u32(head, 0x20) if self.version == 0x600 else 4
        o = self.hsize
        assert head[o:o + 4] == b"OTAF"
        count = u16(head, o + 8)
        o2 = o + u32(head, o + 4)
        assert head[o2:o2 + 4] == b"BTAF"
        self.fatb_off = o2
        p = o2 + 12
        self.entries = []
        for i in range(count):
            vec = u32(head, p)
            p += 4
            subs = []
            for b in range(32):
                if vec >> b & 1:
                    s, e, ln = struct.unpack_from("<III", head, p)
                    subs.append((b, s, e, ln))
                    p += 12
            self.entries.append((vec, subs))
        self.fimb_off = p

    def count(self):
        return len(self.entries)

    def span(self, i, sub=0):
        for b, s, e, ln in self.entries[i][1]:
            if b == sub:
                return self.data_off + s, ln, e - s
        raise KeyError((i, sub))

    def get(self, i, sub=0):
        s, ln, _ = self.span(i, sub)
        self.f.seek(self.off + s)
        return self.f.read(ln)
