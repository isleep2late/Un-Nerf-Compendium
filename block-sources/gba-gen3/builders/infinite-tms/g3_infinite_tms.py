import hashlib, re, struct, sys

TM01 = bytes([0xCE, 0xC7, 0xA1, 0xA2, 0xFF])
ITEM_SIZE = 44
IMPORTANCE = 24


def bl_target(d, o):
    a, b = struct.unpack_from("<HH", d, o)
    if a >> 11 != 0x1E or b >> 11 != 0x1F:
        return None
    off = ((a & 0x7FF) << 12) | ((b & 0x7FF) << 1)
    if off & 0x400000:
        off -= 0x800000
    return o + 4 + off


def sites(d):
    out = []
    for m in re.finditer(rb"\xA9[\x20-\x27][\x40-\x7F]\x00", bytes(d[:0x200000]), re.S):
        o = m.start()
        if o % 2:
            continue
        for k in range(2, 5):
            j = struct.unpack_from("<H", d, o + 2 * k)[0]
            if j >> 8 in (0xD8, 0xE0):
                bh = o + 2 * k
                for q in range(1, 5):
                    if struct.unpack_from("<H", d, bh + 2 * q)[0] == 0x2101:
                        t = bl_target(d, bh + 2 * q + 2)
                        if t is not None:
                            out.append((bh, t))
    return out


def tm_table(d):
    hits = []
    for m in re.finditer(re.escape(TM01), bytes(d)):
        h = m.start()
        if struct.unpack_from("<H", d, h + 14)[0] == 289 and d[h + 26] in (3, 4):
            hits.append(h)
    assert len(hits) == 1, hits
    h = hits[0]
    for i in range(50):
        e = h + ITEM_SIZE * i
        assert d[e:e + 2] == TM01[:2] and struct.unpack_from("<H", d, e + 14)[0] == 289 + i, i
    assert d[h + ITEM_SIZE * 50:h + ITEM_SIZE * 50 + 2] == bytes([0xC2, 0xC7]) and d[h + ITEM_SIZE * 50 + IMPORTANCE] == 1
    return h


def patch(inp, outp, expect):
    d = bytearray(open(inp, "rb").read())
    s = sites(d)
    targets = {t for _, t in s}
    assert len(targets) == 1 and len(s) == expect, s
    for bh, _ in s:
        assert d[bh + 1] == 0xD8 and d[bh] < 0x80
        d[bh + 1] = 0xE0
    h = tm_table(d)
    for i in range(50):
        assert d[h + ITEM_SIZE * i + IMPORTANCE] == 0
        d[h + ITEM_SIZE * i + IMPORTANCE] = 1
    open(outp, "wb").write(d)
    print(outp, "branches", " ".join("%06X" % b for b, _ in s), "RemoveBagItem %06X" % targets.pop(), "TM table %06X" % h, hashlib.sha1(d).hexdigest())


if __name__ == "__main__":
    patch(sys.argv[1], sys.argv[2], int(sys.argv[3]))
