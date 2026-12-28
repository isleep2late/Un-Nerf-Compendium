import sys,re,collections,json
sys.path.insert(0,'tools')
L3={0x01,0x11,0x21,0x31,0x08,0xC2,0xC3,0xC4,0xCA,0xCC,0xCD,0xD2,0xD4,0xDA,0xDC,0xEA,0xFA}
L2={0x06,0x0E,0x16,0x1E,0x26,0x2E,0x36,0x3E,0x18,0x20,0x28,0x30,0x38,0xC6,0xCE,0xD6,0xDE,0xE6,0xEE,0xF6,0xFE,0xE0,0xF0,0xE8,0xF8,0xCB,0x10}
def off(b,a): return a if a<0x4000 else b*0x4000+a-0x4000
def load(p):
    d={}
    for l in open(p):
        m=re.match(r'(\w\w):(\w{4}) (\S+)$',l)
        if m: d[m[3]]=(int(m[1],16),int(m[2],16))
    return d
def ln(op): return 3 if op in L3 else 2 if op in L2 else 1
def pat(rom,o,back,n):
    rx=b'';p=o;ops=[]
    while p<o+n:
        l=ln(rom[p]); 
        if l==3: rx+=re.escape(rom[p:p+1])+b'(..)'; ops.append(p)
        elif rom[p] in(0x06,): rx+=re.escape(rom[p:p+1])+b'.'
        else: rx+=re.escape(rom[p:p+l])
        p+=l
    return re.compile(rx,re.S),ops
def find(en,S,jp,name,maxsites=60):
    b,a=S[name]; votes=collections.Counter(); 
    fns=sorted(off(*v) for k,v in S.items() if v[1]<0x8000)
    import bisect
    tgt=a.to_bytes(2,'little'); i=-1; c=0
    while c<maxsites:
        i=en.find(tgt,i+1)
        if i<0: break
        if en[i-1] not in L3: continue
        j=bisect.bisect_right(fns,i-1)-1; s=fns[j]
        for st in (s,)+((fns[j-1],) if j else ()):
            p=st; idx=[]
            while p<i-1: idx.append(p); p+=ln(en[p])
            if p!=i-1: continue
            for start in ([idx[-k] for k in (6,10,3) if len(idx)>=k]+[i-1]):
                hit=False
                for n in (i+2-start+14,i+2-start+24):
                    rx,ops=pat(en,start,0,n); ms=list(rx.finditer(jp))
                    if 1<=len(ms)<=6 and i-1 in ops:
                        q={int.from_bytes(m.group(1+ops.index(i-1)),'little') for m in ms}
                        if len(q)==1: votes[q.pop()]+=1; hit=True; break
                if hit: break
            c+=1; break
    return votes
if __name__=='__main__':
    key=sys.argv[1]; ek={'aka':'pocketred','midori':'pocketgreen','ao':'pocketblue'}[key]
    en=open('wk/en/%s.gbc'%ek,'rb').read(); S=load('wk/en/%s.sym'%ek); jp=open('../../v106/marowak/jp2/%s_new.gb'%key,'rb').read()
    src=''.join(open('src/'+f).read() for f in('unnerf_garden.asm','unnerf_garden_house.asm','unnerf_garden_route25.asm'))+' OldManText ViridianCityText7 UnNerfSideGrassBattle '
    al={'wStatusFlags3':'wd72d','hTextID':'hSpriteIndexOrTextID','wCurPartySpecies':'wcf91','wCurEnemyLevel':'wCurEnemyLVL','wCurSpecies':'wd0b5'}
    names=sorted({al.get(x,x) for x in re.findall(r'\b[A-Za-z_]\w+',src)}&set(S)); out={}
    for n in names:
        v=find(en,S,jp,n); out[n]=v.most_common(3)
        print('%-28s en %02x:%04x  %s'%(n,*S[n],' '.join('%04x x%d'%x for x in v.most_common(3))))
    json.dump({k:v[0][0] if v else None for k,v in out.items()},open('fa-%s.json'%key,'w'))
