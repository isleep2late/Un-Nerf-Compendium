import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from probe5 import *
for game in ['Black','White','Black Version 2','White Version 2']:
    rom,c=load(game); a=c.arm9
    L=[i for i in range(0,len(a)-3,4) if u32(a,i)==0x9D2C5680][0]
    s=L-0x128
    print(game,'%08X'%(c.a9_ram+s),bytes(a[s:s+24]).hex())
