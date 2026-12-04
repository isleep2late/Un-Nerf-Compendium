import sys,struct,numpy as np
def fnv(s):
    h=0xcbf29ce484222325
    for c in s.encode(): h^=c; h=(h*0x100000001b3)&0xffffffffffffffff
    return h
im=open(sys.argv[1],'rb').read(); te=int(sys.argv[2],16)
w=np.frombuffer(im[:te&~3],dtype='<u4')
movz=(w&0xFF800000)==0xD2800000; movk=(w&0xFF800000)==0xF2800000
imm=(w>>5)&0xffff; hw=(w>>21)&3
cand={}
for a in np.nonzero(movz|movk)[0]: cand.setdefault((int(hw[a]),int(imm[a])),[]).append(int(a))
for s in sys.argv[3:]:
    K=fnv(s); parts=[(K>>(16*h))&0xffff for h in range(4)]
    hits=[]
    for a in cand.get((0,parts[0]),[]):
        ok=all(any(b in cand.get((h,parts[h]),[]) for b in range(a-8,a+9)) for h in (1,2,3))
        if ok: hits.append(hex(a*4))
    d=im.find(struct.pack('<Q',K))
    print(s,hex(K),hits[:10],'data' if d>=0 else '',hex(d) if d>=0 else '')
