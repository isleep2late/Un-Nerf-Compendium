import sys, numpy as np, capstone
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
img=open(sys.argv[1],'rb').read(); ts=int(sys.argv[2],16); v=int(sys.argv[3],16) if len(sys.argv)>3 else 0x64
w=np.frombuffer(img[:ts-ts%4],dtype='<u4')
m=((w & 0xFFFFFC1F)==(0x7100001F|(v<<10)))
for i in np.nonzero(m)[0]:
    a=int(i)*4
    ins=list(md.disasm(img[a-12:a+8],a-12))
    print(f"{a:x}: "+" | ".join(f"{x.mnemonic} {x.op_str}" for x in ins))
