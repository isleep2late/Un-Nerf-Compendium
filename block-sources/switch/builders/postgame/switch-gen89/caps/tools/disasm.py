import sys, capstone
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
img = open(sys.argv[1],'rb').read()
a = int(sys.argv[2],16); n = int(sys.argv[3]) if len(sys.argv)>3 else 40
for i in md.disasm(img[a:a+4*n], a):
    print(f"{i.address:8x}: {i.bytes.hex()}  {i.mnemonic} {i.op_str}")
