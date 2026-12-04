import sys, struct, numpy as np
def xrefs(img, textsize, targets, window=8):
    w = np.frombuffer(bytes(img[:textsize - textsize%4]), dtype='<u4')
    adrp = np.nonzero((w & 0x9F000000) == 0x90000000)[0]
    res = {t: [] for t in targets}
    pages = {}
    for t in targets: pages.setdefault(t & ~0xFFF, []).append(t)
    for i in adrp:
        ins = int(w[i]); pc = i*4
        immlo = (ins >> 29) & 3; immhi = (ins >> 5) & 0x7FFFF
        imm = ((immhi << 2) | immlo)
        if imm & (1 << 20): imm -= 1 << 21
        page = (pc & ~0xFFF) + (imm << 12)
        if page not in pages: continue
        rd = ins & 31
        for j in range(i+1, min(i+1+window, len(w))):
            b = int(w[j])
            if (b & 0xFF800000) == 0x91000000 and ((b>>5)&31) == rd:
                off = (b >> 10) & 0xFFF
                if (b>>22)&1: off <<= 12
                a = page + off
                if a in res: res[a].append(j*4)
            elif (b & 0x3B000000) == 0x39000000 and ((b>>5)&31) == rd:
                size = b >> 30
                off = ((b >> 10) & 0xFFF) << size
                a = page + off
                if a in res: res[a].append(j*4)
    return res
if __name__ == '__main__':
    img = open(sys.argv[1],'rb').read()
    ts = int(sys.argv[2],16)
    ts_ = [int(x,16) for x in sys.argv[3:]]
    for k,v in xrefs(img, ts, ts_).items(): print(hex(k), [hex(x) for x in v])
