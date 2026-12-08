import struct,os
from real7 import call,pk,T
from build7 import build
from games7 import G
from crypt67 import *
tot=bad=0
for key,path in [(('M','1.0'),'../M/code.bin'),(('S','1.0'),'../S/code.bin'),(('M','1.2'),'../M12/code.bin'),(('S','1.2'),'../S12/code.bin')]:
    g=G[key];code,s,n=build(open(path,'rb').read(),g)
    for sp,fo,lv,loc in [(546,0,9,40),(548,0,9,40),(776,0,27,138),(780,0,45,146),(37,1,28,114),(27,1,28,114),(731,0,10,40),(19,1,3,6)]:
        f=f'{T}/in.pk7';pk('make',sp,fo,g['own'],lv,loc,f);raw=open(f,'rb').read()
        mem=shuffle(raw,inv(sv(raw)))
        enc,_=call(code,s['mark'],mem)
        open(f'{T}/o.pk7','wb').write(enc);r=pk('read',f'{T}/o.pk7')
        plain=shuffle(xor(enc),sv(raw))
        ins=sp in g['species'];exp=g['other'] if ins else g['own']
        ver=plain[0xDF];same=plain[8:0xDF]==raw[8:0xDF] and plain[0xE0:]==raw[0xE0:]
        dec=shuffle(xor(enc),inv(sv(raw))) if False else xor(enc)
        enc2,_=call(code,s['keep'],xor(enc),g['own'])
        open(f'{T}/o2.pk7','wb').write(enc2);r2=pk('read',f'{T}/o2.pk7')
        v2=shuffle(xor(enc2),sv(raw))[0xDF]
        ok=same and ver==exp and v2==exp and 'checksum ok' in r and 'checksum ok' in r2
        legal_ok=('LEGAL' in r.split('checksum')[1] and 'ILLEGAL' not in r) if ins else True
        tot+=1;bad+=not ok
        print(key,sp,fo,'exclusive' if ins else 'native','| wild hook ->',ver,'| capture setter keep ->',v2,'| PKHeX after hook:',r.split('\n')[0],'|',r2.split('\n')[0].split('checksum')[1],'OK' if ok else 'BAD')
print('cases',tot,'bad',bad)
