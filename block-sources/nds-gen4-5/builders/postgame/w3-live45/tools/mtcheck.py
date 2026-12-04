import os, sys
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'probe4.py')).read().split('for g,p')[0])
for g,p in BASES.items():
    d = bytearray(open(os.path.join(PG,p),'rb').read())
    a=C6.load(d,'arm9'); A=bytes(a['data']); ram=a['ram']
    L=[i for i in range(0,len(A)-3,4) if u32(A,i)==0x9D2C5680][0]
    s=L-0x10C
    print(g,'%08X'%(ram+s),A[s:s+24].hex(), 'end', A[L-4:L+12].hex())
