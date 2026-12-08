import sys,os,json,hashlib,zlib
H=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,os.path.join(os.path.dirname(H),'postgame','gen67','tools-q7'));sys.path.insert(0,H)
import bps,tools_plan
from amx3ds import Garc,Script,decode,lz11_decompress,lz11_compress,materialize,fnv
MAGIC=b'\xe0\xf1\x0a\x0a'
EQ,CONST,JZER,SYSREQ=0xC9,0xAB,0x35,0x87
SETS=[('S','gen7_sm','0004000000164800',['v1.0/all/romfs_ext','v1.2/all/romfs_ext'],['v1.0/features','v1.2/features'],''),
      ('M','gen7_sm','0004000000175E00',['v1.0/all/romfs_ext','v1.2/all/romfs_ext'],['v1.0/features','v1.2/features'],''),
      ('US','gen7_usum','00040000001B5000',['all/romfs_ext'],['features'],''),
      ('US','gen7_usum','00040000001B5000',['update-1.2/romfs_ext'],['features/update-1.2'],'12'),
      ('UM','gen7_usum','00040000001B5100',['all/romfs_ext'],['features'],''),
      ('UM','gen7_usum','00040000001B5100',['update-1.2/romfs_ext'],['features/update-1.2'],'12')]
sha=lambda b:hashlib.sha1(b).hexdigest()
crc=lambda b:'%08X'%(zlib.crc32(b)&0xFFFFFFFF)
def load(raw):
    packed=raw[:1]==b'\x11' and raw[4:8]!=MAGIC
    d=lz11_decompress(raw) if packed else raw
    return (Script(d) if d[4:8]==MAGIC else None),packed
def sites(S):
    code=S.code();ins=decode(code);names=S.natives();hit=[]
    for k in range(1,len(ins)-3):
        a,b,c=ins[k-1],ins[k],ins[k+1]
        if a[1]==SYSREQ and names[a[2][0]]==fnv('RomGetVersion') and b[1]==EQ and b[2][0] in (30,31,32,33) and c[1]==JZER:
            tgt=c[0]+c[2][0]//4;j=k+2;rows=[]
            while j+3<len(ins) and ins[j][0]<tgt and [x[1] for x in ins[j:j+4]]==[0xBC,0xBC,0xBC,SYSREQ]:
                rows.append((ins[j+1][2][0],ins[j+2][2][0],names[ins[j+3][2][0]]));j+=4
            if rows and ins[j][0]==tgt and len({r[2] for r in rows})==1: hit.append((b[0],b[2][0],rows))
    return hit
def edit(S):
    h=sites(S)
    vs=sorted(x[1] for x in h)
    if vs not in ([30,31],[32,33]): return None,h
    idx=[r[0] for x in h for r in x[2]]
    if len(set(idx))!=len(idx): return None,h
    code=list(S.code())
    for w,v,p in h:
        assert code[w]&0xFFFF==EQ and (code[w]>>16)==v
        code[w]=CONST|(1<<16)
    return S.build(code),h
def build(src):
    G=Garc(src);rep={};info=[]
    for i in range(G.count()):
        raw=G.get(i);S,packed=load(raw)
        if S is None: continue
        new,h=edit(S)
        if new is None: continue
        W={x[0] for x in h};S2=Script(new);assert decode(S2.code())==[((a[0],CONST,[1],a[3]) if a[0] in W else a) for a in decode(S.code())] and S2.data()==S.data() and S2.header[4:]==S.header[4:]
        out=lz11_compress(new) if packed else new
        if packed: assert lz11_decompress(out)==new
        rep[(i,0)]=out;info.append(dict(entry=i,packed=packed,sites=[(hex(w*4),v,p) for w,v,p in h],old_size=len(raw),new_size=len(out)))
    if len(rep)!=1: raise SystemExit('fossil seller script: %d matches'%len(rep))
    plan,total=G.rebuild(rep);t=materialize(plan,src,total);G2=Garc(t)
    for i,(vec,subs) in enumerate(G.entries):
        for b,_s,_e,_l in subs: assert G2.get(i,b)==rep.get((i,b),G.get(i,b))
    return t,info
if __name__=='__main__':
    REPO,IN=sys.argv[1],sys.argv[2];rep={}
    for k,folder,tid,rdirs,fdirs,gs in SETS:
        clean=open(os.path.join(IN,k+gs,'a/0/9/2'),'rb').read()
        for rdir,fdir in zip(rdirs,fdirs):
            base=os.path.join(REPO,folder,'azahar-mods',tid)
            ap=os.path.join(base,rdir,'a/0/9/2.bps');cp=os.path.join(base,fdir,'choices.a-0-9-2.bps')
            cur=bps.apply(clean,open(ap,'rb').read());assert bps.apply(clean,open(cp,'rb').read())==cur
            t,info=build(cur);p=tools_plan.make(clean,t);assert bps.apply(clean,p)==t
            open(ap,'wb').write(p);open(cp,'wb').write(p)
            rep['%s%s %s'%(k,gs,rdir)]=dict(clean=sha(clean),clean_crc=crc(clean),before=sha(cur),after=sha(t),after_crc=crc(t),size=(len(clean),len(cur),len(t)),patch_size=len(p),info=info)
    json.dump(rep,open(os.path.join(IN,'fossil7.json'),'w'),indent=1,default=str)
    for k,v in rep.items(): print(k,v['size'],v['after'][:12],v['info'])
