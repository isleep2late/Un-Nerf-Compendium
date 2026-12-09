import sys,os,struct
H=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,os.path.join(os.path.dirname(H),'postgame','gen67','tools-q7'))
from amx3ds import Garc,Script,Prog,I,L,fnv,lz11_decompress,NAMES,u16
from zone6 import Zone6,Asm
DEMO=fnv('CallFieldTradeDemo')
CHECK=fnv('FieldTradeCheckSelectMons')
SELFBIT=0x100
def procs(P):
    return [k for k,x in enumerate(P) if x.op==0x2E]+[len(P)]
def proc_with(A,h):
    nat=A.S.natives();P=A.P.ins;st=procs(P);out=[]
    for a,b in zip(st,st[1:]):
        if any(x.op==0x87 and nat[x.args[0]]==h for x in P[a:b]): out.append(P[a])
    assert len(out)==1,len(out)
    return out[0]
def trade_zones(G):
    out=[]
    for z in range(G.count()):
        try: Z=Zone6(G.get(z))
        except Exception: continue
        if DEMO in Z.map_script.natives(): out.append(z)
    return out
def trade_proc(A,demo):
    P=A.P.ins;st=procs(P);hit=[]
    for a,b in zip(st,st[1:]):
        if any(x.op==0x31 and x.ref is demo for x in P[a:b]): hit.append((a,b))
    assert len(hit)==1,hit
    return hit[0]
def is_msgid_load(P,k):
    x=P[k]
    if not(x.op==0xA4):return 0
    if P[k+1].op==0xC5 and P[k+2].op==0x09 and P[k+3].op==0x24: return 4
    if P[k+1].op==0x09 and P[k+2].op==0x24: return 3
    return 0
def edit(A,newmsg,tag):
    P=A.P.ins;demo=proc_with(A,DEMO);check=proc_with(A,CHECK)
    a,b=trade_proc(A,demo);body=P[a:b]
    flag=4*len(A.S.data())
    jn=None
    for k in range(a,b):
        x=P[k]
        if x.op==0x36 and P[k-1].op==0xA4 and P[k-2].op==0xB1 and P[k-1].args==P[k-2].args and P[k-3].op==0x31:
            jn=k;break
    assert jn is not None
    yn=P[jn-3];local=P[jn-2].args[0]
    open_end=jn-3
    while not(P[open_end].op==0x2C or P[open_end].op==0xBF): open_end-=1
    opener=[P[k] for k in range(open_end-2,open_end)]
    assert [x.op for x in opener]==[0xBC,0x31],[NAMES.get(x.op) for x in opener]
    ynpush=[P[k] for k in range(open_end+1,jn-3)]
    assert [x.op for x in ynpush]==[0xBC,0xBC],[NAMES.get(x.op) for x in ynpush]
    accept=P[jn].ref
    k=jn+1;msgstart=k
    while P[k].op!=0x31: k+=1
    msgcall=P[k];seq=P[msgstart:k+1]
    j=[i for i in range(len(seq)) if is_msgid_load(seq,i)]
    assert len(j)==1
    j=j[0];n=is_msgid_load(seq,j)
    q=[I(NAMES[x.op],*x.args,ref=x.ref) for x in seq[:j]]+[I('PUSH.C',newmsg)]+[I(NAMES[x.op],*x.args,ref=x.ref) for x in seq[j+n:]]
    q+=[I(NAMES[x.op],*x.args,ref=x.ref) for x in opener]
    q+=[I(NAMES[x.op],*x.args) for x in ynpush]+[I('CALL',0,ref=yn),I('JZER',0,ref=tag+'_no')]
    q+=[I('CONST.pri',1),I('STOR.pri',flag),I('JUMP',0,ref=accept),L(tag+'_no')]
    P[msgstart:msgstart]=q
    cc=[x for x in P if x.op==0x31 and x.ref is check]
    assert len(cc)==1;cc=cc[0];sw=P[P.index(cc)+1];assert sw.op==0x81
    A.P.insert_after(cc,[I('PUSH.pri'),I('LOAD.pri',flag),I('JZER',0,ref=tag+'_k'),I('POP.pri'),I('PUSH.pri'),I('EQ.P.C.pri',2),I('JZER',0,ref=tag+'_k'),
                         I('POP.pri'),I('CONST.P.pri',3),I('JUMP',0,ref=tag+'_s'),L(tag+'_k'),I('POP.pri'),L(tag+'_s')])
    dc=[x for x in P if x.op==0x31 and x.ref is demo]
    assert len(dc)==1;dc=dc[0];k=P.index(dc)
    assert P[k-1].op==0xBC and P[k-1].args==[12] and P[k-2].op==0xBE and P[k-2].args==[12]
    P[k-2:k-1]=[I('LOAD.pri',flag),I('SHL.C.pri',8),I('LOAD.P.S.alt',12),I('OR'),I('PUSH.pri')]
    k=P.index(dc)+1
    ret=None
    while k<len(P) and P[k].op!=0x2E:
        if P[k].op==0xAB and P[k].args==[1] and P[k+1].op in(0xBF,0x30): ret=P[k];break
        k+=1
    assert ret is not None
    A.P.insert_after(ret,[I('LOAD.alt',flag),I('ADD')])
    fs=[k for k in range(P.index(dc),P.index(ret)) if P[k].op==0x87 and P[k-1].op==0xBE and P[k-1].args==[0x10] and P[k].args[1]==4]
    assert len(fs)<=1
    if fs:
        x=P[fs[0]];A.P.insert_before(P[fs[0]-1],[I('LOAD.pri',flag),I('JNZ',0,ref=tag+'_f')]);A.P.insert_after(x,[L(tag+'_f')])
    A.P.insert_after(body[0],[I('ZERO.pri'),I('STOR.pri',flag)])
    mf=[x.args[0] for x in seq if x.op==0xBC and x.args[0] in (0x20,0x100)]
    assert len(mf)==1
    return flag,dict(proc=body[0].pos,size=b-a,flagset=bool(fs),msgflag=mf[0])
def edit_zone(raw,newmsg,tag):
    Z=Zone6(raw);A=Asm(Z.map_script)
    flag,info=edit(A,newmsg,tag)
    out=_build(A,A.P.encode(),list(A.S.data())+[0])
    info['flag']=flag
    return Z.build(map_script_bytes=out),info
def _build(A,code,data):
    if A.cip is not None:
        hd=bytearray(A.S.header);struct.pack_into('<I',hd,0x1C,A.cip.pos);A.S.header=bytes(hd)
    if A.pubs:
        hd=bytearray(A.S.header);base=struct.unpack_from('<I',hd,0x20)[0]
        for o,x in A.pubs: struct.pack_into('<I',hd,base+(o-A.pubs[0][0]),x.pos)
        A.S.header=bytes(hd)
    return A.S.build(code,data)
