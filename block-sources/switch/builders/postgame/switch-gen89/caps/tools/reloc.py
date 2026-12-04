import numpy as np
def masks(w):
    m = np.full(len(w), 0xFFFFFFFF, dtype=np.uint32)
    top6 = w & 0xFC000000
    m[(top6 == 0x14000000) | (top6 == 0x94000000)] = 0xFC000000
    m[(w & 0xFF000010) == 0x54000000] = 0xFF00001F
    m[(w & 0x7E000000) == 0x34000000] = 0xFF00001F
    m[(w & 0x7E000000) == 0x36000000] = 0xFFF8001F
    adr = (w & 0x1F000000) == 0x10000000
    m[adr] = 0x9F00001F
    m[(w & 0x3B000000) == 0x18000000] = 0xFF00001F
    after = np.zeros(len(w), dtype=bool); after[1:] = adr[:-1]
    after2 = np.zeros(len(w), dtype=bool); after2[2:] = adr[:-2]
    m[after | after2] = 0
    return m
def words(img, ts):
    return np.frombuffer(bytes(img[:ts - ts % 4]), dtype='<u4')
def find(src_img, src_ts, dst_img, dst_ts, addr, before=12, after=12, _cache={}):
    k1 = id(src_img); k2 = id(dst_img)
    if k1 not in _cache: _cache[k1] = words(src_img, src_ts)
    if k2 not in _cache: _cache[k2] = words(dst_img, dst_ts)
    sw = _cache[k1]; dw = _cache[k2]
    for b_, a_ in ((before, after), (24, 24), (40, 40)):
        i = addr // 4
        pat = sw[i - b_:i + a_].copy(); pm = masks(pat)
        pv = pat & pm
        j0 = int(np.argmax(pm == 0xFFFFFFFF))
        cand = np.nonzero(dw == pat[j0])[0] - j0
        hits = [int(c) for c in cand if c >= 0 and c + len(pat) <= len(dw) and np.array_equal(dw[c:c + len(pat)] & pm, pv)]
        if len(hits) == 1:
            return (hits[0] + b_) * 4
        if not hits:
            return None
    return ('ambiguous', [ (h + b_) * 4 for h in hits ][:5])
