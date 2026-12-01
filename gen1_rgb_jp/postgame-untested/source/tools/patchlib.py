import zlib

def ips_make(src, dst):
    assert len(dst) >= len(src) and len(dst) <= 0x1000000
    out = bytearray(b"PATCH")
    n = len(dst)
    i = 0
    def same(k):
        return k < len(src) and src[k] == dst[k]
    while i < n:
        if same(i):
            i += 1
            continue
        j = i
        while j < n and j - i < 0xFFFF:
            if same(j):
                k = j
                while k < n and same(k) and k - j < 6:
                    k += 1
                if k - j >= 6 or k >= n:
                    break
            j += 1
        chunk = dst[i:j]
        start = i
        if start == 0x454F46:
            start -= 1
            chunk = dst[start:j]
        p = 0
        while p < len(chunk):
            b = chunk[p]
            q = p
            while q < len(chunk) and chunk[q] == b and q - p < 0xFFFF:
                q += 1
            if q - p >= 9:
                out += (start + p).to_bytes(3, "big") + b"\x00\x00" + (q - p).to_bytes(2, "big") + bytes([b])
                p = q
                continue
            q = p
            while q < len(chunk) and q - p < 0xFFFF:
                r = q
                while r < len(chunk) and chunk[r] == chunk[q] and r - q < 9:
                    r += 1
                if r - q >= 9 and q > p:
                    break
                if r - q >= 9:
                    break
                q += 1
            if q == p:
                q = p + 1
            out += (start + p).to_bytes(3, "big") + (q - p).to_bytes(2, "big") + chunk[p:q]
            p = q
        i = j
    out += b"EOF"
    return bytes(out)

def ips_apply(src, patch):
    assert patch[:5] == b"PATCH"
    out = bytearray(src)
    p = 5
    recs = 0
    while patch[p:p + 3] != b"EOF" or p + 3 != len(patch):
        off = int.from_bytes(patch[p:p + 3], "big")
        size = int.from_bytes(patch[p + 3:p + 5], "big")
        p += 5
        if size:
            data = patch[p:p + size]
            p += size
        else:
            rl = int.from_bytes(patch[p:p + 2], "big")
            data = patch[p + 2:p + 3] * rl
            p += 3
        if off + len(data) > len(out):
            out += bytes(off + len(data) - len(out))
        out[off:off + len(data)] = data
        recs += 1
    return bytes(out), recs

def _num(n):
    out = bytearray()
    while True:
        x = n & 0x7F
        n >>= 7
        if n == 0:
            out.append(0x80 | x)
            return bytes(out)
        out.append(x)
        n -= 1

def bps_make(src, dst, meta=b"", k=12):
    out = bytearray(b"BPS1") + _num(len(src)) + _num(len(dst)) + _num(len(meta)) + meta
    sidx = {}
    for i in range(0, len(src) - k + 1):
        key = src[i:i + k]
        l = sidx.get(key)
        if l is None:
            sidx[key] = [i]
        elif len(l) < 4:
            l.append(i)
    tidx = {}
    n = len(dst)
    pos = 0
    srel = 0
    trel = 0
    lit = bytearray()
    added = 0
    def flush():
        nonlocal lit
        if lit:
            out.extend(_num(((len(lit) - 1) << 2) | 1))
            out.extend(lit)
            lit = bytearray()
    def ext(buf, a, b, lim):
        m = 0
        la = len(buf)
        while b + m < n and a + m < lim and buf[a + m] == dst[b + m]:
            m += 1
        return m
    def rel(v):
        return _num((abs(v) << 1) | (1 if v < 0 else 0))
    while pos < n:
        while added < pos - k + 1 and added <= n - k:
            tidx[dst[added:added + k]] = added
            added += 1
        best = (0, 0, 0)
        if pos < len(src) and src[pos] == dst[pos]:
            m = ext(src, pos, pos, len(src))
            if m >= 4:
                best = (m, 0, pos)
        if pos + k <= n:
            key = dst[pos:pos + k]
            for c in sidx.get(key, ()):
                m = ext(src, c, pos, len(src))
                if m > best[0] + 2:
                    best = (m, 2, c)
            c = tidx.get(key)
            if c is not None:
                m = 0
                while pos + m < n and dst[c + m] == dst[pos + m]:
                    m += 1
                if m > best[0] + 2:
                    best = (m, 3, c)
        if best[0] >= 4 and (best[1] == 0 or best[0] >= k):
            flush()
            m, cmd, c = best
            out.extend(_num(((m - 1) << 2) | cmd))
            if cmd == 2:
                out.extend(rel(c - srel))
                srel = c + m
            elif cmd == 3:
                out.extend(rel(c - trel))
                trel = c + m
            pos += m
        else:
            lit.append(dst[pos])
            pos += 1
    flush()
    out += zlib.crc32(src).to_bytes(4, "little") + zlib.crc32(dst).to_bytes(4, "little")
    out += zlib.crc32(bytes(out)).to_bytes(4, "little")
    return bytes(out)

def bps_apply(src, patch):
    assert patch[:4] == b"BPS1"
    assert zlib.crc32(patch[:-4]) == int.from_bytes(patch[-4:], "little")
    p = 4
    def num():
        nonlocal p
        d, s = 0, 1
        while True:
            x = patch[p]
            p += 1
            d += (x & 0x7F) * s
            if x & 0x80:
                return d
            s <<= 7
            d += s
    ss, ts, ms = num(), num(), num()
    p += ms
    assert len(src) == ss and zlib.crc32(src) == int.from_bytes(patch[-12:-8], "little")
    out = bytearray(ts)
    o = 0
    srel = trel = 0
    stats = [0, 0, 0, 0]
    while p < len(patch) - 12:
        d = num()
        cmd, ln = d & 3, (d >> 2) + 1
        stats[cmd] += ln
        if cmd == 0:
            out[o:o + ln] = src[o:o + ln]
        elif cmd == 1:
            out[o:o + ln] = patch[p:p + ln]
            p += ln
        else:
            v = num()
            v = -(v >> 1) if v & 1 else v >> 1
            if cmd == 2:
                srel += v
                out[o:o + ln] = src[srel:srel + ln]
                srel += ln
            else:
                trel += v
                for q in range(ln):
                    out[o + q] = out[trel + q]
                trel += ln
        o += ln
    assert zlib.crc32(out) == int.from_bytes(patch[-8:-4], "little")
    return bytes(out), stats
