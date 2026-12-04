import sys, numpy as np, capstone, re
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
img=open(sys.argv[1],'rb').read(); ts=int(sys.argv[2],16); win=int(sys.argv[3])
w=np.frombuffer(img[:ts-ts%4],dtype='<u4'); idx=np.arange(len(w))
isbl=((w & 0xFC000000)==0x94000000)|((w & 0xFC000000)==0x14000000)
imm=(w & 0x03FFFFFF).astype(np.int64); imm=np.where(imm & 0x02000000, imm-0x04000000, imm); tgt=(idx+imm)*4
pat=re.compile(r'(cmp|mov|ccmp|cmn) w\d+, #0x6[345]\b|#0x6[345]\b')
seen=set()
for t in sys.argv[4:]:
    T=int(t,16)
    for h in np.nonzero(isbl & (tgt==T))[0]*4:
        h=int(h)
        for i in md.disasm(img[h+4:h+4+4*win], h+4):
            s=f"{i.mnemonic} {i.op_str}"
            if pat.search(s) and i.address not in seen:
                seen.add(i.address); print(f"{t} call {h:x} -> {i.address:x}: {i.bytes.hex()} {s}")
            if i.mnemonic in ("ret",) and not __import__("os").environ.get("NORET"): break
