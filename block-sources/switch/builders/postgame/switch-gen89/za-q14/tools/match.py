"""match <src image> <src text end> <dst image> <dst text end> <addr>... : find each source site in the destination by
the longest exact run of instruction words around it, with pc-relative fields masked (B/BL, B.cond/CBZ/CBNZ, TBZ/TBNZ,
ADR/ADRP, LDR literal). UNTESTED DRAFT, lane R4 (quant14)."""
import sys, struct, json
def mask(w):
    if (w >> 26) & 0x1F == 0x05: return w & 0xFC000000
    if (w >> 24) & 0xFE == 0x54 or (w >> 25) & 0x3F == 0x1A: return w & 0xFF00001F
    if (w >> 25) & 0x3F == 0x1B: return w & 0xFFF8001F
    if (w >> 24) & 0x1F == 0x10: return w & 0x9F00001F
    if (w >> 24) & 0x3B == 0x18: return w & 0xFF00001F
    return w
def masked(img, end):
    n = end // 4; W = struct.unpack_from('<%dI' % n, img, 0)
    return W, b''.join(struct.pack('<I', mask(w)) for w in W)
def find(SW, SM, DW, DM, a, k=6):
    i = a // 4; best = {}
    for s in range(i - k + 1, i + 1):
        q = SM[s * 4:(s + k) * 4]; p = DM.find(q)
        while p != -1:
            if p % 4 == 0:
                j = p // 4 + (i - s)
                if j not in best:
                    lo = 0
                    while lo < 64 and i - lo - 1 >= 0 and j - lo - 1 >= 0 and SM[(i - lo - 1) * 4:(i - lo) * 4] == DM[(j - lo - 1) * 4:(j - lo) * 4]: lo += 1
                    hi = 0
                    while hi < 64 and SM[(i + hi) * 4:(i + hi + 1) * 4] == DM[(j + hi) * 4:(j + hi + 1) * 4]: hi += 1
                    best[j] = lo + hi
            p = DM.find(q, p + 1)
    return sorted(((v, j * 4) for j, v in best.items()), reverse=True)[:4]
if __name__ == '__main__':
    s = open(sys.argv[1], 'rb').read(); se = int(sys.argv[2], 16); d = open(sys.argv[3], 'rb').read(); de = int(sys.argv[4], 16)
    SW, SM = masked(s, se); DW, DM = masked(d, de)
    out = {}
    for a in sys.argv[5:]:
        r = find(SW, SM, DW, DM, int(a, 16))
        out[a] = [(n, hex(x), struct.unpack_from('<I', s, int(a, 16))[0] == struct.unpack_from('<I', d, x)[0]) for n, x in r]
        print(a, out[a], flush=True)
