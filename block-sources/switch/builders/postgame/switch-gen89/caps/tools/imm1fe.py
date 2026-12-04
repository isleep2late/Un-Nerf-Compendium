import sys, numpy as np, capstone
md=capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
img=open(sys.argv[1],'rb').read(); ts=int(sys.argv[2],16)
w=np.frombuffer(img[:ts-ts%4],dtype='<u4')
addsub=((w & 0x1F000000)==0x11000000)
imm=(w>>10)&0xFFF
m=np.nonzero(addsub & ((imm==0x1fe)|(imm==0x1fd)) & (((w>>22)&1)==0))[0]
for i in m:
    a=int(i)*4
    x=next(md.disasm(img[a:a+4],a))
    if x.mnemonic=='cmp': continue
    print(f"{a:x}: "+" | ".join(f"{y.mnemonic} {y.op_str}" for y in md.disasm(img[a-12:a+12],a-12)))
