import struct,collections,sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import garc
from lz11 import compress
XY=[(0x10+0x30*i,12) for i in range(5)]+[(0x100,5),(0x114,5),(0x128,3),(0x134,3),(0x140,3),(0x14c,5),(0x160,5),(0x174,5)]
ORAS=[(0x0e,12),(0x3e,12),(0x6e,3),(0x7a,5),(0x8e,5),(0xa2,3),(0xae,3),(0xba,3),(0xc6,5),(0xda,5),(0xee,5)]
def load(path,kind):
    raw=open(path,'rb').read();fs=garc.read(raw);P={}
    if kind=='xy':
        for i,f in enumerate(fs):
            d=f[0];c=d[0]==0x11
            if c: d=garc.lz11(d)
            ident,subs=garc.mini(d)
            if ident==b'ZO' and len(subs)==4 and len(subs[3])==0x188: P[i]=subs[3]
    else:
        d=fs[-1][0]
        if d[0]==0x11: d=garc.lz11(d)
        ident,subs=garc.mini(d);assert ident==b'EN'
        for i,s in enumerate(subs):
            if len(s)==260: P[i]=s
    return raw,fs,P
def slots(e,lay):
    return [[struct.unpack_from('<HBB',e,o+4*k) for k in range(n)] for o,n in lay]
def merge(own,oth,lay):
    K=lambda x:x&0x7ff
    so={K(s[0]) for e in own.values() for t in slots(e,lay) for s in t if K(s[0])}
    st={K(s[0]) for e in oth.values() for t in slots(e,lay) for s in t if K(s[0])}
    ex=sorted(st-so);new={};placed=[];unplaced=[]
    for i in own:
        e=bytearray(own[i]);T=slots(own[i],lay);U=slots(oth[i],lay)
        for (o,n),cur,ot in zip(lay,T,U):
            cur=list(cur);orig=list(cur)
            want=[]
            for j,s in enumerate(ot):
                if K(s[0]) in ex and s[0] not in [c[0] for c in cur] and s[0] not in want: want.append(s[0])
            for x in want:
                js=[j for j,s in enumerate(ot) if s[0]==x]
                cnt=collections.Counter(c[0] for c in cur)
                cand=[k for k in range(n) if K(cur[k][0]) and cnt[cur[k][0]]>=2 and K(cur[k][0]) not in ex]
                own_ex=[k for k in range(n) if k in js and cnt[cur[k][0]]>=2]
                cand.sort(key=lambda k:(k not in js,min(abs(k-j) for j in js)))
                pick=cand or own_ex or [k for k in range(n) if cur[k][0]==0 and any(c[0] for c in cur)]
                if not pick: unplaced.append((i,o,x,js[0],ot[js[0]]));continue
                k=pick[0];j=min(js,key=lambda j:abs(j-k));cur[k]=(x,ot[j][1],ot[j][2])
                placed.append((i,o,k,K(x),x>>11,ot[j][1],ot[j][2],orig[k][0]))
            if cur!=orig:
                for k,s in enumerate(cur): struct.pack_into('<HBB',e,o+4*k,*s)
                assert {c[0] for c in orig if c[0]}<={c[0] for c in cur},(i,o)
        if bytes(e)!=own[i]: new[i]=bytes(e)
    cur={i:bytearray(new.get(i,own[i])) for i in own}
    left=[];have={p[3] for p in placed};oex=so-st
    for i,o,x,j,src in unplaced:
        if K(x) in have and not any(p[3]==K(x) and p[0]==i for p in placed): left.append((i,o,x));continue
        tot=collections.Counter(K(s[0]) for e in cur.values() for t in slots(bytes(e),lay) for s in t)
        n=dict(lay)[o];row=[struct.unpack_from('<HBB',cur[i],o+4*k) for k in range(n)]
        if x in [r[0] for r in row]: continue
        ok=[k for k in range(n) if K(row[k][0]) and K(row[k][0]) not in ex and tot[K(row[k][0])]>=2 and sum(1 for r in row if r[0]==row[k][0])<tot[K(row[k][0])]]
        ok.sort(key=lambda k:(K(row[k][0]) in oex,k!=j,abs(k-j)))
        if not ok: left.append((i,o,x));continue
        k=ok[0];d=row[k]
        struct.pack_into('<HBB',cur[i],o+4*k,x,src[1],src[2]);placed.append((i,o,k,K(x),x>>11,src[1],src[2],d[0]));new[i]=bytes(cur[i])
    return ex,new,placed,left
def pack_mini(ident,subs):
    n=len(subs);o=4+4*(n+1);offs=[]
    for s in subs: offs.append(o);o+=len(s)
    offs.append(o)
    return ident+struct.pack('<H',n)+struct.pack('<%dI'%(n+1),*offs)+b''.join(subs)
def repack_pack(d,subs_new):
    c=d[0]==0x11
    dec=garc.lz11(d) if c else d
    ident=dec[:2];nn=struct.unpack_from('<H',dec,2)[0];offs=struct.unpack_from('<%dI'%(nn+1),dec,4)
    new=bytearray(dec)
    for q,x in subs_new.items():
        assert len(x)==offs[q+1]-offs[q];new[offs[q]:offs[q+1]]=x
    new=bytes(new)
    if not c: return new
    z=compress(new);assert garc.lz11(z)==new;return z
def write_garc(raw,files_new):
    b=bytearray(raw)
    hs=struct.unpack_from('<I',b,4)[0];doff=struct.unpack_from('<I',b,0x10)[0]
    o=hs;fs=struct.unpack_from('<I',b,o+4)[0];o+=fs;p=o+12;cnt=struct.unpack_from('<I',b,o+8)[0]
    ent=[]
    for i in range(cnt):
        bits=struct.unpack_from('<I',b,p)[0];assert bits==1;ent.append(p+4);p+=16
    fit=all(len(files_new[i])<=struct.unpack_from('<I',b,ent[i]+4)[0]-struct.unpack_from('<I',b,ent[i])[0] for i in files_new)
    if fit:
        for i,x in files_new.items():
            s,e,l=struct.unpack_from('<3I',b,ent[i]);b[doff+s:doff+e]=x+b'\xff'*(e-s-len(x));struct.pack_into('<I',b,ent[i]+8,len(x))
        return bytes(b),True
    pad=4
    body=bytearray();big=0
    for i in range(cnt):
        s,e,l=struct.unpack_from('<3I',b,ent[i])
        x=files_new.get(i,bytes(b[doff+s:doff+s+l]))
        st=len(body);body+=x
        while len(body)%pad: body+=b'\xff'
        struct.pack_into('<3I',b,ent[i],st,len(body),len(x));big=max(big,len(x))
    out=bytearray(bytes(b[:doff])+bytes(body))
    assert len(out)<=len(raw),(len(out),len(raw))
    out+=b'\xff'*(len(raw)-len(out))
    struct.pack_into('<I',out,0x18,max(big,struct.unpack_from('<I',out,0x18)[0]))
    return bytes(out),False
def build(raw,fs,kind,new):
    if kind=='xy':
        files={i:repack_pack(fs[i][0],{3:x}) for i,x in new.items()}
    else:
        d=fs[-1][0];c=d[0]==0x11;dec=garc.lz11(d) if c else d
        ident,subs=garc.mini(dec);subs=list(subs)
        for i,x in new.items(): subs[i]=x
        nd=pack_mini(ident,subs);assert len(nd)==len(dec)
        files={len(fs)-1:(compress(nd) if c else nd)}
    return write_garc(raw,files)
