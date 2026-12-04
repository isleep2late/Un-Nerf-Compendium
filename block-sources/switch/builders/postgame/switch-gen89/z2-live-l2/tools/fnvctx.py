import sys,numpy as np
im=open(sys.argv[1],'rb').read(); te=0x343fc90
w=np.frombuffer(im[:te&~3],dtype='<u4')
movk=(w&0xFFFFFFE0)==(0xF2800000|(3<<21)|(0xcbf2<<5))
isl=(w&0xFFC00000)==0x79400000; imm=((w>>10)&0xfff)*2
isbl=(w>>26)==0x25
idx=np.nonzero(movk)[0]
seen=set()
for a in idx:
    if any(abs(a-b)<20 for b in seen): continue
    seen.add(a)
    pre=[int(imm[k]) for k in range(a-24,a) if isl[k]]
    post=sorted(set(int(imm[k]) for k in range(a,a+300) if isl[k]))
    if pre and pre[-1]==4 and 0x14 in post and 0x1e in post:
        print(hex(a*4),'pre',pre[-3:],'post',[hex(x) for x in post])
