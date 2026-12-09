import sys,struct,subprocess,os
from unicorn import *
from unicorn.arm_const import *
from build7 import build
from games7 import G
B=0x100000
PK='/home/gyarados/AI/is2l-cloud/results-logs/v105/takeall-gen67/pk7check/bin/pk7check.dll'
DN=os.path.expanduser('~/.dotnet/dotnet')
T=os.environ.get('TMPDIR','/tmp')
def call(code,fn,buf,r1=0):
    mu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    sz=(len(code)+0xFFFF)&~0xFFFF
    mu.mem_map(B,sz);mu.mem_write(B,code)
    mu.mem_map(0x10000000,0x100000)
    C,A,BUF=0x10001000,0x10002000,0x10003000
    mu.mem_write(C+0xc,struct.pack('<I',A));mu.mem_write(A,struct.pack('<III',0,0,BUF)+b'\0\0\0\0');mu.mem_write(BUF,buf)
    RET=0x10080000
    mu.reg_write(UC_ARM_REG_SP,0x10070000);mu.reg_write(UC_ARM_REG_LR,RET);mu.reg_write(UC_ARM_REG_R0,C);mu.reg_write(UC_ARM_REG_R1,r1)
    mu.emu_start(fn,RET,count=200000)
    return bytes(mu.mem_read(BUF,0xE8)),mu.reg_read(UC_ARM_REG_R0)
def pk(*a):
    return subprocess.check_output([DN,PK]+[str(x) for x in a]).decode().strip()
def decode(code,s,buf):
    out,_=call(code,s['keep']-0,buf,0)
    return out
if __name__=='__main__':
    for key,path,cases in [(('M','1.0'),'../M/code.bin',[(546,0,9,40),(776,0,27,138),(731,0,10,40)]),(('S','1.0'),'../S/code.bin',[(548,0,9,40),(780,0,45,146),(731,0,10,40)]),(('M','1.2'),'../M12/code.bin',[(766,0,18,90)]),(('S','1.2'),'../S12/code.bin',[(765,0,18,90)])]:
        g=G[key];code,s,n=build(open(path,'rb').read(),g)
        for sp,fo,lv,loc in cases:
            f=f'{T}/in.pk7';print(key,pk('make',sp,fo,g['own'],lv,loc,f))
            raw=open(f,'rb').read()
            enc,_=call(code,s['mark'],raw)
            open(f'{T}/out.pk7','wb').write(enc);print('  after mark (real GetMonsNo/SetCassetteVersion/encode):',pk('read',f'{T}/out.pk7'))
            enc2,_=call(code,s['keep'],enc,g['own'])
            open(f'{T}/out2.pk7','wb').write(enc2);print('  after capture setter keep(own):',pk('read',f'{T}/out2.pk7'))
