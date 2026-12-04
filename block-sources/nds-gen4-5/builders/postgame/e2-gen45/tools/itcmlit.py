import sys, struct
sys.path.insert(0, '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/caps-gen4')
import caps_gen4 as C6
d = bytearray(open(sys.argv[1],'rb').read())
m = C6.load(d, 'arm9'); a = bytes(m['data']); ram = m['ram']
for i in range(0, len(a)-3, 4):
    v = struct.unpack_from('<I', a, i)[0]
    if 0x01FF8000 <= v <= 0x02000000: print(hex(ram+i), hex(v))
