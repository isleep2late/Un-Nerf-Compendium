import sys,os,struct
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from probe5 import *
for game in ['Black','Black Version 2']:
    rom,c=load(game); d=rom.d
    items=[('arm9',u32(d,0x20),u32(d,0x20)+u32(d,0x2C)),('arm7',u32(d,0x30),u32(d,0x30)+u32(d,0x3C)),('fnt',u32(d,0x40),u32(d,0x40)+u32(d,0x44)),('fat',u32(d,0x48),u32(d,0x48)+u32(d,0x4C)),('ovt9',u32(d,0x50),u32(d,0x50)+u32(d,0x54)),('ovt7',u32(d,0x58),u32(d,0x58)+u32(d,0x5C)),('banner',u32(d,0x68),u32(d,0x68)+0x840)]
    for i in range(rom.fat_sz//8):
        s,e=rom.fat(i)
        if e>s and s<0x100000: items.append(('f%d'%i,s,e))
    items.sort(key=lambda x:x[1])
    print(game,'0x80 %X 0x210 %X twl %d len %X'%(u32(d,0x80),u32(d,0x210),d[0x12]&2,len(d)),' '.join('%s:%X-%X'%x for x in items[:9]))
