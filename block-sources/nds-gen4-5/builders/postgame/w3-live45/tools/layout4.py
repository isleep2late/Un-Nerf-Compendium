import os, sys, struct
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'probe4.py')).read().split('for g,p')[0])
BASES['Pearl']='dp/build-q4/Pearl_UnNerf_Postgame.nds'; BASES['SoulSilver']='hgss/out-q4/soulsilver-unnerf-postgame-UNTESTED.nds'
for g,p in BASES.items():
    d=open(os.path.join(PG,p),'rb').read()
    a9,a9s=u32(d,0x20),u32(d,0x2C)
    items=[('arm9',a9,a9+a9s),('arm7',u32(d,0x30),u32(d,0x30)+u32(d,0x3C)),('fnt',u32(d,0x40),u32(d,0x40)+u32(d,0x44)),('fat',u32(d,0x48),u32(d,0x48)+u32(d,0x4C)),('ovt9',u32(d,0x50),u32(d,0x50)+u32(d,0x54)),('ovt7',u32(d,0x58),u32(d,0x58)+u32(d,0x5C)),('banner',u32(d,0x68),u32(d,0x68)+0x840)]
    fat,fs=u32(d,0x48),u32(d,0x4C)
    for i in range(fs//8):
        s,e=struct.unpack_from('<2I',d,fat+8*i)
        if e>s and s<0x200000: items.append(('f%d'%i,s,e))
    items.sort(key=lambda x:x[1])
    print(g,'used %X len %X'%(u32(d,0x80),len(d)),' '.join('%s:%X-%X'%x for x in items[:8]))
