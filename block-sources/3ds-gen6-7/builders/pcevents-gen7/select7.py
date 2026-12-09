import sys,os,json,collections
LEGAL,REPO,OUT=sys.argv[1],sys.argv[2],sys.argv[3]
P=os.path.join(REPO,'PKHaX/PKHeX.Core/Resources/legality/mgdb')
plain=open(os.path.join(P,'wc7.pkl'),'rb').read();full=open(os.path.join(P,'wc7full.pkl'),'rb').read()
src={}
key=lambda d:d[:0x4c]+d[0x50:]
for i in range(len(full)//0x310): src.setdefault(key(full[i*0x310+0x208:(i+1)*0x310]),('wc7full.pkl',i))
for i in range(len(plain)//0x108): src.setdefault(key(plain[i*0x108:(i+1)*0x108]),('wc7.pkl',i))
rows=json.load(open(LEGAL));out={}
latin=lambda s:all(ord(c)<0x250 or 0x2000<=ord(c)<0x2100 for c in s)
for v in ('US','UM'):
    g=collections.OrderedDict()
    for r in rows:
        if r['ver']==v and r['valid']: g.setdefault((r['card'],r['species'],r['form'],r['level'],r['egg']),[]).append(r)
    sel=[]
    for k,rs in sorted(g.items()):
        pick=[r for r in rs if 831<=r['index']<=846] if k[0]==0 else []
        pick=pick or [r for r in rs if latin(r['title']) and latin(r['ot'])] or rs
        r=min(pick,key=lambda r:r['index']);f,i=src[key(bytes.fromhex(r['data']))]
        sel.append(dict(file=f,entry=i,card=r['card'],species=r['species'],form=r['form'],level=r['level'],ot=r['ot'],title=r['title'],variants=len(rs)))
    out[v]=sel
json.dump(out,open(OUT,'w'),indent=1,ensure_ascii=False)
for v in out: print(v,len(out[v]))
