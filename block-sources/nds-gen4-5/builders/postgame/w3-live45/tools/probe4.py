import os, sys, struct, re
HERE = os.path.dirname(os.path.abspath(__file__))
PG = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(PG, 'blocks7-gen4', 'tools'))
sys.path.insert(0, os.path.join(PG, 'caps-gen4'))
sys.path.insert(0, os.path.join(PG, 'e2-gen45', 'gen4'))
import caps_gen4 as C6, e2gen4 as E2
from g4lib import fnt_id
BASES = {'Diamond':'dp/build-q4/Diamond_UnNerf_Postgame.nds','Platinum':'platinum/out-q4c/Platinum_UnNerf_Postgame.nds','HeartGold':'hgss/out-q4/heartgold-unnerf-postgame-UNTESTED.nds'}
u32=lambda b,o: struct.unpack_from('<I',b,o)[0]
u16=lambda b,o: struct.unpack_from('<H',b,o)[0]
for g,p in BASES.items():
    d = bytearray(open(os.path.join(PG,p),'rb').read())
    a = C6.load(d,'arm9'); A=bytes(a['data']); ram=a['ram']
    cave,lit = E2.cave_addr(d)
    print(g, 'arm9 comp',a['comp'],'len %X'%len(A),'cave %08X free to 02000000: %d'%(cave,0x02000000-cave))
    ovt, ovn = u32(d,0x50), u32(d,0x54)//32
    for i in range(ovn):
        e=ovt+32*i; r=u32(d,e+4); sz=u32(d,e+8)
        if 0x01FF8000<=r<0x02000000: print('  ITCM overlay',i,'%08X %X'%(r,sz))
    for c in (0x9D2C5680,0xEFC60000,0x9908B0DF):
        hits=[ram+i for i in range(0,len(A)-3,4) if u32(A,i)==c]
        print('  lit %08X'%c,[hex(h) for h in hits])
