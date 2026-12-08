import struct


class Rom:
    def __init__(self, path):
        self.path = path
        self.data = bytearray(open(path, "rb").read())
        h = self.data
        self.fnt_off, self.fnt_size, self.fat_off, self.fat_size = struct.unpack_from("<IIII", h, 0x40)
        self.paths = {}
        self._walk(0xF000, "")

    def _walk(self, dir_id, prefix):
        d = self.data
        base = self.fnt_off + (dir_id & 0xFFF) * 8
        sub_off, first_id, _ = struct.unpack_from("<IHH", d, base)
        p = self.fnt_off + sub_off
        fid = first_id
        while True:
            b = d[p]
            p += 1
            if b == 0:
                break
            n = b & 0x7F
            name = d[p:p + n].decode("latin-1")
            p += n
            if b & 0x80:
                sub = struct.unpack_from("<H", d, p)[0]
                p += 2
                self._walk(sub, prefix + name + "/")
            else:
                self.paths[prefix + name] = fid
                fid += 1

    def span(self, fid):
        return struct.unpack_from("<II", self.data, self.fat_off + fid * 8)

    def read(self, path):
        s, e = self.span(self.paths[path])
        return bytes(self.data[s:e])

    def write(self, path, blob):
        self.write_fid(self.paths[path], blob)

    def write_fid(self, fid, blob):
        s, e = self.span(fid)
        nxt = min((st for st, _ in (self.span(i) for i in range(self.fat_size // 8)) if st >= e), default=len(self.data))
        if s + len(blob) > nxt:
            used = struct.unpack_from("<I", self.data, 0x80)[0]
            limit = struct.unpack_from("<H", self.data, 0x90)[0] * 0x80000 or len(self.data)
            s = (used + 0x1FF) & ~0x1FF
            assert s + len(blob) <= limit, "no room before the DSi region"
            if s + len(blob) > len(self.data):
                self.data.extend(b"\xff" * (s + len(blob) - len(self.data)))
            self.data[s:s + len(blob)] = blob
            struct.pack_into("<I", self.data, 0x80, s + len(blob))
        else:
            self.data[s:s + len(blob)] = blob
        struct.pack_into("<II", self.data, self.fat_off + fid * 8, s, s + len(blob))
        struct.pack_into("<H", self.data, 0x15E, crc16(self.data[:0x15E]))

    def save(self, path):
        open(path, "wb").write(self.data)


def crc16(buf):
    crc = 0xFFFF
    for b in buf:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc


def narc_unpack(blob):
    assert blob[:4] == b"NARC"
    p = 0x10
    assert blob[p:p + 4] == b"BTAF"
    size, n = struct.unpack_from("<IH", blob, p + 4)
    spans = [struct.unpack_from("<II", blob, p + 12 + 8 * i) for i in range(n)]
    p += size
    assert blob[p:p + 4] == b"BTNF"
    p += struct.unpack_from("<I", blob, p + 4)[0]
    assert blob[p:p + 4] == b"GMIF"
    img = p + 8
    return [blob[img + s:img + e] for s, e in spans]


def narc_pack(files):
    fat = b"".join(struct.pack("<II", 0, 0) for _ in files)
    img = bytearray()
    ents = []
    for f in files:
        s = len(img)
        img += f
        ents.append((s, s + len(f)))
        while len(img) % 4:
            img += b"\xff"
    btaf = b"BTAF" + struct.pack("<IHH", 12 + 8 * len(files), len(files), 0) + b"".join(struct.pack("<II", *e) for e in ents)
    btnf = b"BTNF" + struct.pack("<IIHH", 16, 4, 0, 1)
    gmif = b"GMIF" + struct.pack("<I", 8 + len(img)) + bytes(img)
    total = 16 + len(btaf) + len(btnf) + len(gmif)
    return b"NARC" + struct.pack("<HHIHH", 0xFFFE, 0x0100, total, 16, 3) + btaf + btnf + gmif
