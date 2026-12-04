import sys,numpy as np
im=open(sys.argv[1],'rb').read(); te=int(sys.argv[2],16)
w=np.frombuffer(im[:te&~3],dtype='<u4')
# cmp wN,#imm : subs wzr -> 0x7100001F | imm<<10 | rn<<5
iscmp=(w&0xFFC0001F)==0x7100001F
imm=(w>>10)&0xfff
want=set(int(x,16) for x in sys.argv[3].split(','))
win=int(sys.argv[4])
idx=list(np.nonzero(iscmp & np.isin(imm,list(want)))[0])
last=-10**9
for k,a in enumerate(idx):
    s=set(); j=k
    while j<len(idx) and idx[j]-a<win: s.add(int(imm[idx[j]])); j+=1
    if s>=want:
        if a-last>win: print(hex(a*4))
        last=a
