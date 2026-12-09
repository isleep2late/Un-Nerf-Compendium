import sys,os,struct,json
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_CODE,UC_HOOK_MEM_UNMAPPED
from unicorn.arm_const import *
import cro6
from crofile import Cro
SB=0x100000;BASE=cro6.BASE;TRAPS=0x0E000000;ARENA=0x20000000;STACK=0x30000000;STOP=0x0D000000
R=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
def u32(b,o): return struct.unpack_from('<I',b,o)[0]
class Rig:
    def __init__(s,code,crs,cro_patched,info):
        s.code=code;s.info=info
        c,img,un=cro6.load(cro_patched,crs);s.img=bytearray(img)
        s.stub=cro6.stubs(img)
        s.trapmap={}
        for i,(a,t) in enumerate(sorted(s.stub.items())):
            tr=TRAPS+4*i;s.trapmap[tr]=t;struct.pack_into('<I',s.img,a-BASE+4,tr)
        s.trapmap[TRAPS+0x10000]='generic'
        u=s.u=Uc(UC_ARCH_ARM,UC_MODE_ARM)
        u.mem_map(SB,(len(code)+0x200000+0xFFF)&~0xFFF);u.mem_write(SB,code)
        u.mem_map(BASE,(len(s.img)+0xFFF)&~0xFFF);u.mem_write(BASE,bytes(s.img))
        u.mem_map(TRAPS,0x20000);u.mem_write(TRAPS,struct.pack('<I',0xE12FFF1E)*0x8000)
        u.mem_map(ARENA,0x1000000);u.mem_map(STACK-0x100000,0x100000);u.mem_map(STOP,0x1000)
        s.brk=ARENA;s.log=[];s.err=[]
        s.fvt=s.alloc(0x400)
        for k in range(0x100): s.w(s.fvt+4*k,TRAPS+0x10000)
        s.nop_fns=set()
        u.hook_add(UC_HOOK_CODE,s.trap,begin=TRAPS,end=TRAPS+0x20000)
        u.hook_add(UC_HOOK_MEM_UNMAPPED,s.bad)
    def alloc(s,n):
        a=s.brk;s.brk+=(n+0xFF)&~0xFF;return a
    def w(s,a,v): s.u.mem_write(a,struct.pack('<I',v&0xFFFFFFFF))
    def r(s,a): return struct.unpack('<I',s.u.mem_read(a,4))[0]
    def rb(s,a,n): return bytes(s.u.mem_read(a,n))
    def reg(s,i): return s.u.reg_read(R[i])
    def bad(s,u,acc,addr,size,val,ud):
        s.err.append(('unmapped',hex(addr),hex(u.reg_read(UC_ARM_REG_PC))));return False
    def obj(s):
        o=s.alloc(0x2000);s.w(o,s.fvt);return o
    def core(s,data,party=0):
        c=s.alloc(0x40);buf=s.alloc(0x200);s.u.mem_write(buf,data)
        s.w(c+4,party);s.w(c+8,buf);s.u.mem_write(c+0xc,b'\x01\x00');return c
    def pkm(s,vt,data):
        o=s.alloc(0x40);s.w(o,vt);s.w(o+0xc,s.core(data));return o
    def call(s,fn,args,limit=200000):
        sp=STACK-0x1000
        for i,a in enumerate(args[:4]): s.u.reg_write(R[i],a)
        s.u.reg_write(UC_ARM_REG_SP,sp);s.u.reg_write(UC_ARM_REG_LR,STOP)
        s.u.emu_start(fn,STOP,count=limit)
        return s.reg(0)
    def trap(s,u,addr,size,ud):
        t=s.trapmap.get(addr)
        a=[s.reg(i) for i in range(4)];sp=u.reg_read(UC_ARM_REG_SP)
        st=[s.r(sp+4*i) for i in range(4)]
        v=s.fake(t,a,st)
        if v is None: v=s.obj()
        u.reg_write(UC_ARM_REG_R0,v&0xFFFFFFFF)
    def hook_fn(s,addr,fn):
        def h(u,a,size,ud):
            v=fn([s.reg(i) for i in range(4)])
            u.reg_write(UC_ARM_REG_R0,(v or 0)&0xFFFFFFFF);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
        s.u.hook_add(UC_HOOK_CODE,h,begin=addr,end=addr)
def calls_in(img,lo,hi,stub):
    out=[]
    for a in range(lo,hi,4):
        x=u32(img,a-BASE)
        if cro6.is_bl(x):
            t=cro6.bl_to(img,BASE,a);out.append((a,stub.get(t,t),t in stub))
    return out
def lit(code,fn,reg):
    for a in range(fn,fn+0x40,4):
        x=u32(code,a-SB)
        if x&0xFFFFF000==0xE59F0000|(reg<<12): return u32(code,a+8+(x&0xFFF)-SB)
    raise KeyError
def roles(rig):
    img=rig.img;i=rig.info;code=rig.code
    o=i['native']-BASE;e=o
    n=0
    while n<2:
        if u32(img,e)==0xE8BD8FF0: n+=1
        e+=4
    cs=calls_in(img,i['native'],BASE+e,rig.stub)
    def prev(a,k=1): return u32(img,a-BASE-4*k)
    r=dict(HEAPGET=cs[0][1],GM=cs[1][1])
    r['NEW']=[t for a,t,s in cs if s and prev(a)==0xE3A00010][0]
    r['PPCTOR']=[t for a,t,s in cs if s and u32(img,a+4-BASE)==0xE1A09000][0]
    r['REG']=[t for a,t,s in cs if i['H1']<a<i['SWAP'] and s]
    r['STORE']=[t for a,t,s in cs if a>i['H2'] and s][0]
    r['MEMBER']=[t for a,t,s in cs if a>i['PARTY'] and s][0]
    r['REPLACE']=[t for a,t,s in cs if a>i['H3']+4 and s and prev(a)==0xE1A02009][0]
    r['PANIC']=[t for a,t,s in cs if s and prev(a)==0xE1A00002 and prev(a,2)==0xE1A01002][0]
    r['internal']=sorted(set(t for a,t,s in cs if not s and BASE<=t<BASE+i['code_end']))
    r['ALLSTUB']=[(a,t) for a,t,s in cs if s]
    r['PPVT']=lit(code,r['PPCTOR'],0);r['CPVT']=lit(code,i['COPYCTOR'],1)
    vt0=u32(code,r['PPVT']-SB)
    body=[];a=vt0
    while True:
        x=u32(code,a-SB)
        if cro6.is_bl(x): body.append(cro6.bl_to(code,SB,a))
        if x&0xFFFF0000==0xE8BD0000 and x&0x8000==0: r['VT0TAIL']=a+8;break
        if x&0xFFFF8000==0xE8BD8000: break
        a+=4
    r['VT0']=vt0;r['VT0HOOK']=body[1:]+([r['VT0TAIL']] if 'VT0TAIL' in r else [])
    return r
def run_case(code,crs,patched,info,mode,where,idx=5):
    rig=Rig(code,crs,patched,info);ro=roles(rig);u=rig.u
    SAVE=rig.alloc(0x40000);PARTY=rig.obj();SC=rig.obj();GMo=rig.obj();HEAP=rig.obj()
    rig.w(SC,SAVE);rig.w(SC+0x14,PARTY);rig.w(GMo+0x1c,SC);rig.w(GMo+0x18,rig.obj())
    rec={'reg':[],'evo':[],'store':[],'replace':[],'fetch':[],'member':[],'copy':[],'panic':0,'idx':set(),'ser':0}
    tmpc=rig.core(bytes(0x200))
    def mk(seed):
        p=bytearray(os.urandom(0xE8));struct.pack_into('<I',p,0,0x12345678+seed);p[6:8]=b'\0\0'
        c=rig.core(bytes(p));rig.u.mem_write(c+0xc,b'\0\0');rig.call(info['SER_ENC'],[c]);return rig.rb(rig.r(c+8),0xE8),c
    Eyou,_=mk(1);Etr,_=mk(2)
    def ser(o):
        b=rig.alloc(0x100);rig.call(info['SER'],[rig.r(o+0xc),b]);return rig.rb(b,0xE8)
    def fake(t,a,st):
        if t==ro['HEAPGET']: return HEAP
        if t==ro['GM']: return GMo
        if t==ro['NEW']: return rig.alloc(max(a[0],0x40))
        if t==ro['PANIC']: rec['panic']+=1;return 0
        if t==ro['PPCTOR']:
            o=a[0];rig.w(o,ro['PPVT']);rig.w(o+0xc,rig.core(Etr));rig.u.mem_write(rig.r(o+0xc)+0xc,b'\x01\x00');return o
        if t in ro['REG']: rec['reg'].append((t,a));return 0
        if t==info['FETCH']:
            rec['fetch'].append(a);o=rig.pkm(ro['CPVT'],Eyou);rig.u.mem_write(rig.r(o+0xc)+0xc,b'\x01\x00');rec['you']=o;return o
        if t==ro['STORE']: rec['store'].append(a);return 1
        if t==ro['MEMBER']:
            rec['member'].append(a);m=rig.pkm(ro['PPVT'],Eyou);rig.u.mem_write(rig.r(m+0xc)+0xc,b'\x01\x00');rec['m']=m;return m
        if t==info['COPYCTOR']:
            rec['copy'].append(a);o=a[0];rig.w(o,ro['CPVT']);rig.w(o+0xc,rig.core(Eyou));rig.u.mem_write(rig.r(o+0xc)+0xc,b'\x01\x00');rec['you']=o;return o
        if t==ro['REPLACE']: rec['replace'].append(a);return 0
        if t!='generic' and isinstance(t,int) and len(st)>=0 and a[0] in (5,idx,idx|0x100) and t not in (ro['HEAPGET'],): rec['idx'].add(a[0])
        return None
    rig.fake=fake
    for f in ro['internal']: rig.hook_fn(f,lambda a: rig.obj())
    for f in ro['VT0HOOK']: rig.hook_fn(f,lambda a: 0)
    def evo(a):
        sp=u.reg_read(UC_ARM_REG_SP);rec['evo'].append(a);return 0
    rig.hook_fn(info['EVO'],evo)
    P=rig.alloc(0x40);tray=0xFE if where=='party' else 3;pos=2 if where=='party' else 7
    rig.w(P+4,idx|(0x100 if mode=='self' else 0));rig.w(P+8,tray);rig.w(P+12,pos)
    try: ret=rig.call(info['native'],[0,P],2000000)
    except Exception as e: rig.err.append(str(e));ret=None
    pc=u.reg_read(UC_ARM_REG_PC)
    res=dict(ret=ret,pc_stop=pc==STOP,err=rig.err,panic=rec['panic'],nreg=len(rec['reg']),nevo=len(rec['evo']),
             fetch=[(hex(x[1]),x[2]) for x in rec['fetch']],member=[x[1] for x in rec['member']],nstore=len(rec['store']),nreplace=len(rec['replace']),
             idx_seen=sorted(rec['idx']))
    you=rec.get('you')
    sb=rec['store'][0][1] if rec['store'] else (rec['replace'][0][2] if rec['replace'] else None)
    if sb is not None and res['pc_stop']:
        rec['stored']=ser(sb);rec['evo_in']=rec['stored']
    if mode=='self':
        ok=(res['pc_stop'] and not rig.err and rec['panic']==0 and res['nreg']==0 and res['nevo']==1 and rec['evo'][0][0]==sb and rec['evo'][0][1]==you
            and rec['evo'][0][2]==SAVE+info['ZA']+info['ZB'] and (info['RA']==0 or rec['evo'][0][3]==SAVE+info['RA']+info['RB'])
            and rec['evo_in']==Eyou and rec['stored']==Eyou and Eyou!=Etr)
    else:
        ok=(res['pc_stop'] and not rig.err and rec['panic']==0 and res['nreg']==len(ro['REG']) and res['nevo']==0 and rec['stored']==Etr)
    if where=='box': ok=ok and res['nstore']==1 and rec['fetch'][0][1]==tray and rec['fetch'][0][2]==pos and SAVE<=rec['fetch'][0][0]<SAVE+0x40000
    else: ok=ok and res['nreplace']==1 and rec['member'][0][1]==pos
    ok=ok and all((v&0xFF)==v for v in rec['idx'])
    res['ok']=bool(ok)
    return res
def main(IN,games,out):
    res={}
    for g in games:
        d=os.path.join(IN,g)
        code=open(d+'/code.bin','rb').read();crs=open(d+'/static.crs','rb').read();clean=open(d+'/DllField.cro','rb').read()
        patched,info=cro6.build(clean,clean,crs,code)
        info['SER_ENC']=cro6.bl_to(code,SB,[a for a in range(info['SER'],info['SER']+0x40,4) if cro6.is_bl(u32(code,a-SB))][0])
        for mode in ('self','trader'):
            for where in ('box','party'):
                r=run_case(code,crs,patched,info,mode,where);res['%s %s %s'%(g,mode,where)]=r
                print(g,mode,where,'PASS' if r['ok'] else 'FAIL',{k:v for k,v in r.items() if k!='ok'})
        for where in ('box','party'):
            r=run_case(code,crs,clean,dict(info,H1=info['H1']),'trader',where);res['%s clean-trader %s'%(g,where)]=r
            print(g,'clean trader',where,'PASS' if r['ok'] else 'FAIL')
    json.dump(res,open(out,'w'),indent=1,default=str)
    n=sum(1 for r in res.values() if r['ok']);print('%d/%d PASS'%(n,len(res)))
    return n==len(res)
if __name__=='__main__':
    sys.exit(0 if main(sys.argv[1],sys.argv[2].split(','),sys.argv[3]) else 1)
