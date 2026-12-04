import os, sys
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'probe4.py')).read().split('for g,p')[0])
BASES['Pearl']='dp/build-q4/Pearl_UnNerf_Postgame.nds'; BASES['SoulSilver']='hgss/out-q4/soulsilver-unnerf-postgame-UNTESTED.nds'
from narcid import narc_index
sys.path.insert(0, os.path.join(PG,'e2-gen45','gen4'))
import blocks_gen4 as B7
G={'Diamond':'DP','Pearl':'DP','Platinum':'PT','HeartGold':'HG','SoulSilver':'HG'}
def tails(B, r):
    out=[]
    for q in range(0,len(B)-1,2):
        if u16(B,q)!=0x4718: continue
        for k in range(2,12,2):
            p=q-k
            h=u16(B,p)
            if h>>8==0x4B:
                L=((p+4)&~3)+(h&0xFF)*4
                if L+4<=len(B): out.append((r+p, r+q, u32(B,L), r+L, B[p:q+2]))
                break
    return out
for g,p in BASES.items():
    d = bytearray(open(os.path.join(PG,p),'rb').read())
    eng=B7.ENG[G[g]]
    a=C6.load(d,'arm9'); A=bytes(a['data']); ram=a['ram']
    ids={k:narc_index(A,ram,eng[k])[0] for k in ('trpoke','bt')}
    print(g, ids)
    for reg in ['arm9', E2.facility_module(None,G[g])]:
        m=C6.load(d,reg); B=bytes(m['data']); r=m['ram']
        for st,bx,lit,litat,code in tails(B,r):
            hs=[u16(code,i) for i in range(2,len(code)-2,2)]
            mv=[h&0xFF for h in hs if h>>8==0x21]
            swap = 0x1C0B in hs and 0x1C11 in hs
            for k,v in ids.items():
                if v in mv or (swap and k=='bt'):
                    print('  %s %s fn %08X lit@%08X = %08X code %s'%(reg,k,st,litat,lit,code.hex()))
