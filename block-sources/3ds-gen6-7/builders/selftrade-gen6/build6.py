import sys,os,json,hashlib,zlib,struct
H=os.path.dirname(os.path.abspath(__file__));B=os.path.dirname(H)
sys.path.insert(0,H);sys.path.insert(1,os.path.join(B,'takeall-gen7'));sys.path.insert(2,os.path.join(B,'exclusives-gen6'));sys.path.insert(3,os.path.join(B,'selftrade-gen7'))
import script6,cro6,bps,tools_plan,patchfmt,lz11opt,garc
from amx3ds import Garc,lz11_decompress
from zone6 import Zone6
from text67 import decode_text
from selftrade7 import text_append,garc_replace,text_lines_raw
LINE='Want to trade with yourself instead?\nYour Pokémon may evolve as if traded.'
sha=lambda b:hashlib.sha1(b).hexdigest()
crc=lambda b:'%08X'%(zlib.crc32(b)&0xFFFFFFFF)
XYT=['a/0/8/%d'%n for n in range(8)]
ORT=['a/0/7/9']+['a/0/8/%d'%n for n in range(7)]
SETS={'xy':[('X','gen6_xy','0004000000055D00','v1.0/all','X','a/0/1/2',XYT,2),('X','gen6_xy','0004000000055D00','v1.5/all','X15','a/0/1/2',XYT,2),
            ('Y','gen6_xy','0004000000055E00','v1.0/all','Y','a/0/1/2',XYT,2),('Y','gen6_xy','0004000000055E00','v1.5/all','Y15','a/0/1/2',XYT,2)],
      'oras':[('OR','gen6_oras','000400000011C400','all','OR','a/0/1/3',ORT,1),('AS','gen6_oras','000400000011C500','all','AS','a/0/1/3',ORT,1)]}
def rd(p): return open(p,'rb').read()
def w(p,b):
    os.makedirs(os.path.dirname(p),exist_ok=True);open(p,'wb').write(b)
def cur_of(clean,base_noext):
    for ext in ('.bps','.ips'):
        if os.path.exists(base_noext+ext):
            p=rd(base_noext+ext);return bps.apply(clean,p) if ext=='.bps' else patchfmt.ips_apply(clean,p)
    return clean
def msgs_arrays(A,proc):
    out=[]
    for k,x in enumerate(A.P.ins):
        if x.op==0x31 and x.ref is proc and A.P.ins[k-3].op==0xBC:
            v=A.P.ins[k-3].args[0]
            if v%4==0 and v//4+8<=len(A.S.data()): out.append(A.S.data()[v//4:v//4+8])
    return out
def text_targets(G,T,zones):
    tgt={};common=[]
    for z in zones:
        Z=Zone6(G.get(z));A=script6.Asm(Z.map_script)
        demo=script6.proc_with(A,script6.DEMO);a,b=script6.trade_proc(A,demo)
        mf=[x.args[0] for x in A.P.ins[a:b] if x.op==0xBC and x.args[0] in(0x20,0x100)]
        assert len(set(mf))==1,(z,mf)
        if mf[0]==0x100: tgt[z]=struct.unpack_from('<H',Z.files[0],6)[0]
        else: common.append((z,msgs_arrays(A,A.P.ins[a])))
    if common:
        arrs=[m for _,ms in common for m in ms];assert arrs
        hit=[]
        for i in range(T.count()):
            L=decode_text(T.get(i))
            if all(max(m)<len(L) and 'trade' in L[m[0]].lower() for m in arrs): hit.append(i)
        assert len(hit)==1,hit
        for z,_ in common: tgt[z]=hit[0]
    return tgt
def rebuild_garc(raw,files):
    import takeall6
    doff,E=takeall6.entries(raw)
    out=takeall6.pack(raw,files)
    if len(out)>len(raw):
        for i,(k,s,e,l) in enumerate(E):
            if i in files or raw[s]!=0x11: continue
            c=lz11opt.compress(garc.lz11(raw[s:s+l]))
            if len(c)<l: files[i]=c
            out=takeall6.pack(raw,files)
            if len(out)<=len(raw): break
    assert len(out)<=len(raw)
    out+=b'\xff'*(len(raw)-len(out))
    G1=garc.read(raw);G2=garc.read(out)
    for i in range(len(G1)):
        if i in files: assert garc.lz11(G2[i][0])==garc.lz11(files[i])
        else: assert G2[i][0]==G1[i][0]
    return out
def apply_zones(cur,T,newline_idx_of,tag='st6'):
    G=Garc(cur);zones=script6.trade_zones(G);files={};log={}
    for z in zones:
        mini,info=script6.edit_zone(G.get(z),newline_idx_of[z],tag)
        c=lz11opt.compress(mini);assert lz11_decompress(c)==mini;files[z]=c;log[z]=info
    return rebuild_garc(cur,files),log
def selftrade_garc(cur,eng_text,line_count_of_file=None):
    G=Garc(cur);T=Garc(eng_text);zones=script6.trade_zones(G)
    tgt=text_targets(G,T,zones)
    idx={z:(line_count_of_file or (lambda f:len(text_lines_raw(T.get(f)))))(f) for z,f in tgt.items()}
    new,log=apply_zones(cur,T,idx)
    for z in log: log[z].update(text_file=tgt[z],line=idx[z])
    return new,log,tgt
def main(REPO,IN,fam,OUT):
    rep={}
    for k,folder,tid,mods,src,sg,texts,eng in SETS[fam]:
        base=os.path.join(REPO,folder,'azahar-mods',tid,mods);rf=os.path.join(base,'romfs_ext');r={}
        code=rd(os.path.join(IN,src,'code.bin'));crs=rd(os.path.join(IN,src,'static.crs'))
        cro=rd(os.path.join(IN,src,'DllField.cro'));ccur=cur_of(cro,os.path.join(rf,'DllField.cro'))
        new,info=cro6.build(cro,ccur,crs,code)
        pb=patchfmt.bps_make(cro,new);pi=patchfmt.ips_make(cro,new)
        assert bps.apply(cro,pb)==new and patchfmt.ips_apply(cro,pi)==new
        w(os.path.join(rf,'DllField.cro.bps'),pb);w(os.path.join(rf,'DllField.cro.ips'),pi);w(os.path.join(OUT,k+mods.replace('/','_'),'DllField.cro'),new)
        r['cro']=dict(clean=sha(cro),after=sha(new),after_crc=crc(new),**{a:(hex(b) if isinstance(b,int) else b) for a,b in info.items()})
        g=rd(os.path.join(IN,src,sg));gb=os.path.join(rf,sg);gcur=cur_of(g,gb)
        tsrc={t:rd(os.path.join(IN,k,t)) for t in texts}
        gnew,log,tgt=selftrade_garc(gcur,tsrc[texts[eng]])
        pb=tools_plan.make(g,gnew) if len(g)!=len(gnew) else patchfmt.bps_make(g,gnew)
        assert bps.apply(g,pb)==gnew;w(gb+'.bps',pb)
        if os.path.exists(gb+'.ips') or len(g)==len(gnew):
            pi=patchfmt.ips_make(g,gnew);assert patchfmt.ips_apply(g,pi)==gnew;w(gb+'.ips',pi)
        w(os.path.join(OUT,k+mods.replace('/','_'),sg),gnew)
        r['garc']=dict(path=sg,clean=sha(g),before=sha(gcur),after=sha(gnew),after_crc=crc(gnew),size=(len(g),len(gcur),len(gnew)),zones={str(z):v for z,v in log.items()})
        r['text']={}
        for t in texts:
            T=Garc(tsrc[t]);rep_={}
            for f in sorted(set(tgt.values())):
                n0=len(text_lines_raw(T.get(f)))
                assert all(v['line']==n0 for z,v in log.items() if tgt[z]==f),(t,f)
                nt,ix=text_append(T.get(f),LINE);assert ix==n0;rep_[(f,0)]=nt
            tn=garc_replace(tsrc[t],rep_)
            for (f,_),nt in rep_.items(): assert decode_text(Garc(tn).get(f))[-1]==LINE.replace('\n','\\n')
            pt=tools_plan.make(tsrc[t],tn);assert bps.apply(tsrc[t],pt)==tn
            w(os.path.join(rf,t+'.bps'),pt)
            r['text'][t]=dict(clean=sha(tsrc[t]),size=(len(tsrc[t]),len(tn)),after=sha(tn),after_crc=crc(tn),files=sorted(set(tgt.values())))
        rep['%s %s'%(k,mods)]=r
        print(k,mods,r['cro']['cave'],r['cro']['blob'],r['garc']['size'],{z:(v['text_file'],v['line']) for z,v in log.items()})
    json.dump(rep,open(os.path.join(OUT,'selftrade6-%s.json'%fam),'w'),indent=1)
if __name__=='__main__':
    main(*sys.argv[1:5])
