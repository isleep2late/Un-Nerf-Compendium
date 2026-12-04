import sys,numpy as np
im=open(sys.argv[1],'rb').read(); te=int(sys.argv[2],16)
w=np.frombuffer(im[:te&~3],dtype='<u4')
# ldrh wT,[xN,#imm]: 0x79400000 | imm12<<10 (scaled by 2)
isl=(w&0xFFC00000)==0x79400000
imm=((w>>10)&0xfff)*2
# function starts: "stp x29,x30,[sp,#-N]!" or "sub sp,sp" ... use ret positions as boundaries
isret=w==0xD65F03C0
want=set(int(x,16) for x in sys.argv[3].split(','))
win=int(sys.argv[4]) if len(sys.argv)>4 else 400
idx=np.nonzero(isl & np.isin(imm, list(want)))[0]
# group by proximity
res=[]
i=0
idx=list(idx)
for k,a in enumerate(idx):
    s=set(); j=k
    while j<len(idx) and idx[j]-a<win:
        s.add(int(imm[idx[j]])); j+=1
    if s>=want: res.append(a)
last=-10**9
for a in res:
    if a-last>win: print(hex(a*4))
    last=a
