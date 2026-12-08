from enc7 import *
import collections,json,sys,struct
def species_all(P,key=lambda x:x&0x7ff):
    s=set()
    for i in P:
        for z in P[i][2]:
            for o,h,sl in tables(z):
                for x in sl:
                    if x&0x7ff: s.add(key(x))
    return s
def merge(own,oth,form=False):
    K=(lambda x:x&0xFFFF) if form else (lambda x:x&0x7ff)
    so=species_all(own,K);st=species_all(oth,K)
    ex=sorted(st-so)
    newp={};placed=[];unplaced=[];hdr=[]
    for i in own:
        subs=[bytearray(z) for z in own[i][2]];ch=False
        for zi,(zo,zt) in enumerate(zip(subs,oth[i][2])):
            for (o,ho,slo),(_,ht,slt) in zip(tables(bytes(zo)),tables(zt)):
                cur=list(slo);added=[];fb={};rates=bytearray(ho)
                rows=[list(range(r*10,r*10+10)) for r in range(8)]+[list(range(80,86))]
                for row in rows:
                    want=[]
                    for j in row:
                        x=slt[j]
                        if K(x) in ex and x not in [cur[k] for k in row] and x not in want: want.append(x)
                    for x in want:
                        cnt=collections.Counter(cur[k] for k in row)
                        cand=[k for k in row if cur[k]&0x7ff and cnt[cur[k]]>=2 and K(cur[k]) not in ex]
                        pref=[k for k in cand if slt[k]==x]
                        pick=(pref or cand)
                        if not pick:
                            r0=row[0];jp=[k-r0 for k in row if slt[k]==x][0]
                            if r0>=80: unplaced.append((i,zi,o,x));continue
                            if x not in fb: 
                                free=[p for p in range(10) if all(cur[r*10+p]==0 for r in range(8)) and p not in [v[0] for v in fb.values()]]
                                if not free: unplaced.append((i,zi,o,x));continue
                                fb[x]=(free[0],jp)
                            k=r0+fb[x][0];cur[k]=x;added.append(x);continue
                        k=pick[0];cur[k]=x;added.append(x)
                for x,(p,jp) in fb.items():
                    h2=rates[2+jp]//2;assert h2>0;rates[2+p]=h2;rates[2+jp]-=h2
                if cur!=slo:
                    struct.pack_into('<86I',zo,o+12,*cur);ch=True
                    if fb: zo[o+2:o+12]=rates[2:12];assert sum(rates[2:12])==sum(ho[2:12]);hdr.append((i,zi,o,'rates',ho.hex(),bytes(rates).hex()))
                    lo,hi=max(ho[0],ht[0]),min(ho[1],ht[1])
                    if (lo,hi)!=(ho[0],ho[1]):
                        assert lo<=hi;zo[o]=lo;zo[o+1]=hi;hdr.append((i,zi,o,ho[:2].hex(),bytes([lo,hi]).hex()))
                    for x in sorted(set(added)): placed.append((i,zi,o,x&0x7ff,x>>11,zo[o],zo[o+1]))
                    assert set(c for c in slo if c)<=set(c for c in cur if c),(i,zi)
        if ch: newp[i]=subs
    return ex,newp,placed,unplaced,hdr
if __name__=='__main__':
    _,A=load(sys.argv[1]);_,B=load(sys.argv[2])
    ex,newp,placed,un,hdr=merge(A,B)
    print('ex',ex,'packs',len(newp),'placed',len(placed),'unplaced',len(un),'hdr',hdr)
    print(collections.Counter((p[3],p[4]) for p in placed))
    print(un[:20])
