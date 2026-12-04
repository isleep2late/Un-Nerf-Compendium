import sys, struct
b = open(sys.argv[1], 'rb').read(); base = int(sys.argv[2], 16)
tab = struct.pack('<10I', *[10**i for i in range(10)])
p = 0
while True:
    p = b.find(tab, p)
    if p < 0: break
    a = base + p
    refs = [base + i for i in range(0, len(b) - 3, 4) if struct.unpack_from('<I', b, i)[0] == a]
    print('table %08X refs %s' % (a, ' '.join('%08X' % r for r in refs)))
    p += 4
