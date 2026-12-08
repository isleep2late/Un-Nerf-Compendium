import sys,os,struct,subprocess,tempfile
H=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,H)
from crofile import Cro
BASE=0x01000000
SB=0x100000
TRAP=0x0F000000
def w(d,o): return struct.unpack_from('<I',d,o)[0]
def bl_to(d,base,a):
    x=w(d,a-base);assert (x>>25)&7==5,hex(a)
    o=x&0xFFFFFF
    if o&0x800000: o-=1<<24
    return a+8+4*o
def is_bl(x): return (x>>24)&0xF==0xB and (x>>28)!=0xF
def is_b(x): return (x>>24)&0xF==0xA
def branch(at,to,link):
    return (0xE<<28)|((0xB if link else 0xA)<<24)|(((to-at-8)>>2)&0xFFFFFF)
def imm(x):
    v=x&0xFF;n=((x>>8)&0xF)*2
    return ((v>>n)|(v<<(32-n)))&0xFFFFFFFF
def load(cro,crs):
    st=Cro(crs);c=Cro(cro);un=[]
    def res(k):
        if k[0]=='anon' and k[1]=='|static|': return st.segoff(k[2])
        un.append(k);return TRAP+4*len(un)
    return c,c.load(BASE,res),un
def stubs(img):
    r={}
    for o in range(0,len(img)-7,4):
        if w(img,o)==0xE51FF004: r[BASE+o]=w(img,o+4)
    return r
def native(img,name):
    s=img.find(name.encode()+b'\0');assert s>0 and img.find(name.encode()+b'\0',s+1)<0
    p=struct.pack('<I',BASE+s);i=img.find(p);assert i>=0 and img.find(p,i+1)<0
    return w(img,i+4)
def code_callers(code,targets):
    r=[]
    for o in range(0,len(code)-3,4):
        x=w(code,o)
        if is_bl(x) or (is_b(x) and x>>28==0xE):
            if bl_to(code,SB,SB+o) in targets: r.append(SB+o)
    return r
def fstart(code,a):
    o=a-SB
    while (w(code,o)&0xFFFF4000)!=0xE92D4000: o-=4
    return SB+o
def resolve_static(code):
    n=len(code)//4;W=struct.unpack('<%dI'%n,code[:4*n])
    cmp24c=[SB+4*i for i in range(n) if W[i]&0xFFF0FFFF==0xE3500F93]
    cmp268=set(SB+4*i for i in range(n) if W[i]&0xFFF0FFFF==0xE3500F9A)
    hit=[a for a in cmp24c if any(abs(a-b)<0x40 for b in cmp268)]
    fe=set(fstart(code,a) for a in hit);assert len(fe)==1,fe
    canevo=fe.pop()
    c1=code_callers(code,{canevo});assert len(c1)==1
    f1=fstart(code,c1[0])
    c2=[a for a in code_callers(code,{f1}) if a-fstart(code,a)<0x80];assert len(c2)==1
    evo=fstart(code,c2[0])
    after=[a for a in range(c2[0]+4,c2[0]+0x30,4) if is_bl(w(code,a-SB))]
    change=bl_to(code,SB,after[0])
    return dict(CANEVO=canevo,TRADEEVO=f1,EVO=evo,EVOLVE=change)
def resolve(cro,crs,code):
    c,img,un=load(cro,crs);S=stubs(img)
    r=resolve_static(code)
    f=native(img,'CallFieldTradeDemo');r['native']=f
    o=f-BASE;end=o
    while w(img,end)!=0xE8BD8FF0: end+=4
    end2=end+4
    while w(img,end2)!=0xE8BD8FF0: end2+=4
    rng=range(o,end2+4,4)
    h1=[a for a in rng if w(img,a)==0xE5980000 and w(img,a+4)&0xFFFFF000==0xE2801000 and w(img,a+8)&0xFFFFF000==0xE2811000 and w(img,a+12)==0xE1A00009]
    assert len(h1)==1;h1=h1[0];r['H1']=BASE+h1
    sw=[a for a in rng if a>h1 and w(img,a)==0xE35B00FE];assert len(sw)==1;sw=sw[0];r['SWAP']=BASE+sw
    z=[a for a in range(h1,sw,4) if w(img,a)==0xE5980000 and w(img,a+4)==0xE1A01009 and w(img,a+8)&0xFFFF0000==0xE2800000 and w(img,a+12)&0xFFF00000==0xE2800000]
    assert len(z)==1;z=z[0];r['ZA']=imm(w(img,z+8));r['ZB']=imm(w(img,z+12))
    rec=record_offset(img)
    r['RA'],r['RB']=rec
    h2=[a for a in rng if a>sw and w(img,a)==0xE1B04000 and is_bl(w(img,a-4))];assert len(h2)>=1;h2=h2[0];r['H2']=BASE+h2
    r['FETCH']=S[bl_to(img,BASE,BASE+h2-4)]
    pb=[a for a in rng if a>sw and a<sw+0x10 and (w(img,a)>>24)==0x0A];assert len(pb)==1
    party=bl_to(img,BASE,BASE+pb[0])-BASE;r['PARTY']=BASE+party
    cc=[a for a in range(party,party+0x80,4) if is_bl(w(img,a)) and S.get(bl_to(img,BASE,BASE+a)) is not None]
    cps=[a for a in cc if w(img,a-4)==0xE1A02004 and w(img,a-8)&0xFFFFF000==0xE59D1000]
    assert len(cps)==1;r['COPYCTOR']=S[bl_to(img,BASE,BASE+cps[0])]
    h3=[a for a in range(cps[0],cps[0]+0x20,4) if w(img,a)==0xE1A00004 and is_bl(w(img,a+4))];assert len(h3)==1;r['H3']=BASE+h3[0]
    ser=[a for a in range(r['COPYCTOR'],r['COPYCTOR']+0x80,4) if w(code,a-SB)==0xE595000C and is_bl(w(code,a+4-SB))];assert len(ser)==1
    r['SER']=bl_to(code,SB,ser[0]+4)
    for k in ('H1','H2','H3','SWAP'):
        assert not any(t==r[k]-BASE for t in reloc_targets(c)),k
    tend=c.segs[0][0]+c.segs[0][1];r['code_end']=tend
    return r
def record_offset(img):
    import collections
    cnt=collections.Counter()
    for o in range(0,len(img)-8,4):
        a=w(img,o);b=w(img,o+4)
        if a&0xFFF00000==0xE2800000 and b&0xFFF00000==0xE2800000 and ((b>>16)&15)==((b>>12)&15)==((a>>12)&15):
            v=imm(a)+imm(b)
            if 0x1C000<v<0x1D000: cnt[(imm(a),imm(b))]+=1
    if not cnt: return (0,0)
    assert len(cnt)==1
    return list(cnt)[0]
def reloc_targets(c):
    out=set()
    for t,ty,ts,_,_,add in c.relocs(): out.add(c.segoff(t))
    for n,bt in c.named_imports():
        for t,ty,add in bt: out.add(c.segoff(t))
    for mn,idx,anon in c.modules():
        for _,bt in idx+anon:
            for t,ty,add in bt: out.add(c.segoff(t))
    return out
def assemble(cave,sym):
    t=tempfile.mkdtemp()
    subprocess.check_call(['arm-none-eabi-as','-mcpu=mpcore','-o',t+'/c.o',os.path.join(H,'selftrade6.s')]+sum([['--defsym','%s=%d'%(k,v)] for k,v in sym.items() if k in('ZA','ZB','RA','RB')],[]))
    subprocess.check_call(['arm-none-eabi-ld','-e','c1','-Ttext=0x%x'%cave,'-o',t+'/c.elf',t+'/c.o']+['--defsym=%s=0x%x'%(k,v) for k,v in sym.items() if k not in('ZA','ZB','RA','RB')])
    subprocess.check_call(['arm-none-eabi-objcopy','-O','binary','-j','.text',t+'/c.elf',t+'/c.bin'])
    nm=subprocess.check_output(['arm-none-eabi-nm',t+'/c.elf']).decode()
    syms={l.split()[2]:int(l.split()[0],16) for l in nm.splitlines() if len(l.split())==3}
    blob=open(t+'/c.bin','rb').read()
    for f in os.listdir(t): os.remove(os.path.join(t,f))
    os.rmdir(t)
    return blob,syms
def build(clean,cur,crs,code):
    r=resolve(clean,crs,code)
    d=bytearray(cur)
    c=Cro(clean);rt=reloc_targets(c)
    for k in ('H1','H2','H3'): assert w(cur,r[k]-BASE)==w(clean,r[k]-BASE),k
    cave_off=(r['code_end']+0xF)&~0xF
    cave=BASE+cave_off
    sym=dict(H1RET=r['H1']+4,SWAP=r['SWAP'],SER=r['SER'],EVO=r['EVO'],ZA=r['ZA'],ZB=r['ZB'],RA=r['RA'],RB=r['RB'])
    blob,s=assemble(cave,sym)
    assert cave_off+len(blob)<=((r['code_end']+0xFFF)&~0xFFF)
    assert not any(d[cave_off:cave_off+len(blob)]) and not any(cave_off<=t<cave_off+len(blob)+4 for t in rt)
    d[cave_off:cave_off+len(blob)]=blob
    struct.pack_into('<I',d,r['H1']-BASE,branch(r['H1'],s['c1'],False))
    struct.pack_into('<I',d,r['H2']-BASE,branch(r['H2'],s['c2'],True))
    struct.pack_into('<I',d,r['H3']-BASE,branch(r['H3'],s['c3'],True))
    r.update(cave=cave,blob=len(blob),c1=s['c1'],c2=s['c2'],c3=s['c3'])
    return bytes(d),r
