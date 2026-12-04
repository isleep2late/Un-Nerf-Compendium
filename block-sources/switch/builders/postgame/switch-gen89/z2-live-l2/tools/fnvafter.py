import sys,numpy as np
im=open(sys.argv[1],'rb').read(); te=int(sys.argv[2],16)
w=np.frombuffer(im[:te&~3],dtype='<u4')
movk=(w&0xFFFFFFE0)==(0xF2800000|(3<<21)|(0xcbf2<<5))
isl=(w&0xFFC00000)==0x79400000; imm=((w>>10)&0xfff)*2
iscmp=(w&0xFFC0001F)==0x7100001F; cimm=(w>>10)&0xfff
W=int(sys.argv[3])
idx=np.nonzero(movk)[0]; last=-999
for a in idx:
    if a-last<30: last=a; continue
    last=a
    L=set(int(x) for x in imm[a:a+W][isl[a:a+W]]); C=set(int(x) for x in cimm[a:a+W][iscmp[a:a+W]])
    if {0x14,0x16,0x18,0x1a,0x1c,0x1e}<=L and {0x15,0x1f}<=C: print(hex(a*4))
