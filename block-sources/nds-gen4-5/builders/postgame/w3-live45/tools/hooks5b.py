import sys,os,re
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from probe5 import *
from lglink import tail_wrappers
rom,c=load('Black'); lit=0x02048F4C
for k,v in sorted(c.ov.items()):
    B=bytes(v['data'])
    for fn,la,code,pre in tail_wrappers(B,v['ram'],lit):
        print('ov%d wrapper %08X lit@%08X code %s pre %s'%(k,fn,la,code.hex(),pre.hex()))
    n=sum(1 for i in range(0,len(B)-3,4) if u32(B,i)==lit)
    if n: print('ov%d literal count %d'%(k,n))
print('E2 sites ov:', [ (k, hex(v['ram'])) for k,v in c.ov.items() if k in (20,21,22,51,52,53,54,55,56,57,58,59,60)][:5])
