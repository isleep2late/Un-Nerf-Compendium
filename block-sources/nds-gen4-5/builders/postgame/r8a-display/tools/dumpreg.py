#!/usr/bin/env python3
"""dumpreg.py ROM REG OUT: write the decompressed arm9/overlay of a Gen 4 ROM (work copy) and print its RAM base."""
import sys, os
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, '..', '..', 'blocks7-gen4', 'tools'))
sys.path.insert(0, os.path.join(H, '..', '..', 'caps-gen4'))
import caps_gen4 as C6
d = bytearray(open(sys.argv[1], 'rb').read())
m = C6.load(d, sys.argv[2])
open(sys.argv[3], 'wb').write(m['data'])
print('%08X %X' % (m['ram'], len(m['data'])))
