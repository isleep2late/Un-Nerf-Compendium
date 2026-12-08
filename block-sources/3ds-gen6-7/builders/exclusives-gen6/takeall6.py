import sys,os,struct,hashlib
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
sys.path.insert(1,os.path.join(os.path.dirname(H),'postgame','gen67','tools-q7'))
import enc6,garc,lz11opt
from amx3ds import Garc,lz11_decompress
import designs6
from build_scripts import check_script,zone_scripts
from amx3ds import I,L
from zone6 import Zone6,Asm
ORAS_MB=dict(champion=2720,ball=1461,done=1099)
def oras_masterball(zone):
    def fn(G):
        d=ORAS_MB;z=Zone6(G.get(zone));E=Asm(z.ent_script)
        assert E.cip is not None and E.cip.op==0x2E
        tag='tamb%d'%zone
        ins=E.nat('FlagGet',d['champion'])+[I('JZER',0,ref=tag+'_s')]
        ins+=E.nat('FlagGet',d['done'])+[I('JNZ',0,ref=tag+'_s')]
        ins+=E.nat('FlagReset',d['ball'])+E.nat('FlagSet',d['done'])+[L(tag+'_s')]
        E.P.insert_after(E.cip,ins)
        return zone,z.build(ent_script_bytes=E.build())
    fn.__name__='oras_masterball_zone%d'%zone
    return fn
from amx3ds import lz11_compress
from amx3ds import REL
def _sigs(A,n=None):
    P=A.P.ins;st=[k for k,x in enumerate(P) if x.op==0x2E]+[len(P)];nat=A.S.natives();out=[]
    for a,b in zip(st,st[1:]):
        body=P[a:b] if n is None else P[a:min(b,a+n)]
        out.append((P[a],tuple((x.op,tuple(x.args) if x.op not in REL and x.op not in (0x82,0x31,0x87) else ((nat[x.args[0]],) if x.op==0x87 else ())) for x in body)))
    return out
def helpers_like_fossil(G,A):
    F=Asm(Zone6(G.get(designs6.XY_FOSSIL['zone'])).map_script)
    h=designs6.case_handler(F,designs6.XY_FOSSIL['talk_script'])
    tf=designs6.calls_in(F,h)[-1].ref;inner=designs6.calls_in(F,tf)
    want=[inner[0].ref,inner[-2].ref,inner[-1].ref];res=[]
    for n,wf in zip((None,None,12),want):
        ws=dict((id(p),s) for p,s in _sigs(F,n))[id(wf)]
        m=[p for p,s in _sigs(A,n) if s==ws]
        if len(m)!=1: raise ValueError('helper not matched uniquely (%d)'%len(m))
        res.append(m[0])
    return res
XY_MB=dict(zone=85,talk_script=8,champion=2640,done=1095,item=1,talker_work=32785)
def xy_kanto_masterball(G):
    zone,mini=designs6.xy_kanto(G);assert zone==XY_MB['zone']
    d=XY_MB;z=Zone6(lz11_compress(mini));A=Asm(z.map_script)
    give_fn=designs6.proc_with_native(A,'ItemAddCheck')
    begin_fn,close_fn,end_fn=helpers_like_fossil(G,A)
    designs6.hook_existing_case(A,d['talk_script'],'tamb')
    ins=[L('tamb'),I('PROC')]
    ins+=A.nat('FlagGet',d['champion'])+[I('JZER',0,ref='tamb_no')]
    ins+=A.nat('FlagGet',d['done'])+[I('JNZ',0,ref='tamb_no')]
    ins+=A.nat('WorkGet',d['talker_work'])+[I('PUSH.pri'),I('PUSH.P.C',4),I('CALL',0,ref=begin_fn)]
    ins+=A.nat('ItemAddCheck',d['item'],1)+[I('JZER',0,ref='tamb_full')]
    ins+=[I('PUSH.P.C',1),I('PUSH.P.C',1),I('PUSH.P.C',d['item']),I('PUSH.P.C',12),I('CALL',0,ref=give_fn)]
    ins+=A.nat('FlagSet',d['done'])+[I('JUMP',0,ref='tamb_end'),L('tamb_full')]
    ins+=[I('PUSH.P.C',1),I('PUSH.P.C',1),I('PUSH.P.C',d['item']),I('PUSH.P.C',12),I('CALL',0,ref=give_fn)]
    ins+=[L('tamb_end'),I('PUSH.P.C',0),I('PUSH.P.C',4),I('CALL',0,ref=close_fn),I('PUSH.P.C',0),I('CALL',0,ref=end_fn)]
    ins+=[I('CONST.P.pri',1),I('RETN'),L('tamb_no'),I('ZERO.pri'),I('RETN')]
    A.append(ins)
    return zone,z.build(map_script_bytes=A.build())
DESIGNS={'xy':[designs6.xy_tierno,xy_kanto_masterball,designs6.xy_fossil,designs6.xy_birds],'oras':[designs6.oras_hoenn,designs6.oras_fossils,oras_masterball(97),oras_masterball(174)]}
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
