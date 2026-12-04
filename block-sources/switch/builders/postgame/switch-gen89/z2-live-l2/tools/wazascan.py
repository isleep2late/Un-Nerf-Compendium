import sys,numpy as np
im=open(sys.argv[1],'rb').read(); te=int(sys.argv[2],16)
w=np.frombuffer(im[:te&~3],dtype='<u4')
isl=(w&0xFFC00000)==0x79400000; imm=((w>>10)&0xfff)*2
iscmp=(w&0xFFC0001F)==0x7100001F; cimm=(w>>10)&0xfff
ldrhr=(w&0xFFE00C00)==0x78600800
c7=iscmp&((cimm==7)|(cimm==6))
W=int(sys.argv[3])
cs=np.cumsum(c7); rs=np.cumsum(ldrhr)
cand=np.nonzero(isl&(imm==0x12))[0]; last=-10**9
for a in cand:
    b=a+W
    if b>=len(w): break
    if cs[b]-cs[a]>=int(sys.argv[4]) and rs[b]-rs[a]>=int(sys.argv[5]):
        L=set(int(x) for x in imm[a:b][isl[a:b]])
        if {0x14,0x16,0x18}<=L:
            if a-last>W: print(hex(a*4))
            last=a
