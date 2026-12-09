import sys,os,json,hashlib,zlib
H=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,H);sys.path.insert(0,os.path.join(os.path.dirname(H),'takeall-gen7'))
import selftrade7 as T
import bps,tools_plan,patchfmt
from amx3ds import Garc
from text67 import decode_text
sha=lambda b:hashlib.sha1(b).hexdigest()
crc=lambda b:'%08X'%(zlib.crc32(b)&0xFFFFFFFF)
SETS={'sm':[('S','gen7_sm','0004000000164800','v1.0/all','',0x595E00),('S','gen7_sm','0004000000164800','v1.2/all','12',0x597E00),
            ('M','gen7_sm','0004000000175E00','v1.0/all','',0x595E00),('M','gen7_sm','0004000000175E00','v1.2/all','12',0x597E00)],
      'usum':[('US','gen7_usum','00040000001B5000','all','',0x5B9E00),('US','gen7_usum','00040000001B5000','update-1.2','12',0x5BBE00),
              ('UM','gen7_usum','00040000001B5100','all','',0x5B9E00),('UM','gen7_usum','00040000001B5100','update-1.2','12',0x5BBE00)]}
def src(IN,k,gs,p):
    q=os.path.join(IN,k+gs,p)
    return open(q if os.path.exists(q) else os.path.join(IN,k,p),'rb').read()
def w(p,b):
    os.makedirs(os.path.dirname(p),exist_ok=True);open(p,'wb').write(b)
def main(REPO,IN,fam,OUT):
    rep={}
    for k,folder,tid,mods,gs,cave in SETS[fam]:
        base=os.path.join(REPO,folder,'azahar-mods',tid,mods)
        rf=os.path.join(base,'romfs_ext') if os.path.isdir(os.path.join(base,'romfs_ext')) else base
        ef=os.path.join(base,'exefs') if os.path.isdir(os.path.join(base,'exefs')) else os.path.join(os.path.dirname(base),'all','exefs')
        r={}
        clean=src(IN,k,gs,'code.bin') if gs=='' else open(os.path.join(IN,k+gs,'code.bin'),'rb').read()
        cb=os.path.join(ef,'code.bps');ci=os.path.join(ef,'code.ips')
        cur=bps.apply(clean,open(cb,'rb').read())
        if os.path.exists(ci): assert patchfmt.ips_apply(clean,open(ci,'rb').read())==cur
        new,info=T.build_code(clean,cur,cave)
        p=patchfmt.bps_make(clean,new);w(cb,p)
        if os.path.exists(ci): w(ci,patchfmt.ips_make(clean,new))
        w(os.path.join(OUT,k+gs,'code.bin'),new)
        r['code']=dict(clean=sha(clean),before=sha(cur),after=sha(new),after_crc=crc(new),**{a:(hex(b) if isinstance(b,int) else b) for a,b in info.items()})
        g=src(IN,k,gs,'a/0/9/2');gp=os.path.join(rf,'a/0/9/2.bps')
        gcur=bps.apply(g,open(gp,'rb').read());G=Garc(gcur)
        ten=[src(IN,k,gs,'a/0/4/%d'%n) for n in range(10)]
        E=Garc(ten[2]);ti=T.trade_text_index(E)
        counts={len(decode_text(Garc(t).get(ti))) for t in ten};assert len(counts)==1,counts
        newid=counts.pop()
        si=T.find_trade_script(G);S,packed=T.load(G.get(si))
        ns=T.edit_script(S,newid)
        out=T.lz11_compress(ns) if packed else ns
        gnew=T.garc_replace(gcur,{(si,0):out})
        pg=tools_plan.make(g,gnew);assert bps.apply(g,pg)==gnew;w(gp,pg)
        r['a092']=dict(clean=sha(g),before=sha(gcur),after=sha(gnew),after_crc=crc(gnew),entry=si,size=(len(g),len(gcur),len(gnew)))
        r['text']={}
        for n,t in enumerate(ten):
            Gt=Garc(t);nt,idx=T.text_append(Gt.get(ti),T.LINE);assert idx==newid
            tn=T.garc_replace(t,{(ti,0):nt})
            assert decode_text(Garc(tn).get(ti))[newid]==T.LINE.replace('\n','\\n')
            pt=tools_plan.make(t,tn);assert bps.apply(t,pt)==tn
            w(os.path.join(rf,'a/0/4/%d.bps'%n),pt)
            r['text']['a/0/4/%d'%n]=dict(clean=sha(t),after=sha(tn),after_crc=crc(tn),size=(len(t),len(tn)),file=ti,line=newid)
        w(os.path.join(OUT,k+gs,'a/0/9/2'),gnew)
        rep['%s%s %s'%(k,gs,mods)]=r
    json.dump(rep,open(os.path.join(OUT,'selftrade-%s.json'%fam),'w'),indent=1)
    for a,b in rep.items(): print(a,b['code']['hookA'],b['code']['hookC'],b['code']['cave'],b['a092']['entry'],b['a092']['size'],b['text']['a/0/4/2']['file'],b['text']['a/0/4/2']['line'])
if __name__=='__main__':
    main(*sys.argv[1:5])
