import sys,struct
from unicorn import *
from unicorn.arm_const import *
from build7 import build
from games7 import G
B=0x100000
def run(code,g,start,regs,stack,stopat,mons_sp,ver):
    mu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    mu.mem_map(B,(len(code)+0xFFFF)&~0xFFFF);mu.mem_write(B,code)
    mu.mem_map(0x10000000,0x10000)
    sp=0x1000F000;mu.mem_write(sp,stack)
    log=[]
    stubs={g['tail']:'tail',g['getv']:'getv',g['mons']:'mons',g['setv']:'setv'}
    if 'form' in g: stubs[g['form']]='form'
    def hk(uc,addr,size,_):
        if addr in stubs:
            n=stubs[addr];r0=uc.reg_read(UC_ARM_REG_R0);r1=uc.reg_read(UC_ARM_REG_R1)
            log.append((n,r0,r1))
            if n=='mons': uc.reg_write(UC_ARM_REG_R0,mons_sp&0x7ff)
            if n=='form': uc.reg_write(UC_ARM_REG_R0,mons_sp>>11)
            if n=='getv': uc.reg_write(UC_ARM_REG_R0,ver)
            if n=='tail': uc.reg_write(UC_ARM_REG_R0,0x77)
            for r in (UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R12): uc.reg_write(r,0xDEAD)
            uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
        if addr==stopat: uc.emu_stop()
    mu.hook_add(UC_HOOK_CODE,hk)
    for r,v in regs.items(): mu.reg_write(r,v)
    mu.reg_write(UC_ARM_REG_SP,sp)
    mu.emu_start(start,0,count=500)
    return log,mu
def test(key,code):
    g=G[key];p,s,n=build(code,g);bad=0;cnt=0
    RET=0x200000
    extra=[25,19,734]+([(x&0x7ff)|((1-(x>>11))<<11) for x in g['species'] if x>>11 or x==550] if 'form' in g else [])
    for sp_ in [0]+g['species']+extra:
        ins=(sp_ in g['species']) if 'form' in g else ((sp_&0x7ff) in g['species'])
        regs={UC_ARM_REG_R0:0x10001000,UC_ARM_REG_LR:RET,UC_ARM_REG_R4:4,UC_ARM_REG_R8:0x10002000}
        log,mu=run(p,g,g['hookA'],regs,b'\0'*64,RET,sp_,g['own'])
        want=[('tail',0x10001000,0xDEAD)][:0]
        sets=[l for l in log if l[0]=='setv'];ok=log[0][0]=='tail' and (sets==[('setv',0x10001000,g['other'])] if ins else sets==[]) and mu.reg_read(UC_ARM_REG_PC)==RET and mu.reg_read(UC_ARM_REG_R4)==4 and mu.reg_read(UC_ARM_REG_SP)==0x1000F000
        cnt+=1;bad+=not ok
        stk=b'\xEE'*8+struct.pack('<8I',14,15,16,17,0x10002000,19,20,RET)
        log,mu=run(p,g,g['hookB'],{UC_ARM_REG_R8:0x10002000},stk,RET,sp_,g['own'])
        sets=[l for l in log if l[0]=='setv'];ok=(sets==[('setv',0x10002000,g['other'])] if ins else sets==[]) and mu.reg_read(UC_ARM_REG_PC)==RET and mu.reg_read(UC_ARM_REG_SP)==0x1000F000+40 and mu.reg_read(UC_ARM_REG_R4)==14 and mu.reg_read(UC_ARM_REG_R10)==20
        cnt+=1;bad+=not ok
        for k in g['keep']:
            for ver in (g['own'],g['other'],0):
                log,mu=run(p,g,k,{UC_ARM_REG_R0:0x10003000,UC_ARM_REG_R1:g['own'],UC_ARM_REG_R4:0x10003000},b'\0'*64,k+4,sp_,ver)
                sets=[l for l in log if l[0]=='setv']
                keepit=ins and ver==g['other']
                ok=(sets==[] if keepit else sets==[('setv',0x10003000,g['own'])]) and mu.reg_read(UC_ARM_REG_PC)==k+4 and mu.reg_read(UC_ARM_REG_SP)==0x1000F000
                cnt+=1;bad+=not ok
                if not ok: print('bad keep',hex(k),sp_,ver,log)
    return cnt,bad,s,n
if __name__=='__main__':
    import sys
    for a in sys.argv[1:]:
        k,v,path=a.split(':');key=(k,v)
        c,b,s,n=test(key,open(path,'rb').read());print(key,'cases',c,'bad',b,'cave bytes',n,{k:hex(v) for k,v in s.items() if k in('caveA','caveB','keep','mark')})
