import hashlib
import json
import struct
import zlib


K = 32
STRIDE = 16
PACK_MAGIC = b"IS2LPAK1"



class DeltaError(Exception):
    pass


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def crc32(b):
    return zlib.crc32(b) & 0xFFFFFFFF


def _num(b, i):
    v = 0
    s = 1
    while True:
        x = b[i]
        i += 1
        v += (x & 0x7F) * s
        if x & 0x80:
            return v, i
        s <<= 7
        v += s


def _enc(n):
    out = bytearray()
    while True:
        x = n & 0x7F
        n >>= 7
        if n == 0:
            out.append(0x80 | x)
            return bytes(out)
        out.append(x)
        n -= 1


def bps_header(patch):
    if patch[:4] != b"BPS1":
        raise DeltaError("not a BPS patch")
    i = 4
    ssize, i = _num(patch, i)
    tsize, i = _num(patch, i)
    msize, i = _num(patch, i)
    i += msize
    scrc, tcrc, pcrc = struct.unpack("<III", patch[-12:])
    return {"source_size": ssize, "target_size": tsize, "source_crc": scrc, "target_crc": tcrc, "patch_crc": pcrc, "body": i}


def bps_ops(patch):
    h = bps_header(patch)
    i = h["body"]
    end = len(patch) - 12
    out = 0
    srel = 0
    trel = 0
    while i < end:
        d, i = _num(patch, i)
        kind = d & 3
        n = (d >> 2) + 1
        if kind == 0:
            yield 0, out, n, out
        elif kind == 1:
            yield 1, out, n, i
            i += n
        else:
            o, i = _num(patch, i)
            o = (-1 if o & 1 else 1) * (o >> 1)
            if kind == 2:
                srel += o
                yield 2, out, n, srel
                srel += n
            else:
                trel += o
                yield 3, out, n, trel
                trel += n
        out += n


def bps_stats(patch):
    s = {0: 0, 1: 0, 2: 0, 3: 0}
    lits = []
    for kind, out, n, arg in bps_ops(patch):
        s[kind] += n
        if kind == 1:
            lits.append((out, arg, n))
    h = bps_header(patch)
    h.update({"source_read": s[0], "target_read": s[1], "source_copy": s[2], "target_copy": s[3], "literals": lits})
    return h


def bps_apply(patch, src, check=True):
    h = bps_header(patch)
    if check and (len(src) != h["source_size"] or crc32(src) != h["source_crc"]):
        raise DeltaError("the source is not the file this BPS patch was made for")
    t = bytearray(h["target_size"])
    for kind, out, n, arg in bps_ops(patch):
        if kind == 0:
            t[out:out + n] = src[out:out + n]
        elif kind == 1:
            t[out:out + n] = patch[arg:arg + n]
        elif kind == 2:
            t[out:out + n] = src[arg:arg + n]
        else:
            if arg + n <= out:
                t[out:out + n] = t[arg:arg + n]
            else:
                for k in range(n):
                    t[out + k] = t[arg + k]
    if check and crc32(t) != h["target_crc"]:
        raise DeltaError("the BPS result does not match its target checksum")
    return bytes(t)


def ips_records(patch):
    if patch[:5] != b"PATCH":
        raise DeltaError("not an IPS patch")
    i = 5
    while i + 3 <= len(patch):
        if patch[i:i + 3] == b"EOF":
            return
        off = int.from_bytes(patch[i:i + 3], "big")
        n = int.from_bytes(patch[i + 3:i + 5], "big")
        i += 5
        if n == 0:
            rl = int.from_bytes(patch[i:i + 2], "big")
            yield off, rl, None, patch[i + 2:i + 3]
            i += 3
        else:
            yield off, n, i, None
            i += n


def ips_stats(patch):
    lits = []
    rle = 0
    for off, n, at, val in ips_records(patch):
        if at is None:
            rle += n
        else:
            lits.append((off, at, n))
    return {"target_read": sum(x[2] for x in lits), "rle": rle, "literals": lits}



def _match_len(src, sp, dst, tp, limit):
    n = 0
    step = 64
    while n < limit:
        m = min(step, limit - n)
        a = src[sp + n:sp + n + m]
        b = dst[tp + n:tp + n + m]
        if a == b and len(a) == m:
            n += m
            step = min(step * 4, 1 << 20)
            continue
        for k in range(min(len(a), len(b))):
            if a[k] != b[k]:
                return n + k
        return n + min(len(a), len(b))
    return n


def plan(src, dst, index=None, min_run=16):
    n = min(len(src), len(dst))
    regions = []
    t = 0
    i = 0
    run = None
    while i + STRIDE <= n:
        if src[i:i + STRIDE] == dst[i:i + STRIDE]:
            if run is None:
                run = i
        elif run is not None:
            regions.append((run, i)); run = None
        i += STRIDE
    if run is not None:
        regions.append((run, i))
    ops = []
    gaps = []
    for s, e in regions:
        if s > t:
            gaps.append((t, s)); ops.append(("gap", t, s - t))
        ops.append(("sread", s, e - s))
        t = e
    if t < len(dst):
        gaps.append((t, len(dst))); ops.append(("gap", t, len(dst) - t))
    idx = None
    if any(b - a >= K for a, b in gaps):
        idx = {}
        for p in range(len(src) - K, -1, -STRIDE):
            idx[src[p:p + K]] = p
    out = []
    last = None
    for op in ops:
        if op[0] != "gap":
            out.append(op); continue
        a, b = op[1], op[1] + op[2]
        if b - a < K or idx is None:
            out.append(("lit", a, b - a)); continue
        lit_from = a
        t = a
        while t <= b - K:
            p = -1
            if last is not None and 0 <= t - last <= len(src) - K and src[t - last:t - last + K] == dst[t:t + K]:
                p = t - last
            else:
                p = idx.get(dst[t:t + K], -1)
            if p < 0:
                t += 1; continue
            m = _match_len(src, p, dst, t, b - t)
            back = 0
            while t - back > lit_from and p - back > 0 and src[p - back - 1] == dst[t - back - 1]:
                back += 1
            if t - back > lit_from:
                out.append(("lit", lit_from, t - back - lit_from))
            out.append(("scopy", t - back, m + back, p - back))
            last = t - p
            t += m
            lit_from = t
        if b > lit_from:
            out.append(("lit", lit_from, b - lit_from))
    return _merge(out)

def _merge(ops):
    out = []
    for op in ops:
        if op[2] <= 0:
            continue
        if out and out[-1][0] == op[0] == "lit" and out[-1][1] + out[-1][2] == op[1]:
            out[-1] = ("lit", out[-1][1], out[-1][2] + op[2])
        elif out and out[-1][0] == op[0] == "sread" and out[-1][1] + out[-1][2] == op[1]:
            out[-1] = ("sread", out[-1][1], out[-1][2] + op[2])
        else:
            out.append(op)
    return out


def bps_encode(src, dst, index=None):
    ops = plan(src, dst, index)
    body = bytearray(b"BPS1")
    body += _enc(len(src)) + _enc(len(dst)) + _enc(0)
    srel = 0
    for op in ops:
        kind, at, n = op[0], op[1], op[2]
        if kind == "sread":
            body += _enc(((n - 1) << 2) | 0)
        elif kind == "lit":
            body += _enc(((n - 1) << 2) | 1)
            body += dst[at:at + n]
        else:
            p = op[3]
            rel = p - srel
            body += _enc(((n - 1) << 2) | 2)
            body += _enc((abs(rel) << 1) | (1 if rel < 0 else 0))
            srel = p + n
    body += struct.pack("<II", crc32(src), crc32(dst))
    body += struct.pack("<I", crc32(bytes(body)))
    return bytes(body)


def pack_write(entries):
    blobs = bytearray()
    manifest = []
    for e in entries:
        data = e.pop("data")
        e["offset"] = len(blobs)
        e["size"] = len(data)
        e["sha256"] = sha256(data)
        manifest.append(e)
        blobs += data
    m = json.dumps({"entries": manifest}, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return PACK_MAGIC + struct.pack("<I", len(m)) + m + bytes(blobs)


def pack_read(b):
    if b[:8] != PACK_MAGIC:
        raise DeltaError("not an is2l pack")
    n = struct.unpack("<I", b[8:12])[0]
    m = json.loads(b[12:12 + n].decode("utf-8"))
    base = 12 + n
    out = []
    for e in m["entries"]:
        data = b[base + e["offset"]:base + e["offset"] + e["size"]]
        if sha256(data) != e["sha256"]:
            raise DeltaError("pack entry %s is damaged" % e.get("target"))
        out.append((e, data))
    return out
