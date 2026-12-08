import sys
from real7 import call,pk,T
from build7 import build
from games7 import G
from crypt67 import *
tot=bad=0
for a in sys.argv[1:]:
    k,v,path=a.split(':');g=G[(k,v)];code,s,n=build(open(path,'rb').read(),g)
    form='form' in g
    keys=list(g['species'])+[731,19|1<<11,(550|2048) if 550 in g['species'] else 550] if form else list(g['species'])+[731,19|1<<11]
    for x in keys:
        sp,fo=x&0x7ff,x>>11
        f=f'{T}/in.pk7';pk('make',sp,fo,g['own'],20,0,f);raw=open(f,'rb').read()
        mem=shuffle(raw,inv(sv(raw)))
        enc,_=call(code,s['mark'],mem)
        plain=shuffle(xor(enc),sv(raw))
        ins=(x in g['species']) if form else (sp in g['species'])
        exp=g['other'] if ins else g['own']
        same=plain[8:0xDF]==raw[8:0xDF] and plain[0xE0:]==raw[0xE0:]
        open(f'{T}/o.pk7','wb').write(enc);r=pk('read',f'{T}/o.pk7')
        enc2,_=call(code,s['keep'],xor(enc),g['own'])
        open(f'{T}/o2.pk7','wb').write(enc2);r2=pk('read',f'{T}/o2.pk7')
        v2=shuffle(xor(enc2),sv(raw))[0xDF]
        ok=same and plain[0xDF]==exp and v2==exp and 'checksum ok' in r and 'checksum ok' in r2
        tot+=1;bad+=not ok
        print(k,v,sp,fo,'exclusive' if ins else 'native','| wild hook ->',plain[0xDF],'| capture setter ->',v2,'|',r.split('checksum')[0].strip(),'checksum ok' in r,'OK' if ok else 'BAD')
print('cases',tot,'bad',bad)
