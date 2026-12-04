import sys, numpy as np
img=open(sys.argv[1],'rb').read(); ts=int(sys.argv[2],16)
w=np.frombuffer(img[:ts-ts%4],dtype='<u4')
cmp64=((w & 0xFFFFFC1F)==(0x7100001F|(0x64<<10)))
prevbl=np.zeros_like(cmp64); 
isbl=((w & 0xFC000000)==0x94000000)
prevbl[1:]=isbl[:-1]
h=np.nonzero(cmp64 & prevbl)[0]
print(len(np.nonzero(cmp64)[0]), len(h))
from collections import Counter
idx=np.arange(len(w)); imm=(w & 0x03FFFFFF).astype(np.int64); imm=np.where(imm & 0x02000000, imm-0x04000000, imm); tgt=(idx+imm)*4
c=Counter(int(tgt[i-1]) for i in h)
for t,n in c.most_common(40): print(hex(t),n)
