import sys,os,struct,random,json
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_CODE,UC_HOOK_BLOCK,UcError
from unicorn.arm_const import *
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
import selftrade7 as T
B=0x100000
HEAP=0x30000000;STK=0x3F000000;END=0x3F800000
class Rig:
    def __init__(s,code,r):
        s.code=code;s.r=r
        u=Uc(UC_ARCH_ARM,UC_MODE_ARM);s.u=u
        top=(B+len(code)+0x400000+0xFFF)&~0xFFF
        u.mem_map(B,top-B);u.mem_write(B,code)
        u.mem_map(HEAP,0x1000000);u.mem_map(STK-0x100000,0x100000);u.mem_map(END&~0xFFF,0x1000)
        u.mem_write(END,struct.pack('<I',0xE1200070))
        s.hp=HEAP;s.stubs={};s.log=[];s.tr=[]
        u.hook_add(UC_HOOK_BLOCK,lambda u,a,z,x:s.tr.append(a))
        u.hook_add(UC_HOOK_CODE,s.hook)
    def alloc(s,n,data=None):
        a=s.hp;s.hp+=(n+0xF)&~0xF
        if data: s.u.mem_write(a,data)
        return a
    def w(s,a,v): s.u.mem_write(a,struct.pack('<I',v&0xFFFFFFFF))
    def rd(s,a): return struct.unpack('<I',bytes(s.u.mem_read(a,4)))[0]
    def stub(s,addr,fn): s.stubs[addr]=fn
    def hook(s,u,addr,size,ud):
        if addr==END: u.emu_stop();return
        f=s.stubs.get(addr)
        if f is None: return
        regs=[u.reg_read(x) for x in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)]
        res=f(regs)
        s.log.append((addr,regs))
        if res=='stop': u.emu_stop();return
        if res is not None: u.reg_write(UC_ARM_REG_R0,res&0xFFFFFFFF)
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    def call(s,fn,*args):
        u=s.u;sp=STK-0x1000
        for k,a in enumerate(args[:4]): u.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][k],a)
        u.reg_write(UC_ARM_REG_SP,sp);u.reg_write(UC_ARM_REG_LR,END)
        u.emu_start(fn,END,count=2000000)
        return u.reg_read(UC_ARM_REG_R0)
    def pp(s):
        acc=s.alloc(0x80);box=s.alloc(0xE8);party=s.alloc(0x1C)
        s.w(acc+4,party);s.w(acc+8,box)
        o=s.alloc(0x20);s.w(o,s.r['PPVT']);s.w(o+0xC,acc)
        return o
    def core(s,o):
        acc=s.rd(o+0xC)
        return bytes(s.u.mem_read(s.rd(acc+8),0xE8))+bytes(s.u.mem_read(s.rd(acc+4),0x1C))
    def load(s,o,raw):
        buf=s.alloc(0x104,raw);s.call(s.r['DESER'],s.rd(o+0xC),buf)
def mon(seed):
    R=random.Random(seed);b=bytearray(R.randbytes(0x104));return bytes(b)
def run_game(label,clean,patched):
    r=T.resolve(clean);d=patched
    r['PPVT']=T.vtable(d,'N3pml8pokepara12PokemonParamE')
    cp=r['COPYFROM'];r['DESER']=T.bl_target(d,cp+0x24)
    assert T.w32(d,r['hookC'])==T.bl(r['hookC'],T.bl_target(d,r['hookC'])) and T.bl_target(d,r['hookC'])!=r['hookC']
    caveC=T.bl_target(d,r['hookC']);caveA=T.bl_target(d,r['hookA'])
    upd=r['update']
    vt0=T.w32(d,r['PPVT']);bls=[T.bl_target(d,x) for x in range(vt0,vt0+0x40,4) if (T.w32(d,x)>>24)&0xF==0xB];RECALC=bls[3:5]
    hg=[x for x in range(r['hookC'],r['hookC']+0x100,4) if T.w32(d,x)==0xE3A0000B];HEAPGET=T.bl_target(d,hg[0]+4)
    m1=[x for x in range(r['hookC'],r['hookC']+0x100,4) if T.w32(d,x)==0xE3A01004];commit=[[y for y in range(m1[0],m1[0]+0x40,4) if (T.w32(d,y)>>24)&0xF==0xB][0]] if len(m1)==1 else []
    assert len(commit)==1;COMMIT=T.bl_target(d,commit[0])
    out=[];bad=0
    def case(name,ok,detail=''):
        nonlocal bad
        out.append('%s %s %s %s'%(label,'PASS' if ok else 'FAIL',name,detail));bad+=0 if ok else 1
    for flag,tray,pos,expect_tray in ((0x81,0xFF,2,0x1FF),(0x01,0xFF,2,0xFF),(0x83,4,7,0x104),(0x03,4,7,4)):
        R=Rig(d,r);P=R.alloc(0x10);R.w(P,12);R.w(P+4,tray);R.w(P+8,pos);R.w(P+12,flag)
        u=R.u;u.reg_write(UC_ARM_REG_R4,P);u.reg_write(UC_ARM_REG_R0,P+4);u.reg_write(UC_ARM_REG_SP,STK-0x1000);u.reg_write(UC_ARM_REG_LR,0)
        u.emu_start(r['hookA'],r['hookA']+4,count=100)
        case('caveA flag=%#x'%flag,u.reg_read(UC_ARM_REG_R4)==(flag&0x7F) and R.rd(P+4)==expect_tray and R.rd(P+8)==pos and u.reg_read(UC_ARM_REG_R0)==P+4 and u.reg_read(UC_ARM_REG_SP)==STK-0x1000,
             'r4=%d tray=%#x'%(u.reg_read(UC_ARM_REG_R4),R.rd(P+4)))
    for kind in ('self-party','self-box','npc-party','npc-box'):
        R=Rig(d,r)
        for x in RECALC: R.stub(x,lambda a:0)
        gm=R.alloc(0x40);g24=R.alloc(0x40);sav=R.alloc(0x10000+0x3F10+0x1b3*16*32);party=R.alloc(0x20);heap=R.alloc(0x40)
        R.w(gm+0x24,g24);R.w(g24+4,sav);R.w(g24+0xC,party)
        mons=[]
        for k in range(6):
            o=R.pp();R.load(o,mon(100+k));R.w(party+4*k,o);mons.append(o)
        tray,pos=(0xFF,2) if 'party' in kind else (4,7)
        slot=sav+0x3C00+0x30C+tray*0x1b3*16+pos*0xE8+4 if tray!=0xFF else None
        if slot: R.u.mem_write(slot,mon(900)[:0xE8])
        ev=R.alloc(0x150);send=ev+0x1C;recv=ev+r['RECV']
        for o in (send,recv):
            acc=R.alloc(0x80);R.w(acc+4,R.alloc(0x1C));R.w(acc+8,R.alloc(0xE8));R.w(o,r['PPVT']);R.w(o+0xC,acc)
        R.load(recv,mon(555))
        npc=R.core(recv)
        R.w(ev+8,0);R.w(ev+r['TRAY'],tray|(0x100 if 'self' in kind else 0));R.w(ev+r['POS'],pos)
        R.stub(r['GM'],lambda a:gm);R.stub(HEAPGET,lambda a:heap)
        got={}
        def cm(a):
            got['args']=a;got['recv']=R.core(recv);got['send']=R.core(send);got['tray']=R.rd(ev+r['TRAY']);return 'stop'
        R.stub(COMMIT,cm)
        u=R.u;u.reg_write(UC_ARM_REG_R0,ev);u.reg_write(UC_ARM_REG_R1,R.alloc(0x40));u.reg_write(UC_ARM_REG_SP,STK-0x1000);u.reg_write(UC_ARM_REG_LR,END)
        try:
            u.emu_start(upd,END,count=3000000)
        except UcError as e:
            case(kind,False,'emu error %s at %#x lr %#x trace %s'%(e,u.reg_read(UC_ARM_REG_PC),u.reg_read(UC_ARM_REG_LR),[hex(x) for x in R.tr[-12:]]));continue
        if 'args' not in got: case(kind,False,'commit not reached');continue
        src=R.core(mons[2]) if tray==0xFF else None
        if kind=='self-party':
            ok=got['recv']==src and got['send'][:0xE8]==src[:0xE8] and got['recv']!=npc and got['tray']==0xFF
        elif kind=='self-box':
            ok=got['send'][:0xE8]==got['recv'][:0xE8] and got['tray']==4 and got['recv'][:0xE8]!=npc[:0xE8]
        elif kind=='npc-party':
            ok=got['send'][:0xE8]==src[:0xE8] and got['recv']==npc and got['tray']==0xFF
        else:
            ok=got['recv']==npc and got['tray']==4 and got['send'][:0xE8]!=npc[:0xE8]
        case(kind,ok,'commit r0..r3=%s recv==send:%s/%s recv==npc:%s send==src:%s/%s'%([hex(x) for x in got['args']],got['recv'][:0xE8]==got['send'][:0xE8],got['recv']==got['send'],got['recv']==npc,src and got['send'][:0xE8]==src[:0xE8],src and got['send']==src))
    return out,bad
if __name__=='__main__':
    tot=0;lines=[]
    for label,c,p in [a.split(',') for a in sys.argv[1:]]:
        o,b=run_game(label,open(c,'rb').read(),open(p,'rb').read());lines+=o;tot+=b
    print('\n'.join(lines));print('bad',tot);sys.exit(1 if tot else 0)
