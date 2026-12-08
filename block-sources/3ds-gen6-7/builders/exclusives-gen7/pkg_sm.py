import sys,os,json,hashlib,zlib
H=os.path.dirname(os.path.abspath(__file__));W=os.path.dirname(H)
sys.path.insert(0,H);sys.path.insert(0,W)
from patchfmt import bps_make,ips_make,bps
from build7 import build
from games7 import G
from enc7 import load
from merge7 import merge
from romfs7 import patch_garc
REPO=sys.argv[1];FOLDER=sys.argv[2]
GAMES=json.loads(sys.argv[3])
sha=lambda b:hashlib.sha1(b).hexdigest()
crc=lambda b:'%08X'%(zlib.crc32(b)&0xFFFFFFFF)
def w(p,b):
    os.makedirs(os.path.dirname(p),exist_ok=True);open(p,'wb').write(b)
rep={}
for g in GAMES:
    k=g['key'];tid=g['tid'];garc=g['garc'];r=rep[k]={}
    base=os.path.join(REPO,FOLDER,'azahar-mods',tid)
    _,own=load(os.path.join(W,g['dir'],garc));_,oth=load(os.path.join(W,g['otherdir'],g['othergarc']))
    ex,newp,placed,un,hdr=merge(own,oth)
    assert not un
    garcb=open(os.path.join(W,g['dir'],garc),'rb').read()
    newg,stats=patch_garc(garcb,newp,own)
    r['garc']=dict(path=garc,clean_sha1=sha(garcb),new_sha1=sha(newg),size=len(garcb),packs=len(newp),stats=stats)
    gb=bps_make(garcb,newg);gname=garc.replace('/','-')
    for v in g['vers']:
        clean=open(os.path.join(W,v['dir'],'code.bin'),'rb').read()
        assert sha(clean)==v['clean_sha1']
        ex_code,s,n=build(clean,G[(k,v['v'])])
        allp=os.path.join(base,'v'+v['v'],'all','exefs','code.bps')
        un=bps.apply(clean,open(allp,'rb').read())
        fin,s2,_=build(un,G[(k,v['v'])])
        d=os.path.join(base,'v'+v['v'])
        w(d+'/features/exclusives.code.ips',ips_make(clean,ex_code));w(d+'/features/exclusives.code.bps',bps_make(clean,ex_code))
        w(d+'/features/exclusives.%s.bps'%gname,gb)
        w(d+'/all/exefs/code.ips',ips_make(clean,fin));w(d+'/all/exefs/code.bps',bps_make(clean,fin))
        w(d+'/all/romfs_ext/'+garc+'.bps',gb)
        r[v['v']]=dict(clean=sha(clean),unnerf=sha(un),exclusives_only=sha(ex_code),all=sha(fin),all_crc=crc(fin),cave=hex(G[(k,v['v'])]['cave']),cave_bytes=n)
    r['placed']=placed;r['hdr']=hdr;r['ex']=ex
json.dump(rep,open(os.path.join(W,'pkg-%s.json'%FOLDER),'w'),indent=1)
print(json.dumps({k:{kk:vv for kk,vv in v.items() if kk not in('placed','hdr')} for k,v in rep.items()},indent=1))
