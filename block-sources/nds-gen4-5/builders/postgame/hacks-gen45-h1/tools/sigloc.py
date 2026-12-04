"""Find a retail code site in a hack's code module by a masked byte signature (never by the retail address).

The signature is the retail bytes around the site with BL/BLX pairs and 4-byte literal pointers (0x02000000-0x023FFFFF,
0x01FF8000-0x01FFFFFF) masked. Windows grow until exactly one hit is left in the hack module."""
import re, struct

def _mask(buf, start, end):
    m = bytearray(b'\x01' * (end - start))
    for p in range(start - (start % 2), end, 2):
        if p < 0 or p + 4 > len(buf):
            continue
        h1, h2 = struct.unpack_from('<HH', buf, p)
        if (h1 & 0xF800) == 0xF000 and (h2 & 0xE800) == 0xE800:
            for k in range(p, p + 4):
                if start <= k < end:
                    m[k - start] = 0
    for p in range(start - (start % 4), end, 4):
        if p < 0 or p + 4 > len(buf):
            continue
        w = struct.unpack_from('<I', buf, p)[0]
        if 0x02000000 <= w < 0x02400000 or 0x01FF8000 <= w < 0x02000000:
            for k in range(p, p + 4):
                if start <= k < end:
                    m[k - start] = 0
    return m

def signature(retail, off, n, before, after):
    s, e = max(0, off - before), min(len(retail), off + n + after)
    mk = _mask(retail, s, e)
    site_mask = bytes(mk[off - s:off - s + n])
    for k in range(off - s, off - s + n):      # the site's own bytes are literal, except BL pairs and literal pointers
        if n <= 6:
            mk[k] = 1
    pat = b''.join(re.escape(bytes([retail[s + i]])) if mk[i] else b'.' for i in range(e - s))
    sig = ''.join(('%02x' % retail[s + i]) if mk[i] else '??' for i in range(e - s))
    return re.compile(pat, re.S), off - s, sig

def site_mask(retail, off, n):
    """1 = byte that must match; 0 = BL pair or literal pointer inside a multi-byte site."""
    return bytes(b'\x01' * n) if n <= 6 else bytes(_mask(retail, off, off + n))

def same_masked(a, b, mask):
    return all(x == y for x, y, m in zip(a, b, mask) if m)

def locate(retail, hack, off, n, align=2):
    """Returns (hack_off, signature_hex, delta). Raises if no window gives exactly one hit."""
    last = None
    for w in (12, 16, 24, 32, 48, 64, 96):
        for before, after in ((w, w), (w, 4), (4, w)):
            rx, lead, sig = signature(retail, off, n, before, after)
            hits = [m.start() + lead for m in rx.finditer(hack) if (m.start() + lead) % align == off % align]
            if len(hits) == 1:
                return hits[0], sig, lead
            last = (len(hits), sig)
    raise LookupError('site at module offset 0x%X: no unique signature (last try: %d hits)' % (off, last[0]))
