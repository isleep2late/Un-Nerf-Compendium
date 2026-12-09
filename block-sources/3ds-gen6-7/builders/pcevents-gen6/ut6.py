import sys,os,struct,json
H=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,H)
import build6,cro6
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_CODE
from unicorn.arm_const import *
TRAP=0x0E000000;GD=0x20000000;SAVE=0x20100000;STK=0x30000000;BLK=SAVE+0x1A420
def run(game,ind,tree,tsv):
    P,R,X=build6.build(game,ind,tree,tsv,2)
    rows=X['rows'];n=len(rows);A=X['A'];rc=X['rc']
    c,img,un=cro6.load(X['cro'],X['crs'])
    res=dict(game=game,cards=n,cases=0,bad=[])
    state=dict(rand=0)
    def mk():
        u=Uc(UC_ARCH_ARM,UC_MODE_ARM)
        u.mem_map(0x100000,(len(X['code'])+0xFFF)&~0xFFF);u.mem_write(0x100000,X['code'])
        u.mem_map(cro6.BASE,(len(img)+0xFFF)&~0xFFF);u.mem_write(cro6.BASE,img)
        u.mem_map(TRAP,0x1000);u.mem_map(GD,0x1000);u.mem_map(SAVE,0x40000);u.mem_map(STK,0x10000)
        u.mem_write(GD,struct.pack('<I',SAVE))
        def hook(u,addr,size,ud):
            if addr==A['RAND']:
                u.reg_write(UC_ARM_REG_R0,state['rand']&0xFFFFFFFF);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
        u.hook_add(UC_HOOK_CODE,hook,begin=A['RAND'],end=A['RAND'])
        return u
    def call(u,f,*args):
        for i,a in enumerate(args): u.reg_write(UC_ARM_REG_R0+i,a)
        u.reg_write(UC_ARM_REG_SP,STK+0xF000);u.reg_write(UC_ARM_REG_LR,TRAP)
        u.emu_start(f,TRAP,count=2000000)
        return u.reg_read(UC_ARM_REG_R0)
    def card(u,i): return bytes(u.mem_read(BLK+0x104+i*0x108,0x108))
    def flags(u): return bytes(u.mem_read(BLK+4,0x100))
    def count(u): return call(u,A['COUNT'],BLK)
    FP=rc['findpending']
    code=X['code']
    s=struct.pack('<5I',0xE3510018,0x212FFF1E,0xE0811281,0xE92D4010,0xE0804181);i=code.find(s);assert i>=0 and code.find(s,i+1)<0;MARK=0x100000+i
    def check(name,ok):
        res['cases']+=1
        if not ok: res['bad'].append(name)
    u=mk();seen=[];state['rand']=0x12345678
    for k in range(n):
        state['rand']=(state['rand']*1103515245+12345)&0xFFFFFFFF
        idx=call(u,FP,GD)
        if idx>=24: check('inject %d returned %x'%(k,idx),False);break
        cd=card(u,idx);hit=[j for j,r in enumerate(rows) if r['raw']==cd]
        if len(hit)<1: check('card %d not from table'%k,False);break
        j=[h for h in hit if h not in seen][0] if [h for h in hit if h not in seen] else None
        if j is None: check('card %d repeated'%k,False);break
        seen.append(j);f=flags(u);b=rows[j]['flag']
        if not f[b>>3]>>(b&7)&1: check('flag %d'%k,False);break
        idx2=call(u,FP,GD)
        if idx2!=idx or card(u,idx)!=cd: check('pending not stable %d'%k,False);break
        call(u,MARK,BLK,idx)
        if not card(u,idx)[0x52]&2: check('mark %d'%k,False);break
    check('all %d delivered once'%n,len(seen)==n and len(set(seen))==n)
    f=flags(u);check('flag count',sum(bin(x).count('1') for x in f)==n)
    before=bytes(u.mem_read(BLK,0x1A90))
    state['rand']=7
    try:
        r=call(u,A['COUNT'],BLK);r2=call(u,0x100000+int(R['cave'],16)-0x100000,BLK)
        check('exhausted: no change',bytes(u.mem_read(BLK,0x1A90))==before and r2==r==24)
    except Exception as e: check('exhausted run %s'%e,False)
    check('album full keeps 24, slot 23 reused',count(u)==24)
    u=mk();state['rand']=5
    r=call(u,int(R['cave'],16),BLK);check('empty album: one card in slot 0',r==1 and card(u,0)==rows[5]['raw'] and not any(card(u,1)))
    snap=bytes(u.mem_read(BLK,0x1A90));state['rand']=9
    r=call(u,int(R['cave'],16),BLK);check('pending: untouched',r==1 and bytes(u.mem_read(BLK,0x1A90))==snap)
    u=mk();fl=bytearray(0x100)
    for r_ in rows: fl[r_['flag']>>3]|=1<<(r_['flag']&7)
    b=rows[5]['flag'];fl[b>>3]&=~(1<<(b&7));u.mem_write(BLK+4,bytes(fl));state['rand']=300
    r=call(u,int(R['cave'],16),BLK);check('one left: found by wrap',r==1 and card(u,0)==rows[5]['raw'])
    u=mk();state['rand']=0xFFFFFFFF
    r=call(u,int(R['cave'],16),BLK);e=0xFFFFFFFF%n;check('rand max',r==1 and card(u,0)==rows[e]['raw'])
    for r_ in rows:
        d=r_['raw'];dt=struct.unpack_from('<I',d,0x4C)[0]
        if not (d[0x51] in (0,1) and not d[0x52]&2 and build6.cards6.valid_date(dt) and struct.unpack_from('<H',d,2)[0]):
            check('row %d shape'%r_['index'],False)
    check('rows shape',True)
    return res
if __name__=='__main__':
    ind=sys.argv[1];out=[]
    for g in ('OR','AS'):
        r=run(g,ind,os.path.join(build6.REPO,'gen6_oras','azahar-mods',build6.TID[g],'all') if len(sys.argv)<3 else os.path.join(sys.argv[2],build6.TID[g],'all'),os.path.join(H,'dates-oras.tsv'))
        print(g,r['cards'],'cases',r['cases'],'bad',r['bad']);out.append(r)
    sys.exit(1 if any(r['bad'] for r in out) else 0)
