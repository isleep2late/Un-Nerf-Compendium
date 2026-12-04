#!/usr/bin/env python3
"""dis.py <flat-image> <start_hex> <end_hex>"""
import sys, capstone
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
d = open(sys.argv[1], 'rb').read(); s = int(sys.argv[2], 16); e = int(sys.argv[3], 16)
for i in md.disasm(d[s:e], s): print('%x  %-8s %s' % (i.address, i.mnemonic, i.op_str))
