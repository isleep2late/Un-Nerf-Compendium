import sys,os,json
H=os.path.dirname(os.path.abspath(__file__));W=os.path.dirname(H);sys.path.insert(0,H)
from cat67 import row,info,add_entries
REPO=sys.argv[1];cfg=json.load(open(sys.argv[2]))
cp=os.path.join(REPO,'is2l/catalog.json');c=json.load(open(cp))
ALL='The Un-Nerf code plus catch every Pokemon (wild version exclusives keep the other version as origin)'
CODE='Catch every Pokemon code alone: wild Pokemon of the other version\'s exclusive species and forms get the other version as origin, and the capture setters keep it'
GD='Catch every Pokemon encounter tables: the other version\'s exclusives added where that version has them'
NOTE='Catch every Pokemon (2026-12-08, UNTESTED: checked byte for byte, by running the patched game code in Unicorn and by PKHeX legality only): all/exefs/code now carries the catch-every hooks with the Un-Nerf code, and all/romfs_ext adds the encounter archive patch.'
extra=0
for g in cfg['games']:
    v=g['vers'][0];e=[x for x in c['entries'] if x['game']==g['name']][0]
    code=open(os.path.join(W,v['dir'],'code.bin'),'rb').read()
    garc=open(os.path.join(W,g['dir'],g['garc']),'rb').read()
    mods=v['mods'];fe=v['features']
    newfiles=[]
    for f in e['files']:
        if f['path'] in (mods+'/exefs/code.ips',mods+'/exefs/code.bps'):
            fmt=f['format'];r=row(REPO,f['path'],f['target'],fmt,f['feature'],ALL,code,f.get('exclusive_group'))
            for kk in ('exclusive_group',):
                if kk in f: r[kk]=f[kk]
            newfiles.append(r)
        else: newfiles.append(f)
    grp=[f.get('exclusive_group') for f in e['files'] if f['path']==mods+'/exefs/code.bps'][0]
    add=[row(REPO,fe+'/exclusives.code.bps','exefs/code','bps','exclusives',CODE,code,grp),row(REPO,fe+'/exclusives.code.ips','exefs/code','ips','exclusives',CODE,code,grp),
         row(REPO,fe+'/exclusives.%s.bps'%g['garc'].replace('/','-'),'romfs_ext/'+g['garc'],'bps','exclusives',GD,garc),
         row(REPO,mods+'/romfs_ext/'+g['garc']+'.bps','romfs_ext/'+g['garc'],'bps','all',GD,garc)]
    e['files']=newfiles+add;extra+=len(add)
    e['base']['romfs']['/'+g['garc']]=info(garc)
    gp=mods+'/romfs_ext/'+g['garc']+'.bps'
    for k in ('recommended','toggle'):
        if gp not in e[k]: e[k].append(gp)
    if NOTE not in e['notes']: e['notes'].append(NOTE)
s=json.dumps(c,indent=2,ensure_ascii=False)+'\n';open(cp,'w').write(s)
ip=os.path.join(REPO,'is2l/unc-index.json');i=json.load(open(ip));i['counts']['patch_files']+=extra;open(ip,'w').write(json.dumps(i,indent=1,ensure_ascii=False)+'\n')
entries=[]
for g in cfg['games']:
    v=g['vers'][1];code=open(os.path.join(W,v['dir'],'code.bin'),'rb').read();mods=v['mods'];fe=v['features']
    grp='%s v1.2 code: one exefs/code patch'%g['name']
    files=[row(REPO,mods+'/exefs/code.bps','exefs/code','bps','all',ALL,code,grp),row(REPO,mods+'/exefs/code.ips','exefs/code','ips','all',ALL,code,grp),
           row(REPO,fe+'/exclusives.code.bps','exefs/code','bps','exclusives',CODE,code,grp),row(REPO,fe+'/exclusives.code.ips','exefs/code','ips','exclusives',CODE,code,grp)]
    rom={}
    for rel in ('Battle.cro','a/0/3/2'):
        s_=open(os.path.join(W,v['dir'],rel),'rb').read();rom['/'+rel]=info(s_)
        for fmt in ('bps','ips'):
            p=mods+'/romfs_ext/'+rel+'.'+fmt
            if os.path.exists(os.path.join(REPO,p)): files.append(row(REPO,p,'romfs_ext/'+rel,fmt,'all','Un-Nerf v1.2 update RomFS file (the wave 3 port, unchanged by catch-every)',s_))
    garc=open(os.path.join(W,g['dir'],g['garc']),'rb').read();rom['/'+g['garc']]=info(garc)
    files.append(row(REPO,mods+'/romfs_ext/'+g['garc']+'.bps','romfs_ext/'+g['garc'],'bps','all',GD+' (base-game file: the update has none)',garc))
    rec=[f['path'] for f in files if f['format']=='bps' and f['feature']=='all']
    entries.append(dict(game='%s v1.2 update catch every Pokemon (untested)'%g['name'],platform='3ds',update=dict(title_id=v['tid'],code=info(code),romfs=rom),
        notes=['UNTESTED (2026-12-08): nobody has booted or played it; checked byte for byte, by running the patched game code in Unicorn and by PKHeX legality only. Local branch, not on compendium main.','The Un-Nerf code here is the wave 3 v1.2 port (hacks/gen7_usum/*/update-1.2), with the catch-every hooks on it; the encounter archive is not in the update, so its patch applies to the base game file. Azahar takes one code patch per boot.'],
        readme='gen7_usum/README.md',draft=True,offer='switch',recommended=rec,toggle=rec,baked=[],files=files))
add_entries(REPO,entries,'2026-12-08 (take-all Gen 6-7): untested catch-every entries for Gen 7 (Sun/Moon v1.0 and v1.2, Ultra Sun/Ultra Moon v1.2 update); the Ultra Sun / Ultra Moon v1.0 entries now carry catch every Pokemon in all/ (code rows re-hashed, published_in null), published_in null.')
print('ok',extra)
