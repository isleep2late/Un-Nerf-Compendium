import sys,os,re,subprocess,tempfile
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from probe5 import *
rom,c=load('Black'); a=bytes(c.arm9)
L=[i for i in range(0,len(a)-3,4) if u32(a,i)==0x9D2C5680][0]
s=L-0x180
f=tempfile.NamedTemporaryFile(delete=False); f.write(a[s:L+8]); f.close()
print(subprocess.run(['arm-none-eabi-objdump','-D','-b','binary','-marm','--adjust-vma=0x%X'%(c.a9_ram+s),f.name],capture_output=True,text=True).stdout.split('<.data>:')[1])
