import sys,os,json,hashlib,zlib,subprocess
H=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,os.path.join(os.path.dirname(H),'postgame','gen67','tools-q7'));sys.path.insert(0,H)
import build_scripts as B
import bps,tools_plan
REPO,W=sys.argv[1],sys.argv[2]
ENCREF=sys.argv[3] if len(sys.argv)>3 else '8c53e9432'
def at(p): return subprocess.check_output(['git','-C',REPO,'show','%s:%s'%(ENCREF,os.path.relpath(p,REPO))])
sha=lambda b:hashlib.sha1(b).hexdigest()
crc=lambda b:'%08X'%(zlib.crc32(b)&0xFFFFFFFF)
def w(p,b): os.makedirs(os.path.dirname(p),exist_ok=True);open(p,'wb').write(b)
GAMES=[('S','sm','gen7_sm','0004000000164800',[('v1.0/all/romfs_ext','v1.0/features',''),('v1.2/all/romfs_ext','v1.2/features','')]),
       ('M','sm','gen7_sm','0004000000175E00',[('v1.0/all/romfs_ext','v1.0/features',''),('v1.2/all/romfs_ext','v1.2/features','')]),
       ('US','usum','gen7_usum','00040000001B5000',[('all/romfs_ext','features',''),('update-1.2/romfs_ext','features/update-1.2','12')]),
       ('UM','usum','gen7_usum','00040000001B5100',[('all/romfs_ext','features',''),('update-1.2/romfs_ext','features/update-1.2','12')])]
rep={}
for k,fam,folder,tid,sets in GAMES:
    base=os.path.join(REPO,folder,'azahar-mods',tid);r=rep[k]={}
    zp=B.ZONE7[k];zn=zp.replace('/','-')
    zc=open(os.path.join(W,k,zp),'rb').read()
    zt,zpch,zch,_=B.build_one(fam,k,zc,part='zone')
    for rdir,fdir,gs in sets:
        g=open(os.path.join(W,k+gs,'a/0/9/2'),'rb').read()
        t,p,ch,_=B.build_one(fam,k+gs,g);assert bps.apply(g,p)==t
        zrel=os.path.join(base,rdir,zp+'.bps')
        if not os.path.exists(zrel): print('skip',k,rdir);continue
        cur=bps.apply(zc,at(zrel))
        za,_,_,_=B.build_one(fam,k,cur,part='zone')
        allp=tools_plan.make(zc,za);assert bps.apply(zc,allp)==za
        w(zrel,allp)
        w(os.path.join(base,rdir,'a/0/9/2.bps'),p)
        w(os.path.join(base,fdir,'choices.a-0-9-2.bps'),p)
        w(os.path.join(base,fdir,'choices.%s.bps'%zn),zpch)
        r[rdir]=dict(global_clean=sha(g),global_clean_crc=crc(g),global_new=sha(t),global_crc=crc(t),global_size=(len(g),len(t)),zone_clean=sha(zc),zone_clean_crc=crc(zc),enc_all=sha(cur),zone_all=sha(za),zone_all_crc=crc(za),zone_size=(len(zc),len(za)),zone_choices_only=sha(zt),changes=ch+zch)
json.dump(rep,open(os.path.join(W,'choices7.json'),'w'),indent=1,default=str)
for k,v in rep.items():
    for s,x in v.items(): print(k,s,x['global_size'],x['zone_size'],[c['design'] for c in x['changes']])
