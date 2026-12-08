import sys,os,struct,hashlib
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
sys.path.insert(1,os.path.join(os.path.dirname(H),'postgame','gen67','tools-q7'))
import enc6,garc,lz11opt
from amx3ds import Garc,lz11_decompress
import designs6
from build_scripts import check_script,zone_scripts
DESIGNS={'xy':[designs6.xy_tierno,designs6.xy_kanto,designs6.xy_fossil,designs6.xy_birds],'oras':[designs6.oras_hoenn,designs6.oras_fossils]}
def scripts(raw,fam):
    G=Garc(raw);out={};log=[]
    for fn in DESIGNS[fam]:
        zone,mini=fn(G)
        oe,om=zone_scripts(lz11_decompress(G.get(zone)));ne,nm=zone_scripts(mini)
        chk={}
        if ne!=oe: chk['entity']=check_script(oe,ne,'zone %d entity'%zone)
        if nm!=om: chk['map']=check_script(om,nm,'zone %d map'%zone)
        assert zone not in out
        out[zone]=mini;log.append(dict(design=fn.__name__,zone=zone,checks=chk))
    return out,log
def entries(raw):
    b=raw;hs=struct.unpack_from('<I',b,4)[0];doff=struct.unpack_from('<I',b,0x10)[0]
    o=hs;fs=struct.unpack_from('<I',b,o+4)[0];o+=fs;p=o+12;cnt=struct.unpack_from('<I',b,o+8)[0];r=[]
    for i in range(cnt):
        assert struct.unpack_from('<I',b,p)[0]==1;s,e,l=struct.unpack_from('<3I',b,p+4);r.append((p+4,doff+s,doff+e,l));p+=16
    return doff,r
def pack(raw,files):
    doff,E=entries(raw);b=bytearray(raw[:doff]);body=bytearray()
    for i,(k,s,e,l) in enumerate(E):
        x=files.get(i,raw[s:s+l]);st=len(body);body+=x
        while len(body)%4: body+=b'\xff'
        struct.pack_into('<3I',b,k,st,len(body),len(x))
    out=bytes(b)+bytes(body)
    return out
def build(raw,fam,new_enc,sub_enc=3):
    scr,log=scripts(raw,fam) if fam=='xy' else scripts(raw,fam)
    doff,E=entries(raw);dec={}
    for z,m in scr.items(): dec[z]=bytearray(m)
    if fam=='xy':
        for z,e in new_enc.items():
            d=dec.get(z) or bytearray(garc.lz11(raw[E[z][1]:E[z][1]+E[z][3]]))
            n=struct.unpack_from('<H',d,2)[0];offs=struct.unpack_from('<%dI'%(n+1),d,4)
            assert offs[sub_enc+1]-offs[sub_enc]==len(e);d[offs[sub_enc]:offs[sub_enc+1]]=e;dec[z]=d
    files={i:lz11opt.compress(bytes(d)) for i,d in dec.items()}
    for i,d in dec.items(): assert garc.lz11(files[i])==bytes(d)
    if fam=='oras':
        last=len(E)-1;k,s,e,l=E[last];d=raw[s:s+l];c=d[0]==0x11;dd=garc.lz11(d) if c else d
        ident,subs=garc.mini(dd);subs=list(subs)
        for i,x in new_enc.items(): subs[i]=x
        nd=enc6.pack_mini(ident,subs);assert len(nd)==len(dd);files[last]=lz11opt.compress(nd) if c else nd
    out=pack(raw,files);extra=[]
    if len(out)>len(raw):
        cand=[]
        for i,(k,s,e,l) in enumerate(E):
            if i in files or raw[s]!=0x11: continue
            cand.append(i)
        for i in cand:
            k,s,e,l=E[i];dd=garc.lz11(raw[s:s+l]);c=lz11opt.compress(dd)
            if len(c)<l: files[i]=c;extra.append(i)
            out=pack(raw,files)
            if len(out)<=len(raw): break
    assert len(out)<=len(raw),(len(out),len(raw))
    out+=b'\xff'*(len(raw)-len(out))
    G2=garc.read(out);G1=garc.read(raw)
    for i in range(len(G1)):
        if i in files: assert garc.lz11(G2[i][0]) if G2[i][0][0]==0x11 else True
        else: assert G2[i][0]==G1[i][0]
    return out,log,sorted(extra)
