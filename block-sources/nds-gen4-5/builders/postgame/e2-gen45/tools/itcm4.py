import sys, struct
sys.path.insert(0, '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/caps-gen4')
import caps_gen4 as C6
d = bytearray(open(sys.argv[1],'rb').read())
u32 = lambda b,o: struct.unpack_from('<I', b, o)[0]
m = C6.load(d, 'arm9'); a = m['data']; ram = m['ram']
k = bytes(a).find(bytes.fromhex('2106c0dedec00621')); mp = k - 0x1C
lst = u32(a, mp) - ram
dest, size, bss = struct.unpack_from('<3I', a, lst)
lit = dest + size
hits = [i for i in range(0, len(a)-3, 4) if u32(a, i) == lit]
print('ITCM %X size %X; literal %X found at %s' % (dest, size, lit, [hex(ram+i) for i in hits]))
print('header: ovt %X sz %X fnt %X fat %X ov7 %X arm7 %X' % (u32(d,0x50), u32(d,0x54), u32(d,0x40), u32(d,0x48), u32(d,0x58), u32(d,0x30)))
