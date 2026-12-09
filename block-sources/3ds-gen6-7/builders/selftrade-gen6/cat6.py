import sys,os,json,hashlib,zlib,datetime
H=os.path.dirname(os.path.abspath(__file__));B=os.path.dirname(H)
sys.path.insert(0,os.path.join(B,'takeall-gen7'))
sys.path.insert(0,H)
from build6 import SETS
import bps,patchfmt
info=lambda b:dict(size=len(b),crc32='%08X'%(zlib.crc32(b)&0xFFFFFFFF),sha1=hashlib.sha1(b).hexdigest())
GAME={'X':'Pokemon X','Y':'Pokemon Y','OR':'Pokemon Omega Ruby','AS':'Pokemon Alpha Sapphire'}
SUF=' -- requires this set\'s DllField.cro patch: without it the trader runs a real trade with no species check'
def res(src,p,fmt):
    r=patchfmt.ips_apply(src,p) if fmt=='ips' else bps.apply(src,p);i=info(r);return dict(sha1=i['sha1'],crc32=i['crc32'],size=i['size'])
def main(REPO,IN):
    cp=os.path.join(REPO,'is2l/catalog.json');c=json.load(open(cp));added=0
    for fam,sets in SETS.items():
        for k,folder,tid,mods,src,sg,texts,eng in sets:
            v=mods.split('/')[0] if mods.startswith('v') else 'v1.0'
            name='%s catch every Pokemon %s (untested)'%(GAME[k],v)
            e=[x for x in c['entries'] if x['game']==name];assert len(e)==1,name;e=e[0]
            pre='%s/azahar-mods/%s/%s/romfs_ext/'%(folder,tid,mods)
            g=open(os.path.join(IN,src,sg),'rb').read()
            for f in e['files']:
                if f['path'] in (pre+sg+'.bps',pre+sg+'.ips'):
                    p=open(os.path.join(REPO,f['path']),'rb').read()
                    f.update(sha256=hashlib.sha256(p).hexdigest(),size=len(p),result=res(g,p,f['format']))
                    if 'trade with yourself' not in f['description']: f['description']+='; plus trade with yourself: every in-game trader who is still offering a trade asks, after you decline, whether you want to trade with yourself (zones %s)'%('0, 18, 26, 42, 52, 60, 125, 159, 162, 195, 229' if fam=='xy' else '256, 296, 303')+SUF
            new=[]
            cro=open(os.path.join(IN,src,'DllField.cro'),'rb').read()
            e['base']['romfs']['/DllField.cro']=info(cro)
            for fmt in ('bps','ips'):
                path=pre+'DllField.cro.'+fmt;p=open(os.path.join(REPO,path),'rb').read()
                new.append(dict(path=path,sha256=hashlib.sha256(p).hexdigest(),size=len(p),result=res(cro,p,fmt),target='romfs_ext/DllField.cro',format=fmt,feature='all',
                    description='Trade with yourself: CallFieldTradeDemo in the field module copies your chosen Pokemon into the received one, skips registering the trader\'s Pokemon, and runs the game\'s own trade-evolution function (the one GTS and Wonder Trade use; held-item evolutions take the item). Only when the script passes the self bit (0x100) on the trade index; real in-game trades and link trades are unchanged',published_in=None))
            for t in texts:
                tb=open(os.path.join(IN,k,t),'rb').read();e['base']['romfs']['/'+t]=info(tb)
                path=pre+t+'.bps';p=open(os.path.join(REPO,path),'rb').read()
                new.append(dict(path=path,sha256=hashlib.sha256(p).hexdigest(),size=len(p),result=res(tb,p,'bps'),target='romfs_ext/'+t,format='bps',feature='all',
                    description='Trade with yourself: the question the in-game traders ask after you decline (English line added to this language\'s text)',published_in=None))
            have={f['path'] for f in e['files']}
            for r in new:
                if r['path'] in have: e['files']=[r if f['path']==r['path'] else f for f in e['files']]
                else: e['files'].append(r);added+=1
                if r['format']=='bps':
                    for l in ('recommended','toggle'):
                        if r['path'] not in e.setdefault(l,[]): e[l].append(r['path'])
    c['takeall_gen6_selftrade_note']='2026-12-08 (take-all Gen 6 trade with yourself): untested; X/Y 1.0 and 1.5 and OR/AS catch-every entries gain all/romfs_ext/DllField.cro and story-text rows, their a/0/1/2 or a/0/1/3 rows re-hashed; published_in null.'
    s=json.dumps(c,indent=2,ensure_ascii=False)+'\n';open(cp,'w').write(s)
    print('added',added)
if __name__=='__main__':
    main(*sys.argv[1:3])
