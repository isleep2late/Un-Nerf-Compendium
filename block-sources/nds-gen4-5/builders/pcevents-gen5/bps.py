import struct, zlib


def _rnum(b, p):
    v, s = 0, 1
    while True:
        x = b[p]; p += 1
        v += (x & 0x7f) * s
        if x & 0x80:
            return v, p
        s <<= 7
        v += s


def _wnum(v):
    out = bytearray()
    while True:
        x = v & 0x7f
        v >>= 7
        if v == 0:
            out.append(0x80 | x)
            return bytes(out)
        out.append(x)
        v -= 1


def apply(patch, src):
    assert patch[:4] == b'BPS1'
    assert zlib.crc32(patch[:-4]) == struct.unpack('<I', patch[-4:])[0]
    assert zlib.crc32(src) == struct.unpack('<I', patch[-12:-8])[0], 'source CRC mismatch'
    p = 4
    ss, p = _rnum(patch, p)
    ts, p = _rnum(patch, p)
    ms, p = _rnum(patch, p)
    p += ms
    out = bytearray(ts)
    o = sr = tr = 0
    end = len(patch) - 12
    while p < end:
        d, p = _rnum(patch, p)
        cmd, n = d & 3, (d >> 2) + 1
        if cmd == 0:
            out[o:o + n] = src[o:o + n]
        elif cmd == 1:
            out[o:o + n] = patch[p:p + n]; p += n
        elif cmd == 2:
            v, p = _rnum(patch, p)
            sr += (-1 if v & 1 else 1) * (v >> 1)
            out[o:o + n] = src[sr:sr + n]; sr += n
        else:
            v, p = _rnum(patch, p)
            tr += (-1 if v & 1 else 1) * (v >> 1)
            for k in range(n):
                out[o + k] = out[tr + k]
            tr += n
        o += n
    out = bytes(out)
    assert zlib.crc32(out) == struct.unpack('<I', patch[-8:-4])[0], 'target CRC mismatch'
    return out


def create(src, dst, blk=4096):
    body = bytearray(b'BPS1') + _wnum(len(src)) + _wnum(len(dst)) + _wnum(0)
    o, n = 0, len(dst)
    run_same = 0

    def flush_same():
        nonlocal run_same
        if run_same:
            body.extend(_wnum(((run_same - 1) << 2) | 0))
            run_same = 0

    while o < n:
        e = min(o + blk, n)
        if e <= len(src) and src[o:e] == dst[o:e]:
            run_same += e - o
            o = e
            continue
        i = o
        while i < e:
            if i < len(src) and src[i] == dst[i]:
                j = i
                while j < e and j < len(src) and src[j] == dst[j]:
                    j += 1
                run_same += j - i
                i = j
            else:
                j = i
                while j < e and not (j < len(src) and src[j] == dst[j]):
                    j += 1
                flush_same()
                body.extend(_wnum(((j - i - 1) << 2) | 1))
                body.extend(dst[i:j])
                i = j
        o = e
    flush_same()
    body += struct.pack('<II', zlib.crc32(src), zlib.crc32(dst))
    body += struct.pack('<I', zlib.crc32(bytes(body)))
    return bytes(body)
