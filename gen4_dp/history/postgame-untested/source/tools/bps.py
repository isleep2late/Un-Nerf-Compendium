#!/usr/bin/env python3
import sys, zlib


def varint(n):
    out = bytearray()
    while True:
        x = n & 0x7F
        n >>= 7
        if n == 0:
            out.append(0x80 | x)
            return bytes(out)
        out.append(x)
        n -= 1


def diff_runs(src, dst, block=4096):
    n = len(dst)
    i = 0
    runs = []
    while i < n:
        j = i
        while j < n:
            e = min(j + block, n)
            if e <= len(src) and src[j:e] == dst[j:e]:
                j = e
                continue
            while j < e and j < len(src) and src[j] == dst[j]:
                j += 1
            break
        if j > i:
            runs.append((0, i, j))
            i = j
            continue
        k = i
        while k < n:
            e = min(k + 16, n)
            if e <= len(src) and src[k:e] == dst[k:e]:
                break
            k += 1
        runs.append((1, i, k))
        i = k
    return runs


def create(src, dst):
    out = bytearray(b'BPS1')
    out += varint(len(src)) + varint(len(dst)) + varint(0)
    for t, a, b in diff_runs(src, dst):
        ln = b - a
        out += varint(((ln - 1) << 2) | t)
        if t == 1:
            out += dst[a:b]
    out += (zlib.crc32(src) & 0xFFFFFFFF).to_bytes(4, 'little')
    out += (zlib.crc32(dst) & 0xFFFFFFFF).to_bytes(4, 'little')
    out += (zlib.crc32(out) & 0xFFFFFFFF).to_bytes(4, 'little')
    return bytes(out)


def apply(src, patch):
    assert patch[:4] == b'BPS1'
    p = 4

    def rd():
        nonlocal p
        data, shift = 0, 1
        while True:
            x = patch[p]
            p += 1
            data += (x & 0x7F) * shift
            if x & 0x80:
                return data
            shift <<= 7
            data += shift
    ss, ts, ms = rd(), rd(), rd()
    p += ms
    out = bytearray()
    end = len(patch) - 12
    while p < end:
        d = rd()
        t, ln = d & 3, (d >> 2) + 1
        if t == 0:
            out += src[len(out):len(out) + ln]
        elif t == 1:
            out += patch[p:p + ln]
            p += ln
        else:
            raise SystemExit('copy actions not supported by this minimal reader')
    assert len(out) == ts and (zlib.crc32(out) & 0xFFFFFFFF) == int.from_bytes(patch[-8:-4], 'little')
    return bytes(out)


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'create':
        s, d, o = sys.argv[2:5]
        open(o, 'wb').write(create(open(s, 'rb').read(), open(d, 'rb').read()))
    elif mode == 'apply':
        s, pt, o = sys.argv[2:5]
        open(o, 'wb').write(apply(open(s, 'rb').read(), open(pt, 'rb').read()))
