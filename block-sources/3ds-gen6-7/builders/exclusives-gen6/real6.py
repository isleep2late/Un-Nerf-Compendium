import sys,struct,subprocess,os
from unicorn import *
from unicorn.arm_const import *
from build6 import build
from games6 import G
from crypt67 import *
B=0x100000
PK=os.environ.get('PK6CHECK','/home/gyarados/AI/is2l-cloud/results-logs/v105/takeall-gen67b/pk6check/bin/pk6check.dll')
DN=os.path.expanduser('~/.dotnet/dotnet')
T=os.environ.get('TMPDIR','/tmp')
def pk(*a): return subprocess.check_output([DN,PK]+[str(x) for x in a]).decode().strip()
def call(code,fn,buf,r1):
    mu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    mu.mem_map(B,(len(code)+0xFFFF)&~0xFFFF);mu.mem_write(B,code)
    mu.mem_map(0x10000000,0x100000)
    C,A,BUF=0x10001000,0x10002000,0x10003000
    mu.mem_write(C+0xc,struct.pack('<I',A));mu.mem_write(A,struct.pack('<III',0,0,BUF)+b'\0\0\0\0');mu.mem_write(BUF,buf)
    RET=0x10080000
    mu.reg_write(UC_ARM_REG_SP,0x10070000);mu.reg_write(UC_ARM_REG_LR,RET);mu.reg_write(UC_ARM_REG_R0,C);mu.reg_write(UC_ARM_REG_R1,r1)
    mu.emu_start(fn,RET,count=200000)
    return bytes(mu.mem_read(BUF,0xE8))
if __name__=="__main__":
    tot=bad=0
    for a in sys.argv[1:]:
        k,v,path,loc=a.split(':');g=G[(k,v)];code,s,n=build(open(path,'rb').read(),g)
        for sp in list(g['species'])+[25,150,1]:
            f=f'{T}/in.pk6';made=pk('make',sp,0,g['own'],20,int(loc),f);raw=open(f,'rb').read()
            mem=shuffle(raw,inv(sv(raw)))
            enc=call(code,s['force'],mem,g['own'])
            plain=shuffle(xor(enc),sv(raw))
            ins=sp in g['species'];exp=g['other'] if ins else g['own']
            same=plain[8:0xDF]==raw[8:0xDF] and plain[0xE0:]==raw[0xE0:]
            open(f'{T}/o.pk6','wb').write(enc);r=pk('read',f'{T}/o.pk6')
            ok=same and plain[0xDF]==exp and 'checksum ok' in r
            tot+=1;bad+=not ok
            print(k,v,sp,'exclusive' if ins else 'native','| in:',made,'| capture setter ->',plain[0xDF],'|',r.split('\n')[0],'OK' if ok else 'BAD')
    print('cases',tot,'bad',bad)
