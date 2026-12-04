import sys, os, struct
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, '..', '..', 'gen5', 'bcaps'))
sys.path.insert(0, os.path.join(H, '..', 'gen4'))
from gen5_postgame import Rom
import caps as C6
from display_gen4 import lv7_pairs
rom = Rom(bytearray(open(sys.argv[1], 'rb').read()))
c = C6.Caps(rom, os.path.join(H, '..', '..', 'gen5', 'bcaps', 'blz'))
out = sys.argv[2] if len(sys.argv) > 2 else None
regs = [('arm9', c.a9_ram, bytes(c.arm9))] + [('ov%d' % k, v['ram'], bytes(v['data'])) for k, v in sorted(c.ov.items())]
for name, ram, b in regs:
    if out:
        open(os.path.join(out, name + '.bin'), 'wb').write(b)
    pr = lv7_pairs(b, ram, 2, len(b) - 8)
    lv = [x for x in pr if x[2] == 'LV7']
    if lv:
        print(name, '%08X' % ram, 'LV7:', ' '.join('%08X' % (ram + p) for p, k, _ in lv))
