import struct, sys
m = open(sys.argv[1], 'rb').read()
n = len(m) // 4
ins = struct.unpack('<%dI' % n, m[:n * 4])
lo_index = {}
for i, w in enumerate(ins):
    if (w & 0x7FE00000) == 0x52800000:
        lo_index.setdefault((w >> 5) & 0xFFFF, []).append(i)

def find(key32):
    lo, hi = key32 & 0xFFFF, key32 >> 16
    hits = []
    for i in lo_index.get(lo, []):
        rd = ins[i] & 31
        for j in range(i + 1, min(i + 6, n)):
            w = ins[j]
            if (w & 0x7FE00000) == 0x72A00000 and (w & 31) == rd and ((w >> 5) & 0xFFFF) == hi:
                hits.append(i * 4)
    return hits

for a in sys.argv[2:]:
    name, val = a.split('=')
    print(name, [hex(x) for x in find(int(val, 16) & 0xFFFFFFFF)][:5])
