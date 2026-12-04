import struct, sys
m = open(sys.argv[1], 'rb').read()
n = len(m) // 4
ins = struct.unpack('<%dI' % n, m[:n * 4])
movz = {}
for i, w in enumerate(ins):
    if (w & 0x7FE00000) == 0x52800000 or (w & 0xFFE00000) == 0xD2800000:
        movz.setdefault((w >> 5) & 0xFFFF, []).append(i)

def refs(h64):
    lo, hi = h64 & 0xFFFF, (h64 >> 16) & 0xFFFF
    hits = 0
    for i in movz.get(lo, []):
        rd = ins[i] & 31
        for j in range(i + 1, min(i + 8, n)):
            w = ins[j]
            if (w & 0x7FE00000) in (0x72A00000,) or (w & 0xFFE00000) == 0xF2A00000:
                if (w & 31) == rd and ((w >> 5) & 0xFFFF) == hi:
                    hits += 1
    hits += m.count(struct.pack('<Q', h64)) + m.count(struct.pack('<I', h64 & 0xFFFFFFFF))
    return hits

for line in sys.stdin:
    h, s, name, _ = line.rstrip('\n').split('\t')
    print('%d\t%s\t%s' % (refs(int(h, 16)), name, h))
