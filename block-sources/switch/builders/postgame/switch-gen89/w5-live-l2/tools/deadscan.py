#!/usr/bin/env python3
"""deadscan.py <main-nso> <flat-image> [min_bytes]
Static reachability over a Switch main: functions from .eh_frame_hdr, roots = every dynamic relocation target,
every exported symbol, offset 0, and all code not covered by an FDE; edges = every B/BL/B.cond/CBZ/TBZ target,
ADR target, ADRP+ADD/LDR/STR target (any use of the ADRP register within 8 instructions). Functions not reached
are dead. Prints contiguous dead runs (dead functions plus the zero/udf/nop padding between them) >= min_bytes."""
import struct, sys, json
import numpy as np

nso, img = sys.argv[1], sys.argv[2]
minb = int(sys.argv[3]) if len(sys.argv) > 3 else 4096
h = open(nso, 'rb').read(0x100)
segs = [struct.unpack_from('<IIII', h, 0x10 + i * 0x10) for i in range(3)]
text_end = segs[0][1] + segs[0][2]
im = open(img, 'rb').read()
mod0 = struct.unpack_from('<I', im, 4)[0]
dyn, bss0, bss1, eh0, eh1 = [mod0 + struct.unpack_from('<i', im, mod0 + 4 + 4 * k)[0] for k in range(5)]

# ---- functions from .eh_frame_hdr
ver, epe, fce, te = im[eh0:eh0 + 4]
assert ver == 1 and te == 0x3b and fce == 0x03, (ver, epe, fce, te)
cnt = struct.unpack_from('<I', im, eh0 + 8)[0]
tab = np.frombuffer(im, dtype='<i4', count=cnt * 2, offset=eh0 + 12).reshape(-1, 2).astype(np.int64)
starts = tab[:, 0] + eh0
fdes = tab[:, 1] + eh0
ends = np.empty_like(starts)
for i in range(cnt):
    f = int(fdes[i]); # length, cie ptr, pc_begin (pcrel sdata4), pc_range (udata4)
    ends[i] = starts[i] + struct.unpack_from('<I', im, f + 12)[0]
o = np.argsort(starts); starts = starts[o]; ends = ends[o]
# pseudo functions for code not covered by an FDE (roots unless all zero/udf)
words = np.frombuffer(im, dtype='<u4', count=text_end // 4)
blocks = []  # (start,end,is_fde)
cur = 0
for s, e in zip(starts.tolist(), ends.tolist()):
    if s > cur: blocks.append((cur, s, 0))
    blocks.append((s, e, 1)); cur = max(cur, e)
if cur < text_end: blocks.append((cur, text_end, 0))
bs = np.array([b[0] for b in blocks], dtype=np.int64)
be = np.array([b[1] for b in blocks], dtype=np.int64)
isf = np.array([b[2] for b in blocks], dtype=np.int8)
nb = len(blocks)
filler = lambda w: w == 0 or w == 0xD503201F  # zero / nop
gapcode = np.zeros(nb, bool)
for i in np.nonzero(isf == 0)[0]:
    seg = words[bs[i] // 4: be[i] // 4]
    gapcode[i] = bool(np.any((seg != 0) & (seg != 0xD503201F)))

# ---- edges
idx = np.arange(len(words), dtype=np.int64); pc = idx * 4
w = words.astype(np.int64)
tg = []; src = []
m = (w & 0x7C000000) == 0x14000000  # B, BL
imm = w & 0x3FFFFFF; imm = np.where(imm & 0x2000000, imm - 0x4000000, imm)
tg.append(pc[m] + imm[m] * 4); src.append(pc[m])
m = ((w & 0xFF000010) == 0x54000000) | ((w & 0x7E000000) == 0x34000000)  # B.cond, CBZ/CBNZ
imm = (w >> 5) & 0x7FFFF; imm = np.where(imm & 0x40000, imm - 0x80000, imm)
tg.append(pc[m] + imm[m] * 4); src.append(pc[m])
m = (w & 0x7E000000) == 0x36000000  # TBZ/TBNZ
imm = (w >> 5) & 0x3FFF; imm = np.where(imm & 0x2000, imm - 0x4000, imm)
tg.append(pc[m] + imm[m] * 4); src.append(pc[m])
m = (w & 0x9F000000) == 0x10000000  # ADR
imm = (((w >> 5) & 0x7FFFF) << 2) | ((w >> 29) & 3); imm = np.where(imm & 0x100000, imm - 0x200000, imm)
tg.append(pc[m] + imm[m]); src.append(pc[m])
m = (w & 0x9F000000) == 0x90000000  # ADRP
imm = (((w >> 5) & 0x7FFFF) << 2) | ((w >> 29) & 3); imm = np.where(imm & 0x100000, imm - 0x200000, imm)
page = (pc & ~0xFFF) + (imm << 12)
rd = w & 31
ai = np.nonzero(m)[0]
for k in range(1, 9):
    j = ai + k; j = j[j < len(w)]; a = ai[:len(j)]
    wj = w[j]; rn = (wj >> 5) & 31
    same = rn == rd[a]
    addm = same & ((wj & 0x7F800000) == 0x11000000)  # ADD imm (32/64)
    sh = (wj >> 22) & 1
    off = ((wj >> 10) & 0xFFF) << np.where(sh == 1, 12, 0)
    tg.append(page[a][addm] + off[addm]); src.append(pc[a][addm])
    ldm = same & ((wj & 0x3B000000) == 0x39000000)  # LDR/STR unsigned imm
    size = (wj >> 30) & 3
    tg.append(page[a][ldm] + (((wj >> 10) & 0xFFF) << size)[ldm]); src.append(pc[a][ldm])
tg = np.concatenate(tg); src = np.concatenate(src)
ok = (tg >= 0) & (tg < text_end)
tg = tg[ok]; src = src[ok]

# ---- roots: relocations, exports, offset 0, non-FDE code
def dynent():
    d = {}; p = dyn
    while True:
        t, v = struct.unpack_from('<qQ', im, p); p += 16
        if t == 0: break
        d.setdefault(t, []).append(v)
    return d
D = dynent()
roots = [0]
rela, relasz = D.get(7, [0])[0], D.get(8, [0])[0]
symtab, strtab = D.get(6, [0])[0], D.get(5, [0])[0]
jrel, jrelsz = D.get(23, [0])[0], D.get(2, [0])[0]
nrel = 0
for base, sz in ((rela, relasz), (jrel, jrelsz)):
    for q in range(base, base + sz, 24):
        off, info, add = struct.unpack_from('<QQq', im, q)
        typ, sym = info & 0xFFFFFFFF, info >> 32
        nrel += 1
        if typ == 0x403: roots.append(add)
        elif sym:
            st_value = struct.unpack_from('<Q', im, symtab + sym * 24 + 8)[0]
            shndx = struct.unpack_from('<H', im, symtab + sym * 24 + 6)[0]
            if shndx: roots.append(st_value + add)
# exported symbols: walk symtab up to strtab (symtab precedes strtab in these images)
q = symtab; nexp = 0
while q + 24 <= strtab:
    shndx = struct.unpack_from('<H', im, q + 6)[0]; val = struct.unpack_from('<Q', im, q + 8)[0]
    if shndx and val < text_end: roots.append(val); nexp += 1
    q += 24
roots = np.array([r for r in roots if 0 <= r < text_end], dtype=np.int64)

def blk(a): return np.searchsorted(bs, a, side='right') - 1
live = np.zeros(nb, bool)
live[blk(roots)] = True
live[(isf == 0) & gapcode] = True
sb = blk(src); tb = blk(tg)
order = np.argsort(sb, kind='stable'); sb = sb[order]; tb = tb[order]
first = np.searchsorted(sb, np.arange(nb)); last = np.searchsorted(sb, np.arange(nb), side='right')
stack = list(np.nonzero(live)[0])
while stack:
    b = stack.pop()
    for t in tb[first[b]:last[b]]:
        if not live[t]: live[t] = True; stack.append(int(t))
dead = ~live
# usable = dead FDE functions, plus non-code gaps between them
usable = (dead & (isf == 1)) | ((isf == 0) & ~gapcode)
runs = []; i = 0
while i < nb:
    if usable[i] and isf[i] == 1:
        j = i
        while j + 1 < nb and usable[j + 1]: j += 1
        # trim trailing pure gap
        while j > i and isf[j] == 0: j -= 1
        s, e = int(bs[i]), int(be[j])
        nf = int(np.sum(isf[i:j + 1] == 1))
        runs.append((e - s, s, e, nf)); i = j + 1
    else: i += 1
runs.sort(reverse=True)
tot = sum(r[0] for r in runs)
out = {'nso': nso, 'text_end': text_end, 'fde': int(cnt), 'blocks': nb, 'roots': int(len(roots)), 'exports': nexp,
       'relocs': nrel, 'edges': int(len(tg)), 'live': int(live.sum()), 'dead_fde': int((dead & (isf == 1)).sum()),
       'dead_bytes': int(tot), 'runs': [dict(size=r[0], start=hex(r[1]), end=hex(r[2]), funcs=r[3]) for r in runs if r[0] >= minb][:40]}
print(json.dumps(out, indent=1))
