"""callers <image> <text end> <target hex>...: every B/BL whose target is one of the targets."""
import sys, array
img = open(sys.argv[1], 'rb').read(); e = int(sys.argv[2], 16)
d = array.array('I'); d.frombytes(img[:e]); T = {int(t, 16) for t in sys.argv[3:]}
for i, w in enumerate(d):
    if (w >> 26) & 0x1F == 0x05:
        imm = w & 0x3FFFFFF
        if imm & 0x2000000: imm -= 0x4000000
        if i * 4 + imm * 4 in T: print(hex(i * 4), 'bl' if w >> 31 else 'b', hex(i * 4 + imm * 4))
