import sys,struct
from unicorn import *
from unicorn.arm_const import *
from build6 import build
from games6 import G
B=0x100000
def run(code,g,start,regs,stopat,mons):
    mu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    mu.mem_map(B,(len(code)+0xFFFF)&~0xFFFF);mu.mem_write(B,code)
    mu.mem_map(0x10000000,0x10000)
    log=[];stubs={g['mons']:'mons',g['setv']:'setv'}
    def hk(uc,addr,size,_):
        if addr in stubs:
            n=stubs[addr];log.append((n,uc.reg_read(UC_ARM_REG_R0),uc.reg_read(UC_ARM_REG_R1)))
            if n=='mons': uc.reg_write(UC_ARM_REG_R0,mons)
            for r in (UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R12): uc.reg_write(r,0xDEAD)
            uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
        if addr==stopat: uc.emu_stop()
    mu.hook_add(UC_HOOK_CODE,hk)
    for r,v in regs.items(): mu.reg_write(r,v)
    mu.reg_write(UC_ARM_REG_SP,0x1000F000)
    mu.emu_start(start,0,count=300)
    return log,mu
def test(key,code):
    g=G[key];p,s,n=build(code,g);bad=cnt=0
    for sp in [0,1,25,150,721]+g['species']:
        ins=sp in g['species']
        for k in g['sites']:
            log,mu=run(p,g,k-12,{UC_ARM_REG_R4:0x10003000,UC_ARM_REG_R7:0x10003000,UC_ARM_REG_R5:5,UC_ARM_REG_R6:6},k+4,sp)
            sets=[l for l in log if l[0]=='setv']
            ok=sets==[('setv',0x10003000,g['other'] if ins else g['own'])] and mu.reg_read(UC_ARM_REG_PC)==k+4 and mu.reg_read(UC_ARM_REG_SP)==0x1000F000 and mu.reg_read(UC_ARM_REG_R4)==0x10003000 and mu.reg_read(UC_ARM_REG_R5)==5 and mu.reg_read(UC_ARM_REG_R6)==6
            cnt+=1;bad+=not ok
            if not ok: print('bad',key,hex(k),sp,log)
    return cnt,bad,s,n
if __name__=='__main__':
    for a in sys.argv[1:]:
        k,v,path=a.split(':')
        c,b,s,n=test((k,v),open(path,'rb').read());print((k,v),'cases',c,'bad',b,'cave bytes',n,hex(s['force']))
