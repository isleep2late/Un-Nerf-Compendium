#!/usr/bin/env python3
import struct


def crc16(data):
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            if crc & 1:
                crc = (crc >> 1) ^ 0xA001
            else:
                crc >>= 1
    return crc


class Rom:
    def __init__(self, data):
        self.data = bytearray(data)
        h = self.data
        self.fnt_off, self.fnt_size, self.fat_off, self.fat_size = struct.unpack_from('<IIII', h, 0x40)
        self.count = self.fat_size // 8

    def fat(self, fid):
        return struct.unpack_from('<II', self.data, self.fat_off + 8 * fid)

    def set_fat(self, fid, start, end):
        struct.pack_into('<II', self.data, self.fat_off + 8 * fid, start, end)

    def paths(self):
        out = {}
        d = self.data
        base = self.fnt_off

        def walk(dir_id, prefix):
            sub, first, _ = struct.unpack_from('<IHH', d, base + 8 * (dir_id & 0xFFF))
            p = base + sub
            fid = first
            while True:
                t = d[p]
                p += 1
                if t == 0:
                    break
                n = t & 0x7F
                name = bytes(d[p:p + n]).decode('latin-1')
                p += n
                if t & 0x80:
                    child = struct.unpack_from('<H', d, p)[0]
                    p += 2
                    walk(child, prefix + name + '/')
                else:
                    out[prefix + name] = fid
                    fid += 1
        walk(0xF000, '')
        return out

    def file_id(self, path):
        return self.paths()[path]

    def read(self, fid):
        s, e = self.fat(fid)
        return bytes(self.data[s:e])

    def used_end(self):
        m = 0
        for i in range(self.count):
            s, e = self.fat(i)
            m = max(m, e)
        for o in (0x50, 0x58):
            off, size = struct.unpack_from('<II', self.data, o)
            if size:
                m = max(m, off + size)
        return max(m, struct.unpack_from('<I', self.data, 0x80)[0])

    def replace(self, fid, blob):
        s, e = self.fat(fid)
        nxt = None
        for i in range(self.count):
            si, ei = self.fat(i)
            if si >= e and (nxt is None or si < nxt) and i != fid:
                nxt = si
        limit = nxt if nxt is not None else len(self.data)
        if s + len(blob) <= limit:
            self.data[s:s + len(blob)] = blob
            if s + len(blob) < e:
                self.data[s + len(blob):e] = b'\xff' * (e - s - len(blob))
            self.set_fat(fid, s, s + len(blob))
            return 'inplace', s
        start = (self.used_end() + 0x1FF) & ~0x1FF
        end = start + len(blob)
        if end > len(self.data):
            raise SystemExit('ndsfs: no room at the end of the ROM image for file %d (%d bytes)' % (fid, len(blob)))
        tail = self.data[start:end]
        if any(b != 0xFF for b in tail) and any(b != 0x00 for b in tail):
            raise SystemExit('ndsfs: the ROM tail at 0x%X is not padding' % start)
        self.data[s:e] = b'\xff' * (e - s)
        self.data[start:end] = blob
        self.set_fat(fid, start, end)
        used = struct.unpack_from('<I', self.data, 0x80)[0]
        if end > used:
            struct.pack_into('<I', self.data, 0x80, end)
            struct.pack_into('<H', self.data, 0x15E, crc16(self.data[0:0x15E]))
        return 'moved', start


class Narc:
    def __init__(self, blob):
        assert blob[0:4] == b'NARC', 'not a NARC'
        hsize = struct.unpack_from('<H', blob, 0x0C)[0]
        p = hsize
        assert blob[p:p + 4] == b'BTAF'
        btaf_size, n = struct.unpack_from('<IH', blob, p + 4)
        ents = [struct.unpack_from('<II', blob, p + 12 + 8 * i) for i in range(n)]
        p += btaf_size
        assert blob[p:p + 4] == b'BTNF'
        btnf_size = struct.unpack_from('<I', blob, p + 4)[0]
        self.btnf = bytes(blob[p:p + btnf_size])
        p += btnf_size
        assert blob[p:p + 4] == b'GMIF'
        gbase = p + 8
        self.header = bytes(blob[0:hsize])
        self.files = [bytes(blob[gbase + s:gbase + e]) for s, e in ents]
        pad = 0xFF
        for i in range(len(ents) - 1):
            gap = blob[gbase + ents[i][1]:gbase + ents[i + 1][0]]
            if gap:
                pad = gap[0]
                break
        self.pad = pad

    def build(self):
        offs = []
        gm = bytearray()
        for f in self.files:
            s = len(gm)
            gm += f
            offs.append((s, s + len(f)))
            while len(gm) % 4:
                gm.append(self.pad)
        btaf = bytearray(b'BTAF' + struct.pack('<IHH', 12 + 8 * len(self.files), len(self.files), 0))
        for s, e in offs:
            btaf += struct.pack('<II', s, e)
        gmif = b'GMIF' + struct.pack('<I', 8 + len(gm)) + bytes(gm)
        body = bytes(btaf) + self.btnf + gmif
        hdr = bytearray(self.header)
        struct.pack_into('<I', hdr, 8, len(hdr) + len(body))
        return bytes(hdr) + body
