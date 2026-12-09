import sys,os,struct,subprocess,tempfile,re
H=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,os.path.join(os.path.dirname(H),'postgame','gen67','tools-q7'))
from amx3ds import Garc,Script,Prog,I,L,decode,lz11_decompress,lz11_compress,materialize,fnv,script_add_native,u16,u32
B=0x100000
MAGIC=b'\xe0\xf1\x0a\x0a'
LINE='Want to trade with yourself?\nYou get the same Pokémon back, and it can\nevolve the way traded Pokémon do.'
def w32(d,a): return struct.unpack_from('<I',d,a-B)[0]
def bl_target(d,a):
    x=w32(d,a)
    assert (x>>24)&0xF in (0xA,0xB),hex(a)
    o=x&0xFFFFFF
    if o&0x800000: o-=1<<24
    return a+8+4*o
def bl(at,to,link=True):
    return (0xE<<28)|((0xB if link else 0xA)<<24)|(((to-at-8)>>2)&0xFFFFFF)
def native(d,name):
    s=d.find(name.encode()+b'\0');assert s>0
    a=struct.pack('<I',B+s);i=d.find(a)
    assert i>=0 and d.find(a,i+1)<0
    return struct.unpack_from('<I',d,i+4)[0]
def scan(d,start,n,word,mask=0xFFFFFFFF):
    out=[]
    for k in range(n):
        if w32(d,start+4*k)&mask==word: out.append(start+4*k)
    return out
def vtable(d,cls):
    s=B+d.find(cls.encode()+b'\0')
    n=len(d)//4;W=struct.unpack('<%dI'%n,d[:4*n])
    ti=[B+4*i-4 for i in range(n) if W[i]==s]
    assert len(ti)==1
    vt=[B+4*i+4 for i in range(n) if W[i]==ti[0]]
    assert len(vt)==1
    return vt[0]
def ldr_imm(x,rd,rn):
    return x&0xFFFFF000==(0xE5900000|(rn<<16)|(rd<<12))
def imm(x):
    v=x&0xFF;n=((x>>8)&0xF)*2
    return ((v>>n)|(v<<(32-n)))&0xFFFFFFFF
def resolve(d):
    r={}
    isl=native(d,'PokeTradeIsLoaded');r['isloaded']=isl
    a=[x for x in scan(d,isl,0x60,0xE594400C) if w32(d,x-4)==0xE2840004];assert len(a)==1;r['hookA']=a[0]
    vt=vtable(d,'N3App5Event14PokeTradeEventE');upd=w32(d,vt+16);r['update']=upd
    c=[x for x in range(upd,upd+0x200,4) if ldr_imm(w32(d,x),0,4) and w32(d,x+4)==0xE3A09000 and w32(d,x+8)==0xE35000FF];assert len(c)==1
    r['hookC']=c[0];r['TRAY']=w32(d,c[0])&0xFFF
    r['GM']=bl_target(d,c[0]+0x10)
    box=[x for x in range(upd,upd+0x200,4) if w32(d,x)&0xFFFFF000==0xE2800000 and w32(d,x+4)&0xFFFFF000==0xE2800000 and (w32(d,x+8)>>24)&0xF==0xB];assert len(box)==1
    r['BOXLOAD']=bl_target(d,box[0]+8);r['BOXA']=imm(w32(d,box[0]));r['BOXB']=imm(w32(d,box[0]+4))
    gm=[x for x in scan(d,upd,0x80,0xE590000C) if (w32(d,x+4)>>24)&0xF==0xB and ldr_imm(w32(d,x-4),1,4)];assert len(gm)==1
    r['GETMEMBER']=bl_target(d,gm[0]+4);r['POS']=w32(d,gm[0]-4)&0xFFF
    ex=native(d,'PokeTradeExec');calls=[x for x in range(ex,ex+0x40,4) if (w32(d,x)>>24)&0xF==0xB];make=bl_target(d,calls[3])
    cp=[x for x in range(make,make+0x180,4) if w32(d,x)&0xFFFFF000==0xE2840000 and (w32(d,x+4)>>24)&0xF==0xB and w32(d,x-4)&0xFFFF0000==0xE5950000];assert len(cp)==1
    r['COPYFROM']=bl_target(d,cp[0]+4);r['RECV']=w32(d,cp[0])&0xFF
    assert r['GM']==bl_target(d,isl+0x10)
    return r
def assemble(cave,sym,eq):
    t=tempfile.mkdtemp()
    subprocess.check_call(['arm-none-eabi-as','-mcpu=mpcore','-o',t+'/c.o',os.path.join(H,'selftrade7.s')]+sum([['--defsym','%s=%d'%(k,v)] for k,v in eq.items()],[]))
    subprocess.check_call(['arm-none-eabi-ld','-Ttext=0x%x'%cave,'-o',t+'/c.elf',t+'/c.o']+['--defsym=%s=0x%x'%(k,v) for k,v in sym.items()])
    subprocess.check_call(['arm-none-eabi-objcopy','-O','binary','-j','.text',t+'/c.elf',t+'/c.bin'])
    nm=subprocess.check_output(['arm-none-eabi-nm',t+'/c.elf']).decode()
    syms={l.split()[2]:int(l.split()[0],16) for l in nm.splitlines() if len(l.split())==3}
    return open(t+'/c.bin','rb').read(),syms
def free_cave(d,after,size):
    o=after-B
    while o<len(d):
        if not any(d[o-0x10:o+size]) and (o+size)<=((o+0xFFF)&~0xFFF):
            return B+o
        o+=0x10
    raise SystemExit('no cave')
def build_code(clean,cur,cave_after):
    r=resolve(clean)
    d=bytearray(cur)
    for k in ('hookA','hookC'): assert w32(cur,r[k])==w32(clean,r[k])
    cave=free_cave(cur,cave_after,0x100)
    blob,s=assemble(cave,{k:r[k] for k in ('GM','BOXLOAD','GETMEMBER','COPYFROM')},{k:r[k] for k in ('TRAY','POS','RECV','BOXA','BOXB')})
    o=cave-B;assert not any(d[o:o+len(blob)])
    d[o:o+len(blob)]=blob
    struct.pack_into('<I',d,r['hookA']-B,bl(r['hookA'],s['caveA']))
    struct.pack_into('<I',d,r['hookC']-B,bl(r['hookC'],s['caveC']))
    r.update(cave=cave,caveA=s['caveA'],caveC=s['caveC'],blob=len(blob))
    return bytes(d),r
def load(raw):
    packed=raw[:1]==b'\x11' and raw[4:8]!=MAGIC
    dd=lz11_decompress(raw) if packed else raw
    return (Script(dd) if dd[4:8]==MAGIC else None),packed
def find_trade_script(G):
    h=fnv('PokeTradeIsLoaded');hit=[]
    for i in range(G.count()):
        S,p=load(G.get(i))
        if S is not None and h in S.natives(): hit.append(i)
    assert len(hit)==1,hit
    return hit[0]
def nat_index(S,name):
    return S.natives().index(fnv(name))
def edit_script(S,newmsg):
    P=Prog(S.code());ins=P.ins
    def sysreq(name):
        k=nat_index(S,name);return [x for x in ins if x.op==0x87 and x.args[0]==k]
    fg=sysreq('FlagGet');assert len(fg)==1;fg=fg[0];k=P.index(fg)
    assert ins[k-1].op==0xBE and ins[k+1].op==0x35
    flagset_branch_end=ins[k+1].ref
    j=k+2;calls=[]
    while ins[j] is not flagset_branch_end:
        if ins[j].op==0x31: calls.append(ins[j])
        j+=1
    assert len(calls)==3,len(calls)
    msgproc,waitproc,closeproc=[c.ref for c in calls]
    closecall_push=ins[P.index(calls[2])-2]
    assert closecall_push.op==0xBC and closecall_push.args==[0]
    after_yesno=[x for x in ins[P.index(flagset_branch_end):] if x.op==0x36][0]
    trade_go=after_yesno.ref
    yn_call=ins[P.index(after_yesno)-3]
    assert yn_call.op==0x31;yesno=yn_call.ref
    isl=sysreq('PokeTradeIsLoaded');assert len(isl)==1
    pushes=ins[P.index(isl[0])-3:P.index(isl[0])]
    assert [x.op for x in pushes]==[0xBE,0xBE,0xBE] and pushes[0].args==[12]
    egg=sysreq('GetSelectMonsIsEgg');assert len(egg)==1
    eggj=ins[P.index(egg[0])+1];assert eggj.op==0x35
    checks_start=eggj.ref
    ld=sysreq('PokeTradeLoad');assert len(ld)==1
    tail=[x for x in ins[:P.index(ld[0])] if x.op==0x31 and x.ref is msgproc][-1]
    q=P.index(tail)
    while not (ins[q].op==0xBC and ins[q].args==[0] and ins[q+1].op==0xBC and ins[q+1].args==[1]): q-=1
    checks_done=ins[q]
    msg=[ins[P.index(calls[0])-k2] for k2 in range(7,0,-1)]
    new=[I('PUSH.P.C',0),I('PUSH.P.C',1),I('PUSH.P.C',15),I('PUSH.P.C',1),I('PUSH.P.C',newmsg),I('PUSH.P.S',24),I('PUSH.P.C',24),I('CALL',0,ref=msgproc),
         I('PUSH.P.C',0),I('PUSH.P.C',4),I('CALL',0,ref=yesno),I('JZER',0,ref=closecall_push),
         I('LOAD.P.S.pri',12),I('CONST.P.alt',0x80),I('OR'),I('STOR.P.S.pri',12),I('JUMP',0,ref=trade_go)]
    P.insert_before(closecall_push,new)
    assert checks_start.op==0xBC and checks_start.args==[0]
    P.insert_after(checks_start,[I('LOAD.P.S.pri',12),I('CONST.P.alt',0x80),I('AND'),I('JZER',0,ref='st7_chk'),I('STACK.P',-4),I('JUMP',0,ref=checks_done),L('st7_chk')])
    code=P.encode()
    return S.build(code)
def text_lines_raw(d):
    sections,lines,total,init,sdo=struct.unpack_from('<HHIII',d,0)
    assert sections==1 and init==0 and sdo==0x10
    return [(d[u32(d,sdo+4+8*i)+sdo:u32(d,sdo+4+8*i)+sdo+2*u16(d,sdo+8+8*i)],u16(d,sdo+8+8*i)) for i in range(lines)]
def text_encode_chars(chars,index):
    key=(0x7C89+index*0x2983)&0xFFFF;out=bytearray()
    for c in chars:
        out+=struct.pack('<H',c^key);key=((key<<3)|(key>>13))&0xFFFF
    return bytes(out)
def chars_of(s):
    out=[]
    for ch in s:
        out.append(0x0A if ch=='\n' else ord(ch))
    return out
def text_append(d,s):
    lines=text_lines_raw(d);idx=len(lines)
    cs=chars_of(s)+[0]
    items=lines+[(text_encode_chars(cs,idx),len(cs))]
    n=len(items);table=bytearray();body=bytearray();start=4+8*n
    for raw,ln in items:
        table+=struct.pack('<IHH',start+len(body),ln,0);body+=raw
        while len(body)%4: body+=b'\0'
    sect=struct.pack('<I',4+len(table)+len(body))+table+body
    out=struct.pack('<HHIII',1,n,len(sect),0,0x10)+sect
    assert [r for r,_ in text_lines_raw(out)[:idx]]==[r for r,_ in lines]
    return out,idx
def garc_replace(src,rep):
    G=Garc(src);plan,total=G.rebuild(rep);t=materialize(plan,src,total);G2=Garc(t)
    for i,(vec,subs) in enumerate(G.entries):
        for b,_s,_e,_l in subs: assert G2.get(i,b)==rep.get((i,b),G.get(i,b))
    return t
def trade_text_index(G):
    from text67 import decode_text
    hit=[]
    for i in range(G.count()):
        try: L_=decode_text(G.get(i))
        except Exception: continue
        if any('trade it for my' in s for s in L_) and any("can’t trade with a person who has only" in s or "can't trade with a person who has only" in s for s in L_): hit.append(i)
    assert len(hit)==1,hit
    return hit[0]
