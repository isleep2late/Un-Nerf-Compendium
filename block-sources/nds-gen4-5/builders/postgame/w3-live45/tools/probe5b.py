import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from probe5 import *
rom,c=load('Black Version 2')
a=c.arm9; r=c.a9_ram
print(dis(a,r,0x02030724,0x10)); print(dis(a,r,0x0204a928,0xc))
v=c.ov[12]; print(dis(v['data'],v['ram'],0x021627b0,0x10))
print('MT', dis(a,r,0x02043f2c,0x10))
