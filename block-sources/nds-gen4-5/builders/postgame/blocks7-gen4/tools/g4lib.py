"""Shared helpers for the Gen 4 round 7 blocks: NDS file system in place, NARC, Gen 4 message banks, enum lists."""
import re, struct, os

import ndspy.fnt

PRET = '/home/gyarados/AI/pret'


def u16(d, o):
    return struct.unpack_from('<H', d, o)[0]


def u32(d, o):
    return struct.unpack_from('<I', d, o)[0]


def crc16(data):
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc


def fix_header_crc(d):
    struct.pack_into('<H', d, 0x15E, crc16(bytes(d[0:0x15E])))


def file_range(d, fid):
    return struct.unpack_from('<2I', d, u32(d, 0x48) + 8 * fid)


def fnt_id(d, path):
    fnt, fntsz = u32(d, 0x40), u32(d, 0x44)
    fid = ndspy.fnt.load(bytes(d[fnt:fnt + fntsz])).idOf(path)
    if fid is None:
        raise SystemExit('%s not found in the ROM file system' % path)
    return fid


def read_file(d, fid):
    s, e = file_range(d, fid)
    return bytes(d[s:e])


def used_end(d):
    fat, fatsz = u32(d, 0x48), u32(d, 0x4C)
    return max(file_range(d, i)[1] for i in range(fatsz // 8))


def write_in_place(d, fid, blob):
    """Same-size rewrite: no FAT change."""
    s, e = file_range(d, fid)
    if len(blob) != e - s:
        raise SystemExit('file %d: in-place rewrite changes the size (%d -> %d)' % (fid, e - s, len(blob)))
    d[s:e] = blob


def move_file(d, fid, blob, at):
    """Write blob at a fixed ROM offset (inside the 0xFF padding), blank the old place, update the FAT entry."""
    s, e = file_range(d, fid)
    if at + len(blob) > len(d):
        raise SystemExit('no room for file %d at %X' % (fid, at))
    tail = bytes(d[at:at + len(blob)])
    if tail.strip(b'\xff'):
        raise SystemExit('ROM area at %X is not padding' % at)
    d[s:e] = b'\xff' * (e - s)
    d[at:at + len(blob)] = blob
    struct.pack_into('<II', d, u32(d, 0x48) + 8 * fid, at, at + len(blob))


# ---------------- NARC ----------------
class Narc:
    def __init__(self, blob):
        self.blob = blob
        assert blob[:4] == b'NARC'
        o = u16(blob, 0x0C)
        assert blob[o:o + 4] == b'BTAF'
        btaf_size = u32(blob, o + 4)
        n = u16(blob, o + 8)
        ents = [struct.unpack_from('<II', blob, o + 12 + 8 * i) for i in range(n)]
        o2 = o + btaf_size
        assert blob[o2:o2 + 4] == b'BTNF'
        self.btnf = blob[o2:o2 + u32(blob, o2 + 4)]
        o3 = o2 + len(self.btnf)
        assert blob[o3:o3 + 4] == b'GMIF'
        img = o3 + 8
        self.files = [bytes(blob[img + a:img + b]) for a, b in ents]
        self.head = bytes(blob[:0x10])

    def build(self):
        n = len(self.files)
        btaf = bytearray(b'BTAF' + struct.pack('<IHH', 12 + 8 * n, n, 0))
        img = bytearray()
        for f in self.files:
            while len(img) % 4:
                img.append(0xFF)
            a = len(img)
            img += f
            btaf += struct.pack('<II', a, a + len(f))
        while len(img) % 4:
            img.append(0xFF)
        gmif = b'GMIF' + struct.pack('<I', 8 + len(img)) + img
        body = bytes(btaf) + self.btnf + gmif
        head = bytearray(self.head)
        struct.pack_into('<I', head, 8, 0x10 + len(body))
        return bytes(head) + body


# ---------------- Gen 4 messages ----------------
def msg_decode(blob):
    n, seed = struct.unpack_from('<HH', blob, 0)
    out = []
    for i in range(n):
        k = (seed * 0x2FD * (i + 1)) & 0xFFFF
        k32 = k | (k << 16)
        off, ln = struct.unpack_from('<II', blob, 4 + 8 * i)
        off ^= k32
        ln ^= k32
        key = (0x91BD3 * (i + 1)) & 0xFFFF
        cs = []
        for j in range(ln):
            cs.append(u16(blob, off + 2 * j) ^ key)
            key = (key + 0x493D) & 0xFFFF
        out.append(cs)
    return seed, out


def msg_encode(seed, strings):
    n = len(strings)
    tbl = bytearray()
    data = bytearray()
    off = 4 + 8 * n
    for i, cs in enumerate(strings):
        k = (seed * 0x2FD * (i + 1)) & 0xFFFF
        k32 = k | (k << 16)
        tbl += struct.pack('<II', (off + len(data)) ^ k32, len(cs) ^ k32)
        key = (0x91BD3 * (i + 1)) & 0xFFFF
        for c in cs:
            data += struct.pack('<H', c ^ key)
            key = (key + 0x493D) & 0xFFFF
    return struct.pack('<HH', n, seed) + bytes(tbl) + bytes(data)


_CHARMAP = None


def charmap():
    global _CHARMAP
    if _CHARMAP is None:
        m = {}
        for line in open(os.path.join(PRET, 'pokediamond/charmap.txt'), encoding='utf-8'):
            mm = re.match(r'^([0-9A-Fa-f]{4})=(.+)$', line.rstrip('\n'))
            if mm:
                ch = mm.group(2)
                if len(ch) == 1 and ch not in m:
                    m[ch] = int(mm.group(1), 16)
        m['\n'] = 0xE000
        _CHARMAP = m
    return _CHARMAP


def text_to_chars(s):
    cm = charmap()
    out = []
    for ch in s:
        if ch == '\f':
            out.append(0x25BC)
            continue
        if ch not in cm:
            raise SystemExit('character %r is not in the Gen 4 charmap' % ch)
        out.append(cm[ch])
    return out + [0xFFFF]


# ---------------- pret enum lists ----------------
def enum_list(path):
    vals = {}
    cur = -1
    for line in open(path, encoding='utf-8'):
        line = line.split('//')[0].strip()
        if not line:
            continue
        m = re.match(r'^(\w+)\s*=\s*(\w+)$', line)
        if m:
            x = m.group(2)
            cur = int(x, 0) if re.match(r'^(0x[0-9A-Fa-f]+|\d+)$', x) else vals[x]
            vals[m.group(1)] = cur
        else:
            cur += 1
            vals[line] = cur
    return vals


def c_defines(path):
    vals = {}
    for line in open(path, encoding='utf-8', errors='replace'):
        m = re.match(r'^\s*#define\s+(\w+)\s+\(?\s*(0x[0-9A-Fa-f]+|\d+)\s*\)?', line)
        if m:
            vals[m.group(1)] = int(m.group(2), 0)
    return vals
