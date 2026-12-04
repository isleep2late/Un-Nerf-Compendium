import sys, numpy as np, capstone, re
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
img=open(sys.argv[1],'rb').read(); ts=int(sys.argv[2],16); T=int(sys.argv[3],16); val=sys.argv[4]
w=np.frombuffer(img[:ts-ts%4],dtype='<u4'); idx=np.arange(len(w))
isbl=((w & 0xFC000000)==0x94000000)
imm=(w & 0x03FFFFFF).astype(np.int64); imm=np.where(imm & 0x02000000, imm-0x04000000, imm); tgt=(idx+imm)*4
n=0
for h in np.nonzero(isbl & (tgt==T))[0]:
    a=int(h)*4
    pre=list(md.disasm(img[a-16:a],a-16))
    if not any(x.mnemonic=='mov' and x.op_str.startswith('w1,') and x.op_str.endswith(val) for x in pre): continue
    n+=1
    for x in md.disasm(img[a+4:a+4+4*12],a+4):
        s=f"{x.mnemonic} {x.op_str}"
        if re.search(r'#0x6[345]\b',s): print(f"call {a:x} -> {x.address:x}: {x.bytes.hex()} {s}")
print('calls',n)
