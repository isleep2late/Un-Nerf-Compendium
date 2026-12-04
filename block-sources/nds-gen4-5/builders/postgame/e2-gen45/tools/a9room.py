import sys, struct
d = open(sys.argv[1],'rb').read()
u32 = lambda o: struct.unpack_from('<I', d, o)[0]
a9o, a9s = u32(0x20), u32(0x2C)
starts = [u32(0x30), u32(0x40), u32(0x48), u32(0x50), u32(0x58), u32(0x68)]
fat, fsz = u32(0x48), u32(0x4C)
starts += [u32(fat+8*i) for i in range(fsz//8)]
nxt = min(s for s in starts if s > a9o)
print('arm9 at %X size %X end %X next %X room %X' % (a9o, a9s, a9o+a9s, nxt, nxt-a9o-a9s))
# module params
a = d[a9o:a9o+a9s]
k = a.find(bytes.fromhex('2106c0dedec00621'))
mp = k - 0x1C
ram = u32(0x28)
lst, lend, start = [struct.unpack_from('<I', a, mp+i)[0] for i in (0,4,8)]
print('autoload list %X-%X data start %X; comp end %X' % (lst, lend, start, struct.unpack_from('<I', a, mp+0x14)[0]))
p = lst-ram
while p < lend-ram:
    print('  block dest %X size %X bss %X' % struct.unpack_from('<3I', a, p)); p += 12
