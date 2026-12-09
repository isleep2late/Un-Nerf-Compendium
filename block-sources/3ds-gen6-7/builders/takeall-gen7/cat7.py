import sys,os,json,hashlib,zlib,subprocess,datetime
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
from cat67 import row,apply
REPO,W=sys.argv[1],sys.argv[2]
TID={'0004000000164800':'S','0004000000175E00':'M','00040000001B5000':'US','00040000001B5100':'UM','0004000E00164800':'S','0004000E00175E00':'M','0004000E001B5000':'US','0004000E001B5100':'UM'}
ZONE={'S':'a/0/8/2','M':'a/0/8/3','US':'a/0/8/2','UM':'a/0/8/3'}
DESC_G='Take every choice: Hala offers the two starters you did not pick (talk to him again after you have your first; party must have room)'
DESC_Z='Catch every Pokemon encounter tables plus the take-every-choice zone script for Hala'
info=lambda b:dict(size=len(b),crc32='%08X'%(zlib.crc32(b)&0xFFFFFFFF),sha1=hashlib.sha1(b).hexdigest())
changed=subprocess.check_output(['git','-C',REPO,'status','--porcelain','--untracked-files=all','gen7_sm/azahar-mods','gen7_usum/azahar-mods']).decode().split('\n')
changed=[l[3:] for l in changed if l.strip()]
cp=os.path.join(REPO,'is2l/catalog.json');c=json.load(open(cp));added=0
for e in c['entries']:
    fl=e.get('files',[]);hd=e.get('base') or e.get('update') or {};tid=hd.get('titleId') or hd.get('title_id')
    if tid not in TID: continue
    k=TID[tid];paths={f['path'] for f in fl}
    for f in fl:
        if f['path'] in changed and f['path'].endswith(ZONE[k]+'.bps'):
            src=open(os.path.join(W,k,ZONE[k]),'rb').read();p=open(os.path.join(REPO,f['path']),'rb').read();res=apply('bps',src,p)
            f['sha256']=hashlib.sha256(p).hexdigest();f['size']=len(p)
            f['result']=dict(sha1=hashlib.sha1(res).hexdigest(),crc32='%08X'%(zlib.crc32(res)&0xFFFFFFFF),size=len(res))
            f['description']=DESC_Z;f['published_in']=None
            d=os.path.dirname(f['path'])
            if '/all/romfs_ext/' in f['path'] or '/update-1.2/romfs_ext/' in f['path']:
                root=f['path'][:f['path'].index('romfs_ext/')+len('romfs_ext/')]
                upd='update-1.2' in root
                g=open(os.path.join(W,k+('12' if upd else ''),'a/0/9/2'),'rb').read()
                fd=root.replace('all/romfs_ext/','features/').replace('update-1.2/romfs_ext/','features/update-1.2/')
                new=[(root+'a/0/9/2.bps','romfs_ext/a/0/9/2','all',DESC_G,g),(fd+'choices.a-0-9-2.bps','romfs_ext/a/0/9/2','choices',DESC_G,g),
                     (fd+'choices.%s.bps'%ZONE[k].replace('/','-'),'romfs_ext/'+ZONE[k],'choices','Take every choice: the zone script for Hala alone (no encounter changes)',src)]
                for pth,tg,feat,desc,s in new:
                    if pth in paths or not os.path.exists(os.path.join(REPO,pth)): continue
                    fl.append(row(REPO,pth,tg,'bps',feat,desc,s));paths.add(pth);added+=1
                    if feat=='all' and pth not in e.get('recommended',[]):
                        for kk in ('recommended','toggle'):
                            if kk in e: e[kk].append(pth)
                hd.setdefault('romfs',{})['/a/0/9/2']=info(g)
c['takeall_gen7_choices_note']='2026-12-08 (take-all Gen 7 choices): Hala starters in Sun/Moon/US/UM (a/0/9/2 and the zone archive grow; complete_unnerf.py rebuilds the RomFS), published_in null, untested.'
s=json.dumps(c,indent=2,ensure_ascii=False)+'\n';open(cp,'w').write(s)
ip=os.path.join(REPO,'is2l/unc-index.json');i=json.load(open(ip))
b=s.encode();i['data']['catalog']['size']=len(b);i['data']['catalog']['sha256']=hashlib.sha256(b).hexdigest()
i['counts']['patch_files']+=added
i['generated']=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
open(ip,'w').write(json.dumps(i,indent=1,ensure_ascii=False)+'\n')
print('added',added)
