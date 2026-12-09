import os,struct,csv,json
H=os.path.dirname(os.path.abspath(__file__))
REPO=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(H))))
MGDB=os.path.join(REPO,'PKHaX','PKHeX.Core','Resources','legality','mgdb')
FULL=0x310;WC=0x108
VBIT={'X':1,'Y':2,'AS':4,'OR':8}
DEFAULT_DATE=20160101
def load():
    f=open(os.path.join(MGDB,'wc6full.pkl'),'rb').read();p=open(os.path.join(MGDB,'wc6.pkl'),'rb').read()
    out=[]
    for i in range(len(f)//FULL):
        r=f[i*FULL:(i+1)*FULL];out.append((bytes(r[FULL-WC:]),r[0],r[0x1FF]))
    for i in range(len(p)//WC):
        out.append((bytes(p[i*WC:(i+1)*WC]),0,0))
    return out
def valid_date(d):
    y,m,dd=d//10000,d%10000//100,d%100
    return 2013<=y<=2020 and 1<=m<=12 and 1<=dd<=28
def dates(path):
    out={}
    if not path or not os.path.exists(path): return out
    for r in csv.DictReader(open(path,encoding='utf-8'),delimiter='\t'):
        ref=r.get('pkhex_ref') or '';d=r.get('first_distributed') or ''
        if '#' in ref and len(d)==10:
            v=int(d[:4])*10000+int(d[5:7])*100+min(int(d[8:10]),28)
            for x in ref.split('#')[1:]:
                x=x.split()[0].strip(',;')
                if x.isdigit(): out.setdefault(int(x),v)
            cid=r.get('pkhex_card_id') or ''
            if cid.isdigit(): out.setdefault(('id',int(cid)),v)
    return out
def select(game,lang=2,tsv=None):
    A=load();bit=VBIT[game];D=dates(tsv);groups={};order=[]
    for i,(c,rv,rl) in enumerate(A):
        ct=c[0x51]
        if ct not in (0,1): continue
        if rv and not rv&bit: continue
        og=c[0x6C]
        if ct==0 and og and og not in (26,27): continue
        cid=struct.unpack_from('<H',c,0)[0]
        key=(cid,ct,c[0x68:0x6C] if ct==1 else c[0x68:0x6C]+c[0x76:0x85]+c[0xA0:0xA4]+c[0xD0:0xD2])
        if key not in groups: groups[key]=[];order.append(key)
        groups[key].append((i,c,rv,rl))
    out=[];used=set()
    allids=set(struct.unpack_from('<H',c,0)[0] for c,_,_ in A)
    free=[n for n in range(2047,0,-1) if n not in allids]
    for key in order:
        g=groups[key]
        def rank(t):
            i,c,rv,rl=t
            cl=c[0x85] if c[0x51]==0 else 0
            if rl==lang or cl==lang: return 0
            if rl==0 and cl==0: return 1
            return 2
        i,c,rv,rl=min(g,key=lambda t:(rank(t),t[0]))
        b=bytearray(c)
        b[0x52]&=0xFD
        if b[0x51]==0 and b[0x85]==0 and rl: b[0x85]=rl
        d=struct.unpack_from('<I',b,0x4C)[0]
        if not valid_date(d):
            d=D.get(i) or D.get(('id',key[0])) or DEFAULT_DATE
            if not valid_date(d): d=DEFAULT_DATE
            struct.pack_into('<I',b,0x4C,d)
        cid=key[0];fl=cid if cid<2048 and cid not in used else free.pop(0)
        used.add(fl)
        out.append(dict(index=i,card_id=cid,flag=fl,type=b[0x51],species=struct.unpack_from('<H',b,0x82)[0] if b[0x51]==0 else 0,
                        item=struct.unpack_from('<H',b,0x68)[0] if b[0x51]==1 else 0,lang=b[0x85] if b[0x51]==0 else 0,restrict_lang=rl,date=d,raw=bytes(b)))
    return out
def table(rows):
    return b''.join(r['raw'] for r in rows),b''.join(struct.pack('<H',r['flag']) for r in rows)
if __name__=='__main__':
    import sys,collections
    for g in ('OR','AS'):
        R=select(g,tsv=sys.argv[1] if len(sys.argv)>1 else None)
        print(g,len(R),collections.Counter(r['type'] for r in R),collections.Counter(r['lang'] for r in R),collections.Counter(r['date']//10000 for r in R),len(set(r['species'] for r in R)))
        print([ (r['card_id'],r['flag']) for r in R if r['card_id']!=r['flag']][:20])
