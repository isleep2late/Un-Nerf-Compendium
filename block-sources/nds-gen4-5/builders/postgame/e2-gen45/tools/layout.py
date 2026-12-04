import sys, struct
d = open(sys.argv[1],'rb').read()
u32 = lambda o: struct.unpack_from('<I', d, o)[0]
items = [('arm9', u32(0x20), u32(0x2C)), ('ovt9', u32(0x50), u32(0x54)), ('arm7', u32(0x30), u32(0x3C)), ('fnt', u32(0x40), u32(0x44)), ('fat', u32(0x48), u32(0x4C)), ('banner', u32(0x68), 0x840)]
fat, fsz = u32(0x48), u32(0x4C)
for i in range(fsz//8):
    s, e = struct.unpack_from('<2I', d, fat+8*i)
    if e > s: items.append(('f%d' % i, s, e-s))
items.sort(key=lambda x: x[1])
for j, (n, s, l) in enumerate(items[:8]):
    nx = items[j+1][1] if j+1 < len(items) else len(d)
    print('%-8s %8X %8X end %8X gap %X' % (n, s, l, s+l, nx-s-l))
print('used size header %X, rom len %X' % (u32(0x80), len(d)))
