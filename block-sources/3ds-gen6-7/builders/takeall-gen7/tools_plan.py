import bps
from amx3ds import Garc
def make(src,dst):
    A=Garc(src);Bg=Garc(dst);plan=[];pos=0
    def lit(n):
        nonlocal pos
        if n>0: plan.append((pos,n,None,dst[pos:pos+n]));pos+=n
    def cp(n,so):
        nonlocal pos
        if n>0: plan.append((pos,n,so,None));pos+=n
    lit(Bg.data_off)
    for (va,sa),(vb,sb) in zip(A.entries,Bg.entries):
        for (b1,s1,e1,l1),(b2,s2,e2,l2) in zip(sa,sb):
            assert Bg.data_off+s2==pos
            if l1==l2 and src[A.data_off+s1:A.data_off+s1+l1]==dst[Bg.data_off+s2:Bg.data_off+s2+l2]: cp(l2,A.data_off+s1)
            else: lit(l2)
            lit(Bg.data_off+e2-pos)
    lit(len(dst)-pos)
    p=bps.make(src,dst,plan)
    return p
