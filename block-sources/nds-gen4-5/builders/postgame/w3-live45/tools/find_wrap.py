import os, sys
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'probe4.py')).read().split('for g,p')[0])
from narcid import narc_index
sys.path.insert(0, os.path.join(PG,'e2-gen45','gen4'))
import blocks_gen4 as B7
G={'Diamond':'DP','Platinum':'PT','HeartGold':'HG'}
for g,p in BASES.items():
    d = bytearray(open(os.path.join(PG,p),'rb').read())
    eng=B7.ENG[G[g]]
    a=C6.load(d,'arm9'); A=bytes(a['data']); ram=a['ram']
    for key in ('trdata','trpoke','bt'):
        idx,_=narc_index(A,ram,eng[key])
        for reg in ['arm9']+{'DP':['ov6','ov5'],'PT':['ov104','ov5'],'HG':['ov80','ov1']}[G[g]]:
            m=C6.load(d,reg); B=bytes(m['data']); r=m['ram']
            if idx<256: pats=[(bytes([0x02,0x1c,0x08,0x1c,idx,0x21]),'r2=r0 r0=r1'),(bytes([0x0b,0x1c,0x11,0x1c,0x1a,0x1c,idx,0x21]) ,'x')]
            for pat,nm in pats:
                q=B.find(pat)
                while q>=0:
                    for k in range(len(pat),len(pat)+8,2):
                        t=E2.bl_target(B,q+k,r)
                        if t: print(g,key,idx,reg,'%08X'%(r+q),nm,'BL@%08X -> %08X'%(r+q+k,t)); break
                    q=B.find(pat,q+1)
