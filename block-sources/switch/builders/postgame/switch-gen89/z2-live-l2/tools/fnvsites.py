import sys,numpy as np
im=open(sys.argv[1],'rb').read(); te=int(sys.argv[2],16)
w=np.frombuffer(im[:te&~3],dtype='<u4')
movk=(w&0xFFFFFFE0)==(0xF2800000|(3<<21)|(0xcbf2<<5))
idx=np.nonzero(movk)[0]
print('fnv basis sites',len(idx))
isl=(w&0xFFC00000)==0x79400000; imm=((w>>10)&0xfff)*2
want=[int(x,16) for x in sys.argv[3].split(',')]
W=int(sys.argv[4])
for a in idx:
    lo=max(0,a-W); hi=a+W
    s=set(int(x) for x in imm[lo:hi][isl[lo:hi]])
    if all(v in s for v in want): print(hex(a*4))
