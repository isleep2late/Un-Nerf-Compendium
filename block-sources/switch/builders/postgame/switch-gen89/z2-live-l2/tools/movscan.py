import sys,numpy as np,collections
im=open(sys.argv[1],'rb').read(); te=int(sys.argv[2],16)
w=np.frombuffer(im[:te&~3],dtype='<u4')
want=[int(x,16) for x in sys.argv[3].split(',')]
win=int(sys.argv[4])
# mov wN,#imm (movz 32): 0x52800000 | imm<<5 | rd ; any rd
ismov=(w&0xFFE00000)==0x52800000
imm=(w>>5)&0xffff
pos={v:np.nonzero(ismov&(imm==v))[0] for v in want}
base=pos[want[-1]]
hits=[]
for a in base:
    if all(((pos[v]>a-win)&(pos[v]<a+win)).any() for v in want): hits.append(a)
last=-10**9
for a in hits:
    if a-last>win: print(hex(a*4))
    last=a
