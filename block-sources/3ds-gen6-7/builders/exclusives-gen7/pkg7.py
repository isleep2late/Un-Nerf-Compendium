import sys,os,json,hashlib,zlib,shutil
H=os.path.dirname(os.path.abspath(__file__));W=os.path.dirname(H)
sys.path.insert(0,H);sys.path.insert(0,W)
from patchfmt import bps_make,ips_make,bps
from build7 import build
from games7 import G
from enc7 import load
from merge7 import merge
from romfs7 import patch_garc
REPO=sys.argv[1];cfg=json.load(open(sys.argv[2]))
sha=lambda b:hashlib.sha1(b).hexdigest()
crc=lambda b:'%08X'%(zlib.crc32(b)&0xFFFFFFFF)
def w(p,b):
    os.makedirs(os.path.dirname(p),exist_ok=True);open(p,'wb').write(b)
rep={}
for g in cfg['games']:
    k=g['key'];garc=g['garc'];r=rep[k]={}
    _,own=load(os.path.join(W,g['dir'],garc));_,oth=load(os.path.join(W,g['otherdir'],g['othergarc']))
    ex,newp,placed,un,hdr=merge(own,oth,cfg.get('form',False))
    for u in un: assert any(p[0]==u[0] and p[1]==u[1] and p[3]==(u[3]&0x7ff) and p[4]==(u[3]>>11) for p in placed),u
    garcb=open(os.path.join(W,g['dir'],garc),'rb').read()
    newg,stats=patch_garc(garcb,newp,own)
    r['garc']=dict(path=garc,clean_sha1=sha(garcb),new_sha1=sha(newg),new_crc=crc(newg),size=len(garcb),packs=len(newp))
    gb=bps_make(garcb,newg);gname=garc.replace('/','-')
    for v in g['vers']:
        clean=open(os.path.join(W,v['dir'],'code.bin'),'rb').read()
        ex_code,s,n=build(clean,G[(k,v['v'])])
        un_code=bps.apply(clean,open(os.path.join(REPO,v['unnerf_code']),'rb').read())
        fin,_,_=build(un_code,G[(k,v['v'])])
        d=os.path.join(REPO,v['mods']);fd=os.path.join(REPO,v['features'])
        w(fd+'/exclusives.code.ips',ips_make(clean,ex_code));w(fd+'/exclusives.code.bps',bps_make(clean,ex_code))
        w(fd+'/exclusives.%s.bps'%gname,gb)
        w(d+'/exefs/code.ips',ips_make(clean,fin));w(d+'/exefs/code.bps',bps_make(clean,fin))
        w(d+'/romfs_ext/'+garc+'.bps',gb)
        for src,dst in v.get('copy',[]):
            os.makedirs(os.path.dirname(os.path.join(REPO,dst)),exist_ok=True);shutil.copyfile(os.path.join(REPO,src),os.path.join(REPO,dst))
        r[v['v']]=dict(clean=sha(clean),unnerf=sha(un_code),exclusives_only=sha(ex_code),all=sha(fin),all_crc=crc(fin),cave=hex(G[(k,v['v'])]['cave']),cave_bytes=n)
    r['placed']=placed;r['hdr']=hdr;r['ex']=ex;r['unplaced_sibling']=un
json.dump(rep,open(os.path.join(W,'pkg-%s.json'%cfg['folder']),'w'),indent=1)
print(json.dumps({k:{kk:vv for kk,vv in v.items() if kk not in('placed','hdr','unplaced_sibling')} for k,v in rep.items()},indent=1))
