import sys, capstone
f, a, n = sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3])
d = open(f, "rb").read()
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
o = a - 0x100000
for i in md.disasm(d[o:o + 4 * n], a):
    print("%08X  %s  %s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
