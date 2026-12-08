import sys,os,json,hashlib,zlib,subprocess
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
from patchfmt import bps_make,ips_make,ips_apply,bps
from build6 import build
from games6 import G
import enc6,takeall6
REPO,W=sys.argv[1],sys.argv[2]
BASEREF=sys.argv[3] if len(sys.argv)>3 else 'local/20261208-take-all-choices'
def unnerf_patch(p): return subprocess.check_output(['git','-C',REPO,'show','%s:%s'%(BASEREF,os.path.relpath(p,REPO))])
sha=lambda b:hashlib.sha1(b).hexdigest()
crc=lambda b:'%08X'%(zlib.crc32(b)&0xFFFFFFFF)
def w(p,b): os.makedirs(os.path.dirname(p),exist_ok=True);open(p,'wb').write(b)
GAMES=[
 dict(key='X',name='Pokemon X',folder='gen6_xy',tid='0004000000055D00',garc='a/0/1/2',kind='xy',other='Y',vers=[('1.0','X','v1.0/'),('1.5','X15','v1.5/')]),
 dict(key='Y',name='Pokemon Y',folder='gen6_xy',tid='0004000000055E00',garc='a/0/1/2',kind='xy',other='X',vers=[('1.0','Y','v1.0/'),('1.5','Y15','v1.5/')]),
 dict(key='OR',name='Pokemon Omega Ruby',folder='gen6_oras',tid='000400000011C400',garc='a/0/1/3',kind='oras',other='AS',vers=[('1.0','OR','')]),
 dict(key='AS',name='Pokemon Alpha Sapphire',folder='gen6_oras',tid='000400000011C500',garc='a/0/1/3',kind='oras',other='OR',vers=[('1.0','AS','')]),
]
rep={}
for g in GAMES:
    lay=enc6.XY if g['kind']=='xy' else enc6.ORAS
    _,_,oth=enc6.load(os.path.join(W,g['other'],g['garc']),g['kind'])
    for v,d,sub in g['vers']:
        r=rep['%s %s'%(g['key'],v)]={}
        gp=os.path.join(W,d,g['garc'])
        if not os.path.exists(gp): gp=os.path.join(W,g['key'],g['garc'])
        raw,fs,own=enc6.load(gp,g['kind'])
        ex,new,placed,left=enc6.merge(own,oth,lay)
        out,fit=enc6.build(raw,fs,g['kind'],new)
        assert len(out)==len(raw)
        t=os.path.join(W,'chk.garc');open(t,'wb').write(out);_,_,chk=enc6.load(t,g['kind'])
        assert chk=={i:new.get(i,own[i]) for i in own}
        base=os.path.join(REPO,g['folder'],'azahar-mods',g['tid'],sub)
        clean=open(os.path.join(W,d,'code.bin'),'rb').read()
        exc,s,n=build(clean,G[(g['key'],v)])
        un=bps.apply(clean,unnerf_patch(base+'all/exefs/code.bps'))
        fin,_,_=build(un,G[(g['key'],v)])
        gname=g['garc'].replace('/','-')
        gb,gi=bps_make(raw,out),ips_make(raw,out)
        both,slog,extra=takeall6.build(raw,g['kind'],new);cho,_,_=takeall6.build(raw,g['kind'],{})
        assert len(both)==len(raw)==len(cho)
        ab,ai=bps_make(raw,both),ips_make(raw,both);cb,ci=bps_make(raw,cho),ips_make(raw,cho)
        for p,b in [('features/exclusives.code.ips',ips_make(clean,exc)),('features/exclusives.code.bps',bps_make(clean,exc)),
                    ('features/exclusives.%s.bps'%gname,gb),('features/exclusives.%s.ips'%gname,gi),
                    ('all/exefs/code.ips',ips_make(clean,fin)),('all/exefs/code.bps',bps_make(clean,fin)),
                    ('features/choices.%s.bps'%gname,cb),('features/choices.%s.ips'%gname,ci),
                    ('all/romfs_ext/%s.bps'%g['garc'],ab),('all/romfs_ext/%s.ips'%g['garc'],ai)]:
            w(base+p,b)
        r.update(choices=dict(log=slog,extra_recompressed=extra,choices_sha1=sha(cho),choices_crc=crc(cho),all_sha1=sha(both),all_crc=crc(both)),garc=dict(path=g['garc'],src=gp.replace(W,'work'),clean_sha1=sha(raw),clean_crc=crc(raw),new_sha1=sha(out),new_crc=crc(out),size=len(raw),zones=len(new),repacked_in_place=fit),
                 clean=sha(clean),clean_crc=crc(clean),unnerf=sha(un),exclusives_only=sha(exc),all=sha(fin),all_crc=crc(fin),cave=hex(G[(g['key'],v)]['cave']),cave_bytes=n,
                 ex=ex,placed=placed,left=left)
json.dump(rep,open(os.path.join(W,'pkg6.json'),'w'),indent=1)
print(json.dumps({k:{kk:vv for kk,vv in v.items() if kk not in('placed',)} for k,v in rep.items()},indent=1))
