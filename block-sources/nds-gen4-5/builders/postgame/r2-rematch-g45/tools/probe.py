import os, sys, struct, subprocess, tempfile
HERE=os.path.dirname(os.path.abspath(__file__)); PG=os.path.join(HERE,'..','..')
sys.path.insert(0, os.path.join(PG,'blocks7-gen4','tools')); sys.path.insert(0, os.path.join(PG,'caps-gen4'))
import caps_gen4 as C6
u32=lambda b,o: struct.unpack_from('<I',b,o)[0]
u16=lambda b,o: struct.unpack_from('<H',b,o)[0]
def bl_target(B,p,ram):
    h1,h2=u16(B,p),u16(B,p+2)
    if h1>>11!=0x1E or (h2>>11) not in (0x1F,0x1D): return None
    off=((h1&0x7FF)<<12)|((h2&0x7FF)<<1)
    if off&0x400000: off-=0x800000
    t=ram+p+4+off
    if (h2>>11)==0x1D: t&=~3
    return t
def dis(B,ram,start,n):
    f=tempfile.NamedTemporaryFile(delete=False); f.write(bytes(B[start-ram:start-ram+n])); f.close()
    return subprocess.run(['arm-none-eabi-objdump','-D','-b','binary','-marm','-Mforce-thumb','--adjust-vma=0x%X'%start,f.name],capture_output=True,text=True).stdout.split('<.data>:')[1]
def load(path):
    d=bytearray(open(path,'rb').read()); a=C6.load(d,'arm9'); return d,bytes(a['data']),a['ram']
def callers(A,ram,t):
    return [ram+p for p in range(0,len(A)-3,2) if bl_target(A,p,ram)==t]
