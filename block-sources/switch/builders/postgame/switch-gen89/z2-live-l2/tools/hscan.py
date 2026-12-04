import sys,struct,numpy as np
im=open(sys.argv[1],'rb').read(); te=int(sys.argv[2],16)
w=np.frombuffer(im[:te&~3],dtype='<u4')
mz=(w&0x80800000)==0x80800000  # movz/movk 64
cand={}
sel=np.nonzero(((w&0xFF800000)==0xD2800000)|((w&0xFF800000)==0xF2800000))[0]
hw=(w>>21)&3; imm=(w>>5)&0xffff
for a in sel: cand.setdefault((int(hw[a]),int(imm[a])),set()).add(int(a))
for s in sys.argv[3:]:
    K=int(s,16); parts=[(K>>(16*h))&0xffff for h in range(4)]
    hits=[]
    for a in cand.get((0,parts[0]),[]):
        if all(any(b in cand.get((h,parts[h]),()) for b in range(a-10,a+11)) for h in (1,2,3)): hits.append(hex(a*4))
    for b in (struct.pack('<Q',K),):
        d=[];i=im.find(b)
        while i>=0 and len(d)<5: d.append(hex(i)); i=im.find(b,i+1)
    print(s,hits[:8],d)
