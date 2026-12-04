import struct
import zlib


def num(n):
    out = bytearray()
    while True:
        x = n & 0x7F
        n >>= 7
        if n == 0:
            out.append(0x80 | x)
            return bytes(out)
        out.append(x)
        n -= 1


def read_num(b, p):
    data = 0
    shift = 1
    while True:
        x = b[p]
        p += 1
        data += (x & 0x7F) * shift
        if x & 0x80:
            return data, p
        shift <<= 7
        data += shift


def make(source, target, plan):
    out = bytearray(b"BPS1")
    out += num(len(source)) + num(len(target)) + num(0)
    src_rel = 0
    tpos = 0
    for t, n, so, blob in plan:
        assert t == tpos
        if n == 0:
            continue
        if blob is not None:
            k = 0
            while k < n:
                m = min(n - k, 1 << 20)
                out += num(((m - 1) << 2) | 1) + blob[k:k + m]
                k += m
        elif so == t:
            out += num(((n - 1) << 2) | 0)
        else:
            d = so - src_rel
            out += num(((n - 1) << 2) | 2)
            out += num((abs(d) << 1) | (1 if d < 0 else 0))
            src_rel = so + n
        tpos += n
    assert tpos == len(target)
    out += struct.pack("<II", zlib.crc32(source) & 0xFFFFFFFF, zlib.crc32(target) & 0xFFFFFFFF)
    out += struct.pack("<I", zlib.crc32(bytes(out)) & 0xFFFFFFFF)
    return bytes(out)


def apply(source, patch):
    assert patch[:4] == b"BPS1"
    p = 4
    ss, p = read_num(patch, p)
    ts, p = read_num(patch, p)
    ms, p = read_num(patch, p)
    assert ss == len(source) and ms == 0
    end = len(patch) - 12
    scrc, tcrc, pcrc = struct.unpack_from("<III", patch, end)
    if zlib.crc32(source) & 0xFFFFFFFF != scrc:
        raise ValueError("source crc")
    if zlib.crc32(patch[:end + 8]) & 0xFFFFFFFF != pcrc:
        raise ValueError("patch crc")
    out = bytearray(ts)
    o = 0
    srel = 0
    trel = 0
    while p < end:
        d, p = read_num(patch, p)
        cmd = d & 3
        ln = (d >> 2) + 1
        if cmd == 0:
            out[o:o + ln] = source[o:o + ln]
        elif cmd == 1:
            out[o:o + ln] = patch[p:p + ln]
            p += ln
        elif cmd == 2:
            v, p = read_num(patch, p)
            srel += -(v >> 1) if v & 1 else (v >> 1)
            out[o:o + ln] = source[srel:srel + ln]
            srel += ln
        else:
            v, p = read_num(patch, p)
            trel += -(v >> 1) if v & 1 else (v >> 1)
            for k in range(ln):
                out[o + k] = out[trel]
                trel += 1
        o += ln
    if o != ts or zlib.crc32(out) & 0xFFFFFFFF != tcrc:
        raise ValueError("target crc")
    return bytes(out)
