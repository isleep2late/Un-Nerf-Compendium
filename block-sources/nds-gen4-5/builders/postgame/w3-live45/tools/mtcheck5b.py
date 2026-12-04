import sys,os,re
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from probe5 import *
for game in ['Black','White']:
    rom,c=load(game); a=bytes(c.arm9)
    for m in re.finditer(re.escape(bytes.fromhex('f8b5')) + b'..' + re.escape(bytes.fromhex('016827208001095880088142')), a, re.S):
        s=m.start(); print(game,'cand %08X'%(c.a9_ram+s), a[s:s+0x30].hex())
    L=[i for i in range(0,len(a)-3,4) if u32(a,i)==0x9D2C5680][0]
    print(dis(a,c.a9_ram,c.a9_ram+L-0x140,0x40)[:1500])
