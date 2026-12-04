"""immscan <image> <text end hex> <imm>...: count/list 32- and 64-bit CMP/SUBS/MOV(z)/ADD/SUB with each immediate (raw encodings)."""
import sys, numpy as np
d = np.frombuffer(open(sys.argv[1], 'rb').read()[:int(sys.argv[2], 16)], dtype='<u4')
for v in sys.argv[3:]:
    v = int(v, 0)
    addsub = ((d & 0x1F800000) == 0x11000000) & (((d >> 10) & 0xFFF) == v) & (((d >> 22) & 1) == 0)
    movz = ((d & 0x7F800000) == 0x52800000) & (((d >> 5) & 0xFFFF) == v) & (((d >> 21) & 3) == 0)
    cmp = addsub & ((d & 0x6000001F) == 0x6000001F)
    print(hex(v), 'cmp', int(cmp.sum()), 'add/sub', int(addsub.sum()), 'movz', int(movz.sum()))
    if len(sys.argv) and int(cmp.sum()) < 60: print('  cmp at', [hex(int(i) * 4) for i in np.nonzero(cmp)[0]])
