import sys, capstone
img = open(sys.argv[1], 'rb').read()
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
a = int(sys.argv[2], 16); n = int(sys.argv[3]) if len(sys.argv) > 3 else 40
for i in md.disasm(img[a:a + 4 * n], a):
    print('%08x  %s %s' % (i.address, i.mnemonic, i.op_str))
