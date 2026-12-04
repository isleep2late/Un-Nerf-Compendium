import struct


def mask_word(w):
    if (w >> 25) & 7 == 5:
        return w & 0xFF000000, 0xFF000000
    if (w & 0x0F7F0000) == 0x051F0000:
        return w & 0xFFFFF000, 0xFFFFF000
    if (w & 0x0E5F0000) == 0x004F0000 and (w & 0x90) == 0x90:
        return w & 0xFFFFF0F0, 0xFFFFF0F0
    if (w & 0x0FFF0000) == 0x028F0000 or (w & 0x0FFF0000) == 0x024F0000:
        return w & 0xFFFFF000, 0xFFFFF000
    return w, 0xFFFFFFFF


def make(data, off, before=6, after=6):
    words = []
    for k in range(-before, after + 1):
        o = off + 4 * k
        w = struct.unpack_from("<I", data, o)[0]
        words.append(mask_word(w))
    return dict(before=before, words=words)


def find(data, sig, lo=0, hi=None):
    hi = len(data) if hi is None else hi
    words = sig["words"]
    n = len(words)
    first_v, first_m = words[0]
    hits = []
    arr = memoryview(data)
    for o in range(lo, hi - 4 * n, 4):
        w = struct.unpack_from("<I", arr, o)[0]
        if w & first_m != first_v:
            continue
        ok = True
        for k in range(1, n):
            v, m = words[k]
            if struct.unpack_from("<I", arr, o + 4 * k)[0] & m != v:
                ok = False
                break
        if ok:
            hits.append(o + 4 * sig["before"])
    return hits


import re as _re


def regex(sig):
    parts = []
    for v, m in sig["words"]:
        for b in range(4):
            bm = (m >> (8 * b)) & 0xFF
            bv = (v >> (8 * b)) & 0xFF
            parts.append(_re.escape(bytes([bv])) if bm == 0xFF else b".")
    return _re.compile(b"".join(parts), _re.DOTALL)


def find(data, sig, lo=0, hi=None):
    hi = len(data) if hi is None else hi
    rx = regex(sig)
    hits = []
    pos = lo
    while True:
        m = rx.search(data, pos, hi)
        if not m:
            break
        if m.start() % 4 == 0:
            hits.append(m.start() + 4 * sig["before"])
        pos = m.start() + 1
    return hits
