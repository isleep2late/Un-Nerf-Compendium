import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'probe4.py')).read().split('for g,p')[0])
from narcid import narc_index
sys.path.insert(0, os.path.join(PG,'e2-gen45','gen4'))
import blocks_gen4 as B7
G={'Diamond':'DP','Platinum':'PT','HeartGold':'HG'}
def movs_r1(A,p):
    h=u16(A,p)
    return h & 0xFF if (h>>8)==0x21 else None
for g,p in BASES.items():
    d = bytearray(open(os.path.join(PG,p),'rb').read())
    eng=B7.ENG[G[g]]
    ovs = {'DP':['arm9','ov6','ov5','ov11','ov16'],'PT':['arm9','ov104','ov16'],'HG':['arm9','ov80','ov12']}[G[g]]
    a=C6.load(d,'arm9'); A=bytes(a['data']); ram=a['ram']
    for key in ('trpoke','trdata','bt'):
        idx,tab=narc_index(A,ram,eng[key]); print(g,key,eng[key],'NARC index',idx,'table %08X'%tab)
        for reg in ovs:
            try: m=C6.load(d,reg)
            except SystemExit as e: print('  ',reg,e); continue
            B=bytes(m['data']); r=m['ram']
            for q in range(0,len(B)-1,2):
                hh=u16(B,q)
                hit = ((hh>>8)&0xF8)==0x20 and (hh>>8)&7==1 and hh&0xFF==idx if idx<256 else False
                if hit:
                    for k in range(2,12,2):
                        t=E2.bl_target(B,q+k,r)
                        if t: print('   %s %08X movs r1,#%d ; BL +%d -> %08X'%(reg,r+q,idx,k,t)); break
