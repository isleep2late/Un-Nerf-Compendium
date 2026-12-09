import sys,os,json,hashlib,zlib
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
from cat67 import row,add_entries,info,apply
REPO,W=sys.argv[1],sys.argv[2]
P=json.load(open(os.path.join(W,'pkg6.json')))
ALL='The Un-Nerf code plus catch every Pokemon (the other version\'s wild exclusives are caught as the other version\'s Pokemon)'
EXC='Catch every Pokemon code alone: the five PokeGet origin setters give a Pokemon of the other version\'s exclusive species the other version as origin'
ENC='Catch every Pokemon encounter tables: the other version\'s exclusives added in the same table and slot position where that version has them'
XYC='take every choice: the two Kalos starters you did not pick (a new press spot in zone 8, one per press once story work 16500 is 2), the two Kanto starters you did not pick (talk to the giver again, zone 85), the other Jaw/Sail fossil (talk to the Glittering Cave scientist again, zone 304) and the other two legendary birds (Sea Spirit\'s Den, zone 351, after the first is caught); after the Champion Sycamore (zone 85) gives one more Master Ball'
ORC='take every choice: the two Hoenn starters you did not pick (Birch\'s bag, zone 23) and both desert fossils, Root and Claw (zone 35); after the Champion the hideout Master Ball (flag 1461) comes back once'
CHO={'X':XYC,'Y':XYC,'OR':ORC,'AS':ORC}
NOTES=['UNTESTED (2026-12-08): nobody has booted or played it; checked byte for byte, by running the patched game code in Unicorn and by PKHeX legality only. Local branch, not on compendium main.',
'Azahar takes one code patch per boot: all/exefs/code carries the Un-Nerf code and the catch-every hooks together; features/exclusives.code is the hooks alone on a clean .code.']
G=[('X','1.0','Pokemon X','gen6_xy','0004000000055D00','v1.0/','a/0/1/2',['a/1/8/9']),('X','1.5','Pokemon X','gen6_xy','0004000000055D00','v1.5/','a/0/1/2',[]),
   ('Y','1.0','Pokemon Y','gen6_xy','0004000000055E00','v1.0/','a/0/1/2',['a/1/8/9']),('Y','1.5','Pokemon Y','gen6_xy','0004000000055E00','v1.5/','a/0/1/2',[]),
   ('OR','1.0','Pokemon Omega Ruby','gen6_oras','000400000011C400','','a/0/1/3',['a/1/7/0','DllBattle.cro']),('AS','1.0','Pokemon Alpha Sapphire','gen6_oras','000400000011C500','','a/0/1/3',['a/1/7/0','DllBattle.cro'])]
D={'X':'X','Y':'Y','OR':'OR','AS':'AS'}
ents=[]
for k,v,name,folder,tid,sub,garc,extra in G:
    r=P['%s %s'%(k,v)];d=(k+'15') if v=='1.5' else k
    code=open(os.path.join(W,d,'code.bin'),'rb').read()
    gsrc=open(os.path.join(W,r['garc']['src'].replace('work/','')),'rb').read()
    b='%s/azahar-mods/%s/%s'%(folder,tid,sub);grp='%s v%s code: one exefs/code patch'%(name,v)
    files=[];rec=[]
    for f in ('bps','ips'):
        files.append(row(REPO,b+'all/exefs/code.'+f,'exefs/code',f,'all',ALL,code,grp))
    for f in ('bps','ips'):
        files.append(row(REPO,b+'features/exclusives.code.'+f,'exefs/code',f,'exclusives',EXC,code,grp))
    for f in ('bps','ips'):
        files.append(row(REPO,b+'all/romfs_ext/%s.%s'%(garc,f),'romfs_ext/'+garc,f,'all',ENC+'; plus '+CHO[k],gsrc,'%s v%s %s: one patch'%(name,v,garc)))
        files.append(row(REPO,b+'features/exclusives.%s.%s'%(garc.replace('/','-'),f),'romfs_ext/'+garc,f,'exclusives',ENC,gsrc,'%s v%s %s: one patch'%(name,v,garc)))
        files.append(row(REPO,b+'features/choices.%s.%s'%(garc.replace('/','-'),f),'romfs_ext/'+garc,f,'choices',CHO[k][0].upper()+CHO[k][1:],gsrc,'%s v%s %s: one patch'%(name,v,garc)))
    romfs={'/'+garc:dict(size=len(gsrc),crc32='%08X'%(zlib.crc32(gsrc)&0xFFFFFFFF),sha1=hashlib.sha1(gsrc).hexdigest())}
    for x in extra:
        src=open(os.path.join(W,k,x),'rb').read()
        romfs['/'+x]=dict(size=len(src),crc32='%08X'%(zlib.crc32(src)&0xFFFFFFFF),sha1=hashlib.sha1(src).hexdigest())
        for f in ('bps','ips'):
            if os.path.exists(os.path.join(REPO,b+'all/romfs_ext/%s.%s'%(x,f))):
                files.append(row(REPO,b+'all/romfs_ext/%s.%s'%(x,f),'romfs_ext/'+x,f,'all','Un-Nerf RomFS file (unchanged by catch-every)',src))
        rec.append(b+'all/romfs_ext/%s.bps'%x)
    for fr in files: assert fr['result']['size']==(len(code) if fr['target']=='exefs/code' else romfs['/'+fr['target'][10:]]['size'])
    rec=[b+'all/exefs/code.bps',b+'all/romfs_ext/%s.bps'%garc]+rec
    e=dict(game='%s catch every Pokemon v%s (untested)'%(name,v),platform='3ds',base=dict(titleId=tid,code=dict(size=len(code),crc32='%08X'%(zlib.crc32(code)&0xFFFFFFFF),sha1=hashlib.sha1(code).hexdigest()),romfs=romfs),
           notes=NOTES+(['The 1.5 update ships its own a/0/1/2; this set is built on the update\'s file and the 1.5 .code. Use v1.0/ without the update.'] if v=='1.5' else []),
           readme=folder+'/README.md',draft=True,offer='switch',recommended=rec,toggle=list(rec),baked=[],files=files)
    ents.append(e)
cp=os.path.join(REPO,'is2l/catalog.json');c=json.load(open(cp))
for e in c['entries']:
    if e.get('game') in ('Pokemon Omega Ruby','Pokemon Alpha Sapphire'):
        k='OR' if 'Omega' in e['game'] else 'AS';code=open(os.path.join(W,k,'code.bin'),'rb').read()
        for f in e['files']:
            if f['path'].endswith(('all/exefs/code.bps','all/exefs/code.ips')):
                p=open(os.path.join(REPO,f['path']),'rb').read();res=apply(f['format'],code,p)
                f['sha256']=hashlib.sha256(p).hexdigest();f['size']=len(p)
                f['result']=dict(sha1=hashlib.sha1(res).hexdigest(),crc32='%08X'%(zlib.crc32(res)&0xFFFFFFFF),bytes_changed=sum(1 for a,b in zip(code,res) if a!=b))
                f['merges']=sorted(set(f.get('merges',[]))|{'exclusives'});f['published_in']=None
json.dump(c,open(cp,'w'),indent=2,ensure_ascii=False);open(cp,'a').write('\n')
add_entries(REPO,ents,'2026-12-08 (take-all Gen 6): untested catch-every entries for X/Y (1.0 and 1.5) and Omega Ruby/Alpha Sapphire, published_in null; the OR/AS Un-Nerf entries\' all/exefs/code rows re-hashed (they now carry the catch-every hooks).')
print(len(ents),sum(len(e['files']) for e in ents))
