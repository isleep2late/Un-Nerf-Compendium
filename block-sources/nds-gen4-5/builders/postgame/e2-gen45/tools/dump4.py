import sys, os
sys.path.insert(0, '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/caps-gen4')
import caps_gen4 as C6
rom, reg, out = sys.argv[1], sys.argv[2], sys.argv[3]
d = bytearray(open(rom,'rb').read())
m = C6.load(d, reg)
open(out,'wb').write(bytes(m['data']))
print(reg, hex(m['ram']), hex(len(m['data'])), m.get('comp'))
