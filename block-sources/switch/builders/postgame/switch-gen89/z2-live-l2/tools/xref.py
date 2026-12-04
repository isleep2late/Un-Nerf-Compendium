#!/usr/bin/env python3
"""xref.py <flat-image> <text_end_hex> <target_hex>... : ADRP+ADD/LDR, ADR and B/BL references to each target."""
import sys, numpy as np
im = open(sys.argv[1], 'rb').read(); te = int(sys.argv[2], 16)
T = [int(x, 16) for x in sys.argv[3:]]
w = np.frombuffer(im, dtype='<u4', count=te // 4).astype(np.int64); pc = np.arange(len(w), dtype=np.int64) * 4
res = {t: [] for t in T}
m = (w & 0x7C000000) == 0x14000000
imm = w & 0x3FFFFFF; imm = np.where(imm & 0x2000000, imm - 0x4000000, imm); tg = pc + imm * 4
for t in T:
    for a in pc[m & (tg == t)]: res[t].append(('bl' if w[a // 4] >> 31 else 'b', hex(a)))
m = (w & 0x9F000000) == 0x90000000
imm = (((w >> 5) & 0x7FFFF) << 2) | ((w >> 29) & 3); imm = np.where(imm & 0x100000, imm - 0x200000, imm)
page = (pc & ~0xFFF) + (imm << 12); rd = w & 31
for t in T:
    ai = np.nonzero(m & (page == (t & ~0xFFF)))[0]
    for a in ai:
        for k in range(1, 12):
            if a + k >= len(w): break
            x = int(w[a + k])
            if ((x >> 5) & 31) == rd[a] and (x & 0x7F800000) == 0x11000000 and page[a] + ((x >> 10) & 0xFFF) == t:
                res[t].append(('adrp+add', hex(pc[a]))); break
            if ((x >> 5) & 31) == rd[a] and (x & 0x3B000000) == 0x39000000 and page[a] + (((x >> 10) & 0xFFF) << ((x >> 30) & 3)) == t:
                res[t].append(('adrp+ldr', hex(pc[a]))); break
for t in T: print(hex(t), res[t])
