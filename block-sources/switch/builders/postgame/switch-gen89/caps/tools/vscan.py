import sys, numpy as np, capstone, re
md=capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
img=open(sys.argv[1],'rb').read(); ts=int(sys.argv[2],16)
w=np.frombuffer(img[:ts-ts%4],dtype='<u4')
blr=np.nonzero((w & 0xFFFFFC1F)==0xD63F0000)[0]
from collections import Counter
c=Counter(); ex={}
for i in blr:
    p=int(w[i-1])
    if (p & 0xFFC00000)!=0xF9400000: continue
    off=((p>>10)&0xFFF)*8
    a=int(i)*4
    for x in md.disasm(img[a+4:a+4+4*int(sys.argv[3])],a+4):
        s=f"{x.mnemonic} {x.op_str}"
        if re.search(r'^(cmp|mov) w\d+, #0x6[345]$',s) or re.search(r'^cmp w\d+, #0x1f[de]$',s):
            c[(off,s.split(',')[1].strip())]+=1; ex.setdefault((off,s.split(',')[1].strip()),[]).append(f"{a:x}->{x.address:x}")
        if x.mnemonic in ('bl','blr','ret','b'): break
for k,v in c.most_common(30): print(hex(k[0]),k[1],v,ex[k][:8])
