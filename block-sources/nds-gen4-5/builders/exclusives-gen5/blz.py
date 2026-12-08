import struct


def decompress(data):
    data = bytearray(data)
    hdr_len = data[-5]
    enc_len = struct.unpack_from("<I", data, len(data) - 8)[0] & 0xFFFFFF
    inc_len = struct.unpack_from("<I", data, len(data) - 4)[0]
    pak_len = len(data) - enc_len
    raw = bytearray(len(data) + inc_len)
    raw[:pak_len] = data[:pak_len]
    src = len(data) - hdr_len
    dst = len(raw)
    stop = pak_len
    while src > stop:
        src -= 1
        flags = data[src]
        for _ in range(8):
            if src <= stop:
                break
            if flags & 0x80:
                src -= 2
                pos = struct.unpack_from("<H", data, src)[0]
                n = (pos >> 12) + 3
                pos = (pos & 0xFFF) + 3
                for _ in range(n):
                    dst -= 1
                    raw[dst] = raw[dst + pos]
            else:
                src -= 1
                dst -= 1
                raw[dst] = data[src]
            flags = (flags << 1) & 0xFF
    assert dst == pak_len, (dst, pak_len)
    return bytes(raw)


def _tokens(o):
    n = len(o)
    head = {}
    prev = [-1] * n
    toks = []
    i = 0

    def insert(k):
        if k + 2 < n:
            key = o[k:k + 3]
            prev[k] = head.get(key, -1)
            head[key] = k

    while i < n:
        best, bd = 0, 0
        if i + 2 < n:
            j = head.get(o[i:i + 3], -1)
            tries = 0
            while j >= 0 and i - j <= 0x1002 and tries < 256:
                d = i - j
                if d >= 3:
                    m = 3
                    lim = min(18, n - i)
                    while m < lim and o[j + m] == o[i + m]:
                        m += 1
                    if m > best:
                        best, bd = m, d
                        if m == 18:
                            break
                j = prev[j]
                tries += 1
        if best >= 3:
            toks.append((best, bd))
            for k in range(i, i + best):
                insert(k)
            i += best
        else:
            toks.append(o[i])
            insert(i)
            i += 1
    return toks


def _encode(o):
    toks = _tokens(o)
    s = bytearray()
    for b in range(0, len(toks), 8):
        grp = toks[b:b + 8]
        flags = 0
        body = bytearray()
        for k, t in enumerate(grp):
            if isinstance(t, tuple):
                flags |= 0x80 >> k
                v = ((t[0] - 3) << 12) | (t[1] - 3)
                body += bytes([v >> 8, v & 0xFF])
            else:
                body.append(t)
        s.append(flags)
        s += body
    return bytes(s)


def compress(data):
    data = bytes(data)
    for pak in range(0, len(data), 0x400):
        s = _encode(data[pak:][::-1])
        enc = s[::-1]
        pad = (-(pak + len(enc))) % 4
        hdr = 8 + pad
        blob = data[:pak] + enc + b"\xff" * pad
        enc_len = len(enc) + hdr
        inc = len(data) - (len(blob) + 8)
        if inc <= 0:
            return None
        blob += struct.pack("<II", enc_len | (hdr << 24), inc)
        try:
            if _safe(blob) and decompress(blob) == data:
                return blob
        except AssertionError:
            pass
    return None


def _safe(data):
    hdr_len = data[-5]
    enc_len = struct.unpack_from("<I", data, len(data) - 8)[0] & 0xFFFFFF
    inc_len = struct.unpack_from("<I", data, len(data) - 4)[0]
    stop = len(data) - enc_len
    src = len(data) - hdr_len
    dst = len(data) + inc_len
    while src > stop:
        src -= 1
        flags = data[src]
        for _ in range(8):
            if src <= stop:
                break
            if flags & 0x80:
                src -= 2
                pos = struct.unpack_from("<H", data, src)[0]
                dst -= (pos >> 12) + 3
            else:
                src -= 1
                dst -= 1
            if dst < src:
                return False
            flags = (flags << 1) & 0xFF
    return True
