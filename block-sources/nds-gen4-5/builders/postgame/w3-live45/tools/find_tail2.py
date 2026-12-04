import os, sys
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'find_tail.py')).read().split('for g,p in BASES.items():')[0])
RW={'DP':0x020064F1,'PT':0x02006AA5,'HG':0x02007509}
for g,p in BASES.items():
    d = bytearray(open(os.path.join(PG,p),'rb').read())
    for reg in ['arm9', E2.facility_module(None,G[g])]:
        m=C6.load(d,reg); B=bytes(m['data']); r=m['ram']
        for st,bx,lit,litat,code in tails(B,r):
            if lit==RW[G[g]]:
                o=st-r
                print(g,reg,'%08X'%st,'pre',B[o-6:o].hex(),'code',code.hex())
