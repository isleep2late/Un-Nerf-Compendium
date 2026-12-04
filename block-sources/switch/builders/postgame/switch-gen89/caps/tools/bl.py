import sys, numpy as np
img=open(sys.argv[1],'rb').read(); ts=int(sys.argv[2],16)
w=np.frombuffer(img[:ts-ts%4],dtype='<u4')
idx=np.arange(len(w))
isbl=((w & 0xFC000000)==0x94000000)|((w & 0xFC000000)==0x14000000)
imm=(w & 0x03FFFFFF).astype(np.int64)
imm=np.where(imm & 0x02000000, imm-0x04000000, imm)
tgt=(idx+imm)*4
for t in sys.argv[3:]:
    T=int(t,16); hits=np.nonzero(isbl & (tgt==T))[0]*4
    print(t, [hex(h) for h in hits][:60], len(hits))
