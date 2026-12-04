#!/usr/bin/env python3
"""scan7.py BIN BASE START END: list lsls #25 / lsrs #25 (7-bit) and lsls #24/lsrs #31 (bit 7) pairs with the preceding load."""
import sys, struct
b = open(sys.argv[1], 'rb').read(); base = int(sys.argv[2], 16); s = int(sys.argv[3], 16); e = int(sys.argv[4], 16)
def h(a): return struct.unpack_from('<H', b, a - base)[0]
a = s
while a < e:
    x = h(a)
    if x >> 11 == 0 and (x >> 6) & 31 in (25, 24):
        imm = (x >> 6) & 31
        for k in (2, 4, 6):
            y = h(a + k)
            if y >> 11 == 1 and ((y >> 6) & 31) == (25 if imm == 25 else 31) and ((y >> 3) & 7) == (x & 7):
                prev = [h(a - 2 * j) for j in range(1, 5)]
                ld = [p for p in prev if p >> 11 == 0x0F or p >> 9 == 0x2E]  # ldrb imm / ldrb reg
                print('%08X %s pair(+%d) prev=%s' % (a, 'LV7' if imm == 25 else 'BIT7', k, ' '.join('%04x' % p for p in prev)))
                break
    a += 2
