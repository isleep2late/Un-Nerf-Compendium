import hashlib
import os
import re
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', 'exclusives-gen4'), os.path.join(HERE, '..', 'pcevents4', 'tools')]
from x4lib import header, u16, u32, bl, bl_target, file_id, file_span, read_file, arm9_plain, find_arena, compile_cave, install_cave, fix_header_crc, ITCM


def sha1(b):
    return hashlib.sha1(bytes(b)).hexdigest()


def narc_parse(b):
    hl = u16(b, 0xC)
    if b[:4] != b'NARC' or b[hl:hl + 4] != b'BTAF':
        raise SystemExit('not a NARC')
    bt = hl + u32(b, hl + 4)
    n = u16(b, hl + 8)
    gm = bt + u32(b, bt + 4)
    if b[bt:bt + 4] != b'BTNF' or b[gm:gm + 4] != b'GMIF':
        raise SystemExit('unexpected NARC layout')
    return [bytes(b[gm + 8 + s:gm + 8 + e]) for s, e in (struct.unpack_from('<II', b, hl + 12 + 8 * i) for i in range(n))]


def narc_build(orig, files):
    hl = u16(orig, 0xC)
    bt = hl + u32(orig, hl + 4)
    gm = bt + u32(orig, bt + 4)
    body = bytearray()
    spans = []
    for f in files:
        while len(body) % 4:
            body += b'\xff'
        spans.append((len(body), len(body) + len(f)))
        body += f
    while len(body) % 4:
        body += b'\xff'
    out = bytearray(orig[:hl + 12])
    for s, e in spans:
        out += struct.pack('<II', s, e)
    out += orig[bt:gm]
    out += b'GMIF' + struct.pack('<I', 8 + len(body)) + bytes(body)
    struct.pack_into('<I', out, hl + 4, 12 + 8 * len(files))
    struct.pack_into('<H', out, hl + 8, len(files))
    struct.pack_into('<I', out, 8, len(out))
    if narc_parse(bytes(out)) != list(files):
        raise SystemExit('NARC rebuild check failed')
    return bytes(out)


def replace_file(d, path, data):
    h = header(d)
    fid = file_id(d, path)
    s, e = file_span(d, fid)
    fat = h['fat']
    starts = [u32(d, fat + 8 * i) for i in range(h['fat_size'] // 8) if i != fid and u32(d, fat + 8 * i + 4) > u32(d, fat + 8 * i)]
    starts += [h['ovt9'], h['fnt'], h['fat'], u32(d, 0x58), u32(d, 0x30), u32(d, 0x68), h['arm9_off']]
    nxt = min([x for x in starts if x >= e] + [u32(d, 0x80)])
    if s + len(data) <= nxt:
        d[s:e] = b'\xff' * (e - s)
        d[s:s + len(data)] = data
        struct.pack_into('<II', d, fat + 8 * fid, s, s + len(data))
        return 'in place'
    used = u32(d, 0x80)
    dst = (used + 0x1FF) & ~0x1FF
    if dst + len(data) > len(d) or set(d[used:dst + len(data)]) - {0xFF, 0x00}:
        raise SystemExit('no free room at the ROM end for %s' % path)
    d[dst:dst + len(data)] = data
    d[s:e] = b'\xff' * (e - s)
    struct.pack_into('<II', d, fat + 8 * fid, dst, dst + len(data))
    struct.pack_into('<I', d, 0x80, dst + len(data))
    return 'moved to 0x%X' % dst


def msg_decode(b):
    n, seed = struct.unpack_from('<HH', b, 0)
    out = []
    for i in range(n):
        k = (seed * 0x2FD * (i + 1)) & 0xFFFF
        k2 = k | (k << 16)
        off, ln = struct.unpack_from('<II', b, 4 + 8 * i)
        off ^= k2
        ln ^= k2
        key = (0x91BD3 * (i + 1)) & 0xFFFF
        s = []
        for j in range(ln):
            s.append(u16(b, off + 2 * j) ^ key)
            key = (key + 0x493D) & 0xFFFF
        out.append(s)
    return seed, out


def msg_encode(seed, lines):
    n = len(lines)
    head = bytearray(struct.pack('<HH', n, seed))
    body = bytearray()
    base = 4 + 8 * n
    for i, s in enumerate(lines):
        k = (seed * 0x2FD * (i + 1)) & 0xFFFF
        k2 = k | (k << 16)
        head += struct.pack('<II', (base + len(body)) ^ k2, len(s) ^ k2)
        key = (0x91BD3 * (i + 1)) & 0xFFFF
        for c in s:
            body += struct.pack('<H', c ^ key)
            key = (key + 0x493D) & 0xFFFF
    return bytes(head + body)


CHARS = {' ': 0x1DE, '!': 0x1AB, '?': 0x1AC, ',': 0x1AD, '.': 0x1AE, '’': 0x1B3, 'é': 0x188, '\n': 0xE000}
for i in range(26):
    CHARS[chr(65 + i)] = 0x12B + i
    CHARS[chr(97 + i)] = 0x145 + i
for i in range(10):
    CHARS[chr(48 + i)] = 0x121 + i


def text(t):
    out = []
    i = 0
    while i < len(t):
        if t[i] == '{':
            j = t.index('}', i)
            if t[i + 1:j] == 'KEEP':
                out += [0xFFFE, 0x200, 1, 0]
                i = j + 1
                continue
            m = re.match(r'STRVAR_1 (\d+), (\d+), (\d+)$', t[i + 1:j])
            if not m:
                raise SystemExit('bad text code %s' % t[i:j + 1])
            a, b, c = (int(x) for x in m.groups())
            out += [0xFFFE, 0x100 | a, 2, b, c]
            i = j + 1
            continue
        out.append(CHARS[t[i]])
        i += 1
    return out + [0xFFFF]


class Rom:
    def __init__(self, data):
        self.d = bytearray(data)
        self.h = header(self.d)
        self.code = self.h['code']
        self.narcs = {}
        self.log = []

    def narc(self, path):
        if path not in self.narcs:
            orig = read_file(self.d, path)
            self.narcs[path] = (orig, narc_parse(orig))
        return self.narcs[path][1]

    def member(self, path, i):
        return self.narc(path)[i]

    def set_member(self, path, i, data):
        self.narc(path)[i] = bytes(data)

    def add_lines(self, path, bank, lines):
        files = self.narc(path)
        seed, cur = msg_decode(files[bank])
        if msg_encode(seed, cur) != files[bank]:
            raise SystemExit('message bank %d does not round-trip' % bank)
        ids = []
        for t in lines:
            enc = text(t)
            if enc in cur:
                ids.append(cur.index(enc))
            else:
                cur.append(enc)
                ids.append(len(cur) - 1)
        files[bank] = msg_encode(seed, cur)
        return ids

    def line(self, path, bank, i):
        return msg_decode(self.narc(path)[bank])[1][i]

    def commit_narcs(self):
        for path, (orig, files) in sorted(self.narcs.items()):
            new = narc_build(orig, files)
            if new != orig:
                self.log.append('%s: %s' % (path, replace_file(self.d, path, new)))
        self.narcs = {}


def overlay_entry(d, n):
    h = header(d)
    e = h['ovt9'] + 32 * n
    ovid, ram, size, bss, sinit, send, fid, flag = struct.unpack_from('<8I', d, e)
    if ovid != n:
        raise SystemExit('overlay table mismatch')
    s, en = file_span(d, fid)
    return dict(ram=ram, size=size, flag=flag, off=s, end=en, fid=fid, entry=e)
