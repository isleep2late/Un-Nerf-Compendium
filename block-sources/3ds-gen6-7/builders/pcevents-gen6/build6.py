import sys,os,struct,json,hashlib,subprocess,tempfile,argparse
H=os.path.dirname(os.path.abspath(__file__));B=os.path.dirname(H)
sys.path.insert(0,H);sys.path.insert(1,os.path.join(B,'selftrade-gen6'));sys.path.insert(2,os.path.join(B,'exclusives-gen6'));sys.path.insert(3,os.path.join(B,'postgame','gen67','tools-q7'))
import cro6,patchfmt,bps,cards6
from crofile import Cro
REPO=cards6.REPO
TID={'OR':'000400000011C400','AS':'000400000011C500'}
SB=0x100000;PAGE=0x1000
SIG={'COUNT':[0xE1A02000,0xE3A00000,0xE1A01000,0xE3510018,0x3081C281,0x23A03000],
     'ISUSED':[0xE1A02000,0xE3510018,0xE3A00001,0x2A000007,0xE0811281,0xE0821181,0xE2911F41,0x0A000003,0xE5D11052],
     'SETCARD':[0xE1A03001,0xE3530018,0xE1A01002,0xE92D4010,0x2A000008,0xE3510000,0x0A000006,0xE0832283,0xE0800182,0xE2800F41,0xE3A02F42],
     'RAND':[0xE92D4070,0xE1A04000,0xE59F5064,0xE5D50003,0xE3500000,0x1A000012]}
sha=lambda b:hashlib.sha1(b).hexdigest()
w=cro6.w
def rd(p): return open(p,'rb').read()
def wr(p,b):
    os.makedirs(os.path.dirname(p),exist_ok=True);open(p,'wb').write(b)
def ips_apply(src,p):
    out=bytearray(src);i=5
    while not(p[i:i+3]==b'EOF' and i+3==len(p)):
        o=int.from_bytes(p[i:i+3],'big');l=int.from_bytes(p[i+3:i+5],'big');i+=5
        if l==0:
            n=int.from_bytes(p[i:i+2],'big');d=p[i+2:i+3]*n;i+=3
        else:
            n=l;d=p[i:i+l];i+=l
        if len(out)<o+n: out+=bytes(o+n-len(out))
        out[o:o+n]=d
    return bytes(out)
def ips_grow(src,dst):
    n=len(src)
    out=bytearray(patchfmt.ips_make(src,dst[:n])[:-3]) if dst[:n]!=src else bytearray(b'PATCH')
    i=n;e=len(dst);assert e<=0xFFFFFF
    while i<e:
        j=i
        if dst[i]==0:
            while j<e and dst[j]==0 and j-i<0xFFFF: j+=1
            if j-i>=8 or j==e:
                assert i!=0x454F46
                out+=i.to_bytes(3,'big')+b'\0\0'+(j-i).to_bytes(2,'big')+b'\0';i=j;continue
            j=i
        while j<e and j-i<0xFFFF:
            if dst[j]==0:
                k=j
                while k<e and dst[k]==0 and k-j<8: k+=1
                if k-j>=8 or k==e: break
                j=k;continue
            j+=1
        j=min(j,i+0xFFFF)
        if j==i: j=i+1
        assert i!=0x454F46
        out+=i.to_bytes(3,'big')+(j-i).to_bytes(2,'big')+dst[i:j];i=j
    out+=b'EOF'
    assert ips_apply(src,bytes(out))==dst
    return bytes(out)
def apply(src,path):
    p=rd(path)
    return ips_apply(src,p) if path.endswith('.ips') else bps.apply(src,p)
def find_sig(code,name,tend):
    s=struct.pack('<%dI'%len(SIG[name]),*SIG[name]);hits=[];i=code.find(s)
    while i>=0 and i<tend:
        if i%4==0: hits.append(SB+i)
        i=code.find(s,i+1)
    assert len(hits)==1,(name,[hex(h) for h in hits])
    return hits[0]
def resolve_cro(cro,crs):
    c,img,un=cro6.load(cro,crs);S=cro6.stubs(img)
    f=cro6.native(img,'_PostmanGetParameter')
    tg=[cro6.bl_to(img,cro6.BASE,a) for a in range(f,f+0x30,4) if cro6.is_bl(w(img,a-cro6.BASE))]
    inner=[t for t in tg if t not in S];assert len(inner)==1
    fp=inner[0]
    bls=[a for a in range(fp,fp+0x40,4) if cro6.is_bl(w(img,a-cro6.BASE))]
    site=bls[0];stub=cro6.bl_to(img,cro6.BASE,site);assert stub in S
    used=S[cro6.bl_to(img,cro6.BASE,bls[1])]
    assert site-cro6.BASE not in cro6.reloc_targets(c)
    return dict(native=f,findpending=fp,site=site-cro6.BASE,count=S[stub],isused=used,site_word=w(cro,site-cro6.BASE),code_end=c.segs[0][0]+c.segs[0][1],relocs=cro6.reloc_targets(c))
def assemble(cave,sym):
    t=tempfile.mkdtemp()
    subprocess.check_call(['arm-none-eabi-as','-mcpu=mpcore','-o',t+'/c.o',os.path.join(H,'pcevents6.s')])
    subprocess.check_call(['arm-none-eabi-ld','-e','pce','-Ttext=0x%x'%cave,'-o',t+'/c.elf',t+'/c.o']+['--defsym=%s=0x%x'%(k,v) for k,v in sym.items()])
    subprocess.check_call(['arm-none-eabi-objcopy','-O','binary','-j','.text',t+'/c.elf',t+'/c.bin'])
    blob=rd(t+'/c.bin')
    for f in os.listdir(t): os.remove(os.path.join(t,f))
    os.rmdir(t)
    return blob
def free_run(d,a,b,size):
    o=(a+0xF)&~0xF
    while o+size<=b:
        if not any(d[o-16:o+size+16]): return o
        o+=0x10
    raise SystemExit('no free run')
def build(game,ind,tree,tsv,lang):
    R={}
    clean=rd(os.path.join(ind,game,'code.bin'));exh=rd(os.path.join(ind,game,'exheader.bin'))
    cro=rd(os.path.join(ind,game,'DllField.cro'));crs=rd(os.path.join(ind,game,'static.crs'))
    dcode=apply(clean,os.path.join(tree,'exefs','code.ips'))
    aza=apply(exh,os.path.join(tree,'exheader.bin.bps'));luma=apply(exh,os.path.join(tree,'luma','exheader.bin.bps'))
    dcro=apply(cro,os.path.join(tree,'romfs_ext','DllField.cro.ips'))
    daddr,dpages=struct.unpack_from('<II',exh,0x30)
    tsize=struct.unpack_from('<I',exh,0x18)[0];tpages=struct.unpack_from('<I',exh,0x14)[0]
    data_off=len(clean)-dpages*PAGE
    rc=resolve_cro(cro,crs)
    probe=assemble(SB,dict(COUNT=SB,ISUSED=SB,SETCARD=SB,RAND=SB,TABLE=0,FLAGS=0,NCARDS=0))
    relayer=w(dcro,rc['site'])!=rc['site_word']
    if relayer:
        x=w(dcro,rc['site']);cc0=rc['site']+8+4*(x&0xFFFFFF)
        assert x>>24==0xEB and w(dcro,cc0)==0xE51FF004
        cv=w(dcro,cc0+4)-SB;t0=w(dcode,cv+len(probe)-12);cut=data_off+t0-daddr;grown=len(dcode)-cut
        assert w(dcode,cv)==w(probe,0) and grown>0 and grown%PAGE==0
        dcode=dcode[:cv]+bytes(len(probe))+dcode[cv+len(probe):cut]
        dcro=bytearray(dcro);struct.pack_into('<I',dcro,rc['site'],rc['site_word']);dcro[cc0:cc0+8]=bytes(8);dcro=bytes(dcro)
        aza=bytearray(aza);struct.pack_into('<I',aza,0x3C,struct.unpack_from('<I',aza,0x3C)[0]-grown);aza=bytes(aza)
        luma=bytearray(luma);struct.pack_into('<II',luma,0x34,struct.unpack_from('<I',luma,0x34)[0]-grown//PAGE,struct.unpack_from('<I',luma,0x38)[0]-grown);luma=bytes(luma)
    end_addr=daddr+struct.unpack_from('<I',luma,0x38)[0]
    assert struct.unpack_from('<I',luma,0x3C)[0]==0 and end_addr%PAGE==0
    assert len(dcode)==data_off+end_addr-daddr,(hex(len(dcode)),hex(end_addr))
    assert struct.unpack_from('<I',aza,0x3C)[0]==end_addr-(daddr+dpages*PAGE)
    A={k:find_sig(clean,k,tsize) for k in SIG}
    assert A['COUNT']==rc['count'] and A['ISUSED']==rc['isused']
    for k in SIG: assert dcode[A[k]-SB:A[k]-SB+16]==clean[A[k]-SB:A[k]-SB+16],k
    rows=cards6.select(game,lang,tsv);cards,flags=cards6.table(rows);n=len(rows)
    TABLE=end_addr;FLAGS=TABLE+len(cards)
    tbl=cards+flags;tbl+=bytes(-len(tbl)%PAGE);pages=len(tbl)//PAGE
    cave=free_run(dcode,tsize,tpages*PAGE,len(probe))
    blob=assemble(SB+cave,dict(COUNT=A['COUNT'],ISUSED=A['ISUSED'],SETCARD=A['SETCARD'],RAND=A['RAND'],TABLE=TABLE,FLAGS=FLAGS,NCARDS=n))
    assert len(blob)==len(probe)
    code=bytearray(dcode);code[cave:cave+len(blob)]=blob;code+=tbl;code=bytes(code)
    naza=bytearray(aza);struct.pack_into('<I',naza,0x3C,struct.unpack_from('<I',aza,0x3C)[0]+len(tbl))
    nluma=bytearray(luma);struct.pack_into('<II',nluma,0x34,struct.unpack_from('<I',luma,0x34)[0]+pages,struct.unpack_from('<I',luma,0x38)[0]+len(tbl))
    ncro=bytearray(dcro)
    pend=(rc['code_end']+0xFFF)&~0xFFF
    last=max(i for i in range(rc['code_end'],pend) if dcro[i]) if any(dcro[rc['code_end']:pend]) else rc['code_end']-1
    cc=(last+1+0xF)&~0xF
    assert cc+8<=pend and not any(dcro[cc:cc+8]) and not any(cc<=t<cc+8 for t in rc['relocs'])
    struct.pack_into('<II',ncro,cc,0xE51FF004,SB+cave)
    struct.pack_into('<I',ncro,rc['site'],cro6.branch(rc['site'],cc,True))
    ncro=bytes(ncro)
    P={'exefs/code.ips':ips_grow(clean,code),'exheader.bin.bps':patchfmt.bps_make(exh,bytes(naza)),'luma/exheader.bin.bps':patchfmt.bps_make(exh,bytes(nluma)),
       'romfs_ext/DllField.cro.ips':patchfmt.ips_make(cro,ncro)}
    assert ips_apply(clean,P['exefs/code.ips'])==code and ips_apply(cro,P['romfs_ext/DllField.cro.ips'])==ncro
    R=dict(game=game,titleId=TID[game],rebuilt_over_existing_layer=relayer,cards=n,pokemon=sum(r['type']==0 for r in rows),items=sum(r['type']==1 for r in rows),
           cave='0x%X'%(SB+cave),cave_size=len(blob),table='0x%X'%TABLE,flags='0x%X'%FLAGS,table_bytes=len(tbl),
           addr={k:'0x%X'%v for k,v in A.items()},cro=dict(findpending='0x%X'%(rc['findpending']-cro6.BASE),site='0x%X'%rc['site'],stub='0x%X'%cc),
           clean=dict(code=sha(clean),exheader=sha(exh),DllField=sha(cro)),base=dict(code=sha(dcode),DllField=sha(dcro)),
           result=dict(code=sha(code),exheader_azahar=sha(bytes(naza)),exheader_luma=sha(bytes(nluma)),DllField=sha(ncro)),
           patches={k:sha(v) for k,v in P.items()},
           list=[dict(index=r['index'],card_id=r['card_id'],flag=r['flag'],type=r['type'],species=r['species'],item=r['item'],date=r['date']) for r in rows])
    return P,R,dict(code=code,cro=ncro,aza=bytes(naza),luma=bytes(nluma),rows=rows,A=A,cave=SB+cave,TABLE=TABLE,FLAGS=FLAGS,rc=rc,crs=crs)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--inputs',required=True);ap.add_argument('--base',default=None);ap.add_argument('--out',default=None)
    ap.add_argument('--tsv',default=os.path.join(H,'dates-oras.tsv'));ap.add_argument('--lang',type=int,default=2);ap.add_argument('--games',default='OR,AS')
    a=ap.parse_args();man={}
    for g in a.games.split(','):
        tree=os.path.join(a.base or os.path.join(REPO,'gen6_oras','azahar-mods'),TID[g],'all')
        P,R,_=build(g,a.inputs,tree,a.tsv,a.lang)
        ot=os.path.join(a.out or os.path.join(REPO,'gen6_oras','azahar-mods'),TID[g],'all')
        for k,v in P.items(): wr(os.path.join(ot,k),v)
        man[g]=R;print(g,R['cards'],R['cave'],R['table'],R['result'])
    return man
if __name__=='__main__':
    m=main()
    json.dump(m,open(os.path.join(H,'manifest.json'),'w'),indent=1)
