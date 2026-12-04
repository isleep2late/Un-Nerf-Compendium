import sys
G5 = '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen5'
sys.path.insert(0, G5 + '/bcaps')
from gen5_postgame import Rom
import caps as C6
rom = Rom(bytearray(open(sys.argv[1], 'rb').read()))
c = C6.Caps(rom, G5 + '/bcaps/blz')
tag = sys.argv[2]
open('dump/%s-arm9.bin' % tag, 'wb').write(bytes(c.arm9))
for k in map(int, sys.argv[3:]):
    v = c.ov[k]
    open('dump/%s-ov%d.bin' % (tag, k), 'wb').write(bytes(v['data']))
    print(tag, k, hex(v['ram']), hex(len(v['data'])))
