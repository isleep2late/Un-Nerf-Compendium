import sys,os,json
H=os.path.dirname(os.path.abspath(__file__));W=os.path.dirname(H);sys.path.insert(0,H)
from cat67 import row,info,add_entries
REPO=sys.argv[1];cfg=json.load(open(sys.argv[2]))
entries=[]
for g in cfg['games']:
    for v in g['vers']:
        mods='%s/azahar-mods/%s/v%s'%(cfg['folder'],g['tid'],v['v'])
        def src(rel):
            for d in (v['dir'],g['dir']):
                p=os.path.join(W,d,rel)
                if os.path.exists(p): return p
            raise SystemExit(rel)
        code=open(os.path.join(W,v['dir'],'code.bin'),'rb').read()
        files=[];base_romfs={}
        grp='%s v%s code: one exefs/code patch'%(g['name'],v['v'])
        for fmt in ('bps','ips'):
            files.append(row(REPO,mods+'/all/exefs/code.'+fmt,'exefs/code',fmt,'all',cfg['all_desc'],code,grp))
        for fmt in ('bps','ips'):
            files.append(row(REPO,mods+'/features/exclusives.code.'+fmt,'exefs/code',fmt,'exclusives',cfg['code_desc'],code,grp))
        for rel in g['romfs_all']:
            for fmt in ('bps','ips'):
                p=mods+'/all/romfs_ext/'+rel+'.'+fmt
                if os.path.exists(os.path.join(REPO,p)):
                    s=open(src(rel),'rb').read();base_romfs['/'+rel]=info(s)
                    files.append(row(REPO,p,'romfs_ext/'+rel,fmt,'exclusives' if rel==g['garc'] else 'all',cfg['garc_desc'] if rel==g['garc'] else 'Un-Nerf RomFS file (unchanged by catch-every)',s))
        s=open(src(g['garc']),'rb').read()
        files.append(row(REPO,mods+'/features/exclusives.%s.bps'%g['garc'].replace('/','-'),'romfs_ext/'+g['garc'],'bps','exclusives',cfg['garc_desc'],s))
        e=dict(game='%s catch every Pokemon v%s (untested)'%(g['name'],v['v']),platform='3ds')
        b=dict(titleId=g['tid'],code=info(code),romfs=base_romfs)
        if v['v']=='1.0': e['base']=b
        else: e['update']=dict(title_id=v['tid'],code=info(code),romfs=base_romfs)
        e['notes']=cfg['notes']+([cfg['update_note']] if v['v']!='1.0' else [])
        e['readme']=cfg['folder']+'/README.md';e['draft']=True;e['offer']='switch'
        rec=[f['path'] for f in files if f['format']=='bps' and f['feature'] in('all','exclusives') and '/all/' in f['path']]
        e['recommended']=rec;e['toggle']=rec;e['baked']=[];e['files']=files
        entries.append(e)
add_entries(REPO,entries,cfg['catalog_note'])
print(len(entries),sum(len(e['files']) for e in entries))
