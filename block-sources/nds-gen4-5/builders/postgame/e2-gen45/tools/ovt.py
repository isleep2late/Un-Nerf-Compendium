import sys, struct
d = open(sys.argv[1],'rb').read(); tgt = int(sys.argv[2])
u32 = lambda o: struct.unpack_from('<I', d, o)[0]
ovt, n = u32(0x50), u32(0x54)//32
ovs = []
for i in range(n):
    e = ovt+32*i
    oid, ram, sz, bss = u32(e), u32(e+4), u32(e+8), u32(e+12)
    ovs.append((oid, ram, sz, bss))
mx = max(r+s+b for _, r, s, b in ovs)
o = ovs[tgt]; end = o[1]+o[2]+o[3]
print('target ov%d ram %X size %X bss %X end %X ; global max end %X' % (o[0], o[1], o[2], o[3], end, mx))
for oid, r, s, b in ovs:
    if r < end + 0x400 and r + s + b > end and oid != tgt:
        print('  overlaps end+0x400: ov%d %X-%X' % (oid, r, r+s+b))
