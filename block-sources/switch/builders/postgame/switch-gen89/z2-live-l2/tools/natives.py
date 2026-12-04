#!/usr/bin/env python3
"""natives.py <flat-image> name... : resolve {name*, fn*} pairs through the RELATIVE relocations."""
import sys, struct
im = open(sys.argv[1], 'rb').read()
mod0 = struct.unpack_from('<I', im, 4)[0]
dyn = mod0 + struct.unpack_from('<i', im, mod0 + 4)[0]
D = {}; p = dyn
while True:
    t, v = struct.unpack_from('<qQ', im, p); p += 16
    if t == 0: break
    D[t] = v
rel = {}
for q in range(D[7], D[7] + D[8], 24):
    off, info, add = struct.unpack_from('<QQq', im, q)
    if info & 0xFFFFFFFF == 0x403: rel[off] = add
byadd = {}
for off, add in rel.items(): byadd.setdefault(add, []).append(off)
for name in sys.argv[2:]:
    s = b'\0' + name.encode() + b'\0'; i = im.find(s)
    while i >= 0:
        a = i + 1
        for off in byadd.get(a, []):
            print(name, hex(a), 'slot', hex(off), '-> fn', hex(rel.get(off + 8, -1)))
        i = im.find(s, i + 1)
