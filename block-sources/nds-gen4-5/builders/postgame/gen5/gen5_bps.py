#!/usr/bin/env python3
import argparse
import bisect
import hashlib
import sys
import zlib

import numpy as np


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


def crc(b):
    return zlib.crc32(b) & 0xFFFFFFFF


def runs(src, dst, merge=8):
    n = len(dst)
    m = min(len(src), n)
    a = np.frombuffer(src, dtype=np.uint8, count=m)
    b = np.frombuffer(dst, dtype=np.uint8, count=m)
    diff = np.flatnonzero(a != b)
    spans = []
    if len(diff):
        brk = np.flatnonzero(np.diff(diff) > merge)
        starts = np.concatenate(([diff[0]], diff[brk + 1]))
        ends = np.concatenate((diff[brk], [diff[-1]])) + 1
        spans = list(zip(starts.tolist(), ends.tolist()))
    if n > m:
        if spans and spans[-1][1] >= m - merge:
            spans[-1] = (spans[-1][0], n)
        else:
            spans.append((m, n))
    out = []
    pos = 0
    for s, e in spans:
        if s > pos:
            out.append((0, pos, s))
        out.append((1, s, e))
        pos = e
    if pos < n:
        out.append((0, pos, n))
    return out


def create(src, dst, meta=b""):
    out = bytearray(b"BPS1")
    out += varint(len(src)) + varint(len(dst)) + varint(len(meta)) + meta
    for t, a, b in runs(src, dst):
        ln = b - a
        while ln:
            k = min(ln, 1 << 24)
            out += varint(((k - 1) << 2) | t)
            if t == 1:
                out += dst[a:a + k]
            a += k
            ln -= k
    out += crc(src).to_bytes(4, "little")
    out += crc(dst).to_bytes(4, "little")
    out += crc(out).to_bytes(4, "little")
    return bytes(out)


class BpsError(Exception):
    pass


def apply(src, patch):
    if patch[:4] != b"BPS1":
        raise BpsError("not a BPS patch")
    if crc(patch[:-4]) != int.from_bytes(patch[-4:], "little"):
        raise BpsError("patch checksum mismatch")
    want_src = int.from_bytes(patch[-12:-8], "little")
    if crc(src) != want_src:
        raise BpsError("source CRC32 %08X, patch wants %08X" % (crc(src), want_src))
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
    if ss != len(src):
        raise BpsError("source size %d, patch wants %d" % (len(src), ss))
    p += ms
    out = bytearray(ts)
    op = 0
    sr = 0
    tr = 0
    end = len(patch) - 12
    while p < end:
        d = rd()
        t, ln = d & 3, (d >> 2) + 1
        if t == 0:
            out[op:op + ln] = src[op:op + ln]
            op += ln
        elif t == 1:
            out[op:op + ln] = patch[p:p + ln]
            p += ln
            op += ln
        else:
            v = rd()
            delta = (-1 if v & 1 else 1) * (v >> 1)
            if t == 2:
                sr += delta
                out[op:op + ln] = src[sr:sr + ln]
                sr += ln
                op += ln
            else:
                tr += delta
                if tr + ln <= op:
                    out[op:op + ln] = out[tr:tr + ln]
                else:
                    for i in range(ln):
                        out[op + i] = out[tr + i]
                tr += ln
                op += ln
    if op != ts:
        raise BpsError("wrote %d bytes, patch says %d" % (op, ts))
    if crc(out) != int.from_bytes(patch[-8:-4], "little"):
        raise BpsError("target CRC32 mismatch")
    return bytes(out)


def segments(patch):
    if patch[:4] != b"BPS1":
        raise BpsError("not a BPS patch")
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
    op = sr = tr = 0
    segs = []
    end = len(patch) - 12
    while p < end:
        d = rd()
        t, ln = d & 3, (d >> 2) + 1
        if t == 0:
            segs.append((op, ln, "src", op))
        elif t == 1:
            segs.append((op, ln, "lit", None))
            p += ln
        else:
            v = rd()
            delta = (-1 if v & 1 else 1) * (v >> 1)
            if t == 2:
                sr += delta
                segs.append((op, ln, "src", sr))
                sr += ln
            else:
                tr += delta
                segs.append((op, ln, "lit", None))
                tr += ln
        op += ln
    return ss, ts, segs


def compose(p1, src, mid, dst, meta=b""):
    ss, ts, segs = segments(p1)
    if ss != len(src) or ts != len(mid):
        raise BpsError("first patch does not match the source and middle images")
    starts = [s[0] for s in segs]
    ops = []

    def add(kind, at, ln, so=None):
        if ops and ops[-1][0] == kind and ops[-1][1] + ops[-1][2] == at and (
                kind == "lit" or ops[-1][3] + ops[-1][2] == so):
            ops[-1][2] += ln
        else:
            ops.append([kind, at, ln, so])

    for t, a, b in runs(mid, dst):
        if t == 1:
            add("lit", a, b - a)
            continue
        x = a
        i = bisect.bisect_right(starts, x) - 1
        while x < b:
            s0, ln, kind, so = segs[i]
            e = min(b, s0 + ln)
            if kind == "src":
                add("src", x, e - x, so + (x - s0))
            else:
                add("lit", x, e - x)
            x = e
            i += 1
    out = bytearray(b"BPS1")
    out += varint(len(src)) + varint(len(dst)) + varint(len(meta)) + meta
    rel = 0
    for kind, at, ln, so in ops:
        while ln:
            k = min(ln, 1 << 24)
            if kind == "lit":
                out += varint(((k - 1) << 2) | 1) + dst[at:at + k]
            elif so == at:
                out += varint(((k - 1) << 2) | 0)
            else:
                out += varint(((k - 1) << 2) | 2)
                delta = so - rel
                out += varint((abs(delta) << 1) | (1 if delta < 0 else 0))
                rel = so + k
            at += k
            if so is not None:
                so += k
            ln -= k
    out += crc(src).to_bytes(4, "little")
    out += crc(dst).to_bytes(4, "little")
    out += crc(out).to_bytes(4, "little")
    return bytes(out)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="mode", required=True)
    c = sub.add_parser("create")
    c.add_argument("source")
    c.add_argument("target")
    c.add_argument("patch")
    c.add_argument("--check", action="store_true")
    m = sub.add_parser("compose")
    m.add_argument("first")
    m.add_argument("source")
    m.add_argument("middle")
    m.add_argument("target")
    m.add_argument("patch")
    m.add_argument("--check", action="store_true")
    a = sub.add_parser("apply")
    a.add_argument("patch")
    a.add_argument("source")
    a.add_argument("out")
    x = ap.parse_args()
    try:
        if x.mode == "create":
            s = open(x.source, "rb").read()
            d = open(x.target, "rb").read()
            p = create(s, d)
            if x.check and apply(s, p) != d:
                raise BpsError("round trip differs")
            open(x.patch, "wb").write(p)
            print("bps %s %d bytes sha1 %s src %08X dst %08X%s" % (
                x.patch, len(p), hashlib.sha1(p).hexdigest(), crc(s), crc(d), " roundtrip ok" if x.check else ""))
        elif x.mode == "compose":
            s = open(x.source, "rb").read()
            mid = open(x.middle, "rb").read()
            d = open(x.target, "rb").read()
            p = compose(open(x.first, "rb").read(), s, mid, d)
            if x.check and apply(s, p) != d:
                raise BpsError("round trip differs")
            open(x.patch, "wb").write(p)
            print("bps %s %d bytes sha1 %s src %08X dst %08X%s" % (
                x.patch, len(p), hashlib.sha1(p).hexdigest(), crc(s), crc(d), " roundtrip ok" if x.check else ""))
        else:
            s = open(x.source, "rb").read()
            p = open(x.patch, "rb").read()
            out = apply(s, p)
            open(x.out, "wb").write(out)
            print("applied %s -> %s sha1 %s" % (x.patch, x.out, hashlib.sha1(out).hexdigest()))
    except BpsError as e:
        raise SystemExit("refused: %s" % e)


if __name__ == "__main__":
    main()
