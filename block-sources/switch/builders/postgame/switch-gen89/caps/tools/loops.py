import sys, numpy as np, capstone
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
img=open(sys.argv[1],'rb').read(); ts=int(sys.argv[2],16)
w=np.frombuffer(img[:ts-ts%4],dtype='<u4')
c65=np.nonzero((w & 0xFFFFFC1F)==(0x7100001F|(0x65<<10)))[0]
for i in c65:
    a=int(i)*4
    win=list(md.disasm(img[a-8:a+20],a-8))
    print(f"{a:x}: "+" | ".join(f"{x.mnemonic} {x.op_str}" for x in win))
