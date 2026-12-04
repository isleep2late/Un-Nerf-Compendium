import os, sys, subprocess, tempfile
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'probe4.py')).read().split('for g,p')[0])
g, reg, start, n = sys.argv[1], sys.argv[2], int(sys.argv[3],16), int(sys.argv[4],16)
d = bytearray(open(os.path.join(PG,BASES[g]) if g in BASES else g,'rb').read())
m = C6.load(d, reg); B = bytes(m['data']); r = m['ram']
f = tempfile.NamedTemporaryFile(delete=False); f.write(B[start-r:start-r+n]); f.close()
print(subprocess.run(['arm-none-eabi-objdump','-D','-b','binary','-marm','-Mforce-thumb','--adjust-vma=0x%X'%start,f.name],capture_output=True,text=True).stdout.split('<.data>:')[1])
