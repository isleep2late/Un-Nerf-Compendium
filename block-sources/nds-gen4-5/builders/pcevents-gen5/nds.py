import struct

class Nds:
    def __init__(self, data):
        self.d = bytearray(data)
        h = self.d
        (self.fnt_off, self.fnt_len, self.fat_off, self.fat_len, self.ovt9_off, self.ovt9_len) = struct.unpack_from('<6I', h, 0x40)
        self.arm9_off, self.arm9_entry, self.arm9_ram, self.arm9_len = struct.unpack_from('<4I', h, 0x20)

    def fat(self, i):
        return struct.unpack_from('<2I', self.d, self.fat_off + 8 * i)

    def file(self, i):
        a, b = self.fat(i)
        return bytes(self.d[a:b])

    def nfiles(self):
        return self.fat_len // 8

    def overlays(self):
        out = []
        for k in range(self.ovt9_len // 32):
            out.append(list(struct.unpack_from('<8I', self.d, self.ovt9_off + 32 * k)))
        return out

    def names(self):
        res = {}
        def walk(did, prefix):
            o = self.fnt_off + 8 * (did & 0xfff)
            sub, first, _ = struct.unpack_from('<IHH', self.d, o)
            p = self.fnt_off + sub
            fid = first
            while True:
                t = self.d[p]; p += 1
                if t == 0:
                    break
                n = t & 0x7f
                name = self.d[p:p + n].decode('latin1'); p += n
                if t & 0x80:
                    sid = struct.unpack_from('<H', self.d, p)[0]; p += 2
                    walk(sid, prefix + name + '/')
                else:
                    res[prefix + name] = fid
                    fid += 1
        walk(0xf000, '')
        return res


def blz_decompress(src):
    src = bytes(src)
    enc_len_hdr, inc = struct.unpack_from('<II', src, len(src) - 8)
    hdr_len = enc_len_hdr >> 24
    enc_len = enc_len_hdr & 0xffffff
    out_len = len(src) + inc
    buf = bytearray(src) + bytearray(inc)
    start = len(src) - enc_len
    sp = len(src) - hdr_len
    dp = out_len
    while sp > start:
        sp -= 1
        flags = buf[sp]
        for _ in range(8):
            if sp <= start:
                break
            if flags & 0x80:
                sp -= 2
                v = buf[sp] | (buf[sp + 1] << 8)
                n = (v >> 12) + 3
                disp = (v & 0xfff) + 3
                for _ in range(n):
                    dp -= 1
                    buf[dp] = buf[dp + disp]
            else:
                sp -= 1
                dp -= 1
                buf[dp] = buf[sp]
            flags = (flags << 1) & 0xff
            if dp <= start:
                break
    return bytes(buf[:out_len])


def _blz_tail(raw):
    raw = bytes(raw)
    n = len(raw)
    rev = raw[::-1]
    out = bytearray()
    i = 0
    toks = []
    while i < n:
        best_l, best_d = 0, 0
        lo = max(0, i - 0x1002)
        maxl = min(18, n - i)
        if maxl >= 3:
            j = i - 3
            while j >= lo:
                l = 0
                while l < maxl and rev[j + l] == rev[i + l]:
                    l += 1
                if l > best_l:
                    best_l, best_d = l, i - j
                    if l == maxl:
                        break
                j -= 1
        if best_l >= 3:
            toks.append((best_l, best_d)); i += best_l
        else:
            toks.append(rev[i]); i += 1
    enc = bytearray()
    for k in range(0, len(toks), 8):
        grp = toks[k:k + 8]
        flag = 0
        body = bytearray()
        for b, t in enumerate(grp):
            if isinstance(t, tuple):
                flag |= 0x80 >> b
                v = ((t[0] - 3) << 12) | (t[1] - 3)
                body += bytes([v >> 8, v & 0xff])
            else:
                body.append(t)
        enc.append(flag); enc += body
    comp = bytes(enc[::-1])
    pad = (4 - len(comp) % 4) % 4
    hdr_len = 8 + pad
    enc_len = len(comp) + hdr_len
    inc = n - enc_len
    if inc <= 0 or enc_len >= 1 << 24:
        return None
    return comp + b'\xff' * pad + struct.pack('<II', enc_len | (hdr_len << 24), inc)


def blz_compress(raw):
    raw = bytes(raw)
    k = 0
    while k < len(raw):
        tail = _blz_tail(raw[k:])
        if tail is not None:
            out = raw[:k] + tail
            if len(out) < len(raw):
                try:
                    if blz_decompress(out) == raw:
                        return out
                except IndexError:
                    pass
        k += max(4, (len(raw) - k) // 64) // 4 * 4
    return None
