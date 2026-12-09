import json,sys,struct,collections
sys.path.insert(0,'/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen5')
import gen5_postgame as G
SZ={'u8':1,'u16':2,'any':2,'var':2,'u32':4}
def run(rom,tabfile,arc):
    T=json.load(open(tabfile))
    if 'commands' in T: T=T['commands']
    d=open(rom,'rb').read(); r=G.Rom(d); ms,_,_=G.narc_parse(r.file(arc))
    bad=collections.Counter(); last=collections.Counter(); total=0
    for mi,m in enumerate(ms):
        try: sf=G.ScriptFile(m)
        except Exception: continue
        if len(m)<4 or not sf.entries: continue
        work=list(sf.entries); seen=set()
        while work:
            p=work.pop()
            prev=None
            while True:
                if p in seen: break
                seen.add(p)
                if p<0 or p+2>len(m): bad[('oob',prev)]+=1; break
                c=G.u16(m,p); e=T.get(str(c)); total+=1
                if not e: bad[('unk',prev)]+=1; last[prev]+=1; break
                q=p+2
                for a in e['args']:
                    if a not in SZ: bad[('?arg',c)]+=1; q=None; break
                    if a=='u32' and e.get('flow') and set(e['flow'])&{'jump','call'}:
                        t=q+4+struct.unpack_from('<i',m,q)[0] if q+4<=len(m) else -1
                        work.append(t)
                    q+=SZ[a]
                if q is None: break
                fl=set(e.get('flow',[]))
                prev=c; p=q
                if fl&{'end','return'} or (fl=={'jump'} and c==30): break
    return total,bad,last
if __name__=='__main__':
    t,b,l=run(sys.argv[1],sys.argv[2],sys.argv[3])
    print('decoded',t,'failures',sum(b.values()))
    for k,v in b.most_common(25): print(k,v)
