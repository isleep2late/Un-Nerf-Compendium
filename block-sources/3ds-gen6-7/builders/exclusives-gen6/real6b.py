import sys,re,json
from real6 import call,pk,T
from build6 import build
from games6 import G
from crypt67 import *
tot=bad=0
for a in sys.argv[1:]:
    k,v,path,rows,legal=a.split(':');g=G[(k,v)];code,s,n=build(open(path,'rb').read(),g)
    locs=[list(map(int,m.group(1).split(','))) for m in re.finditer(r'legal locations \[([0-9,]+)\]',open(legal).read())]
    for row,L in zip(json.load(open(rows)),locs):
        sp,fo,ver,lo,hi,own=row
        f=f'{T}/in.pk6';pk('make',sp,fo,own,lo,L[0],f);raw=open(f,'rb').read();r0=pk('read',f)
        enc=call(code,s['force'],shuffle(raw,inv(sv(raw))),own)
        open(f'{T}/o.pk6','wb').write(enc);r=pk('read',f'{T}/o.pk6')
        ok='ILLEGAL' in r0.split('\n')[0] and ' LEGAL' in r.split('\n')[0] and 'checksum ok' in r
        tot+=1;bad+=not ok
        print(k,v,sp,'lv',lo,'met',L[0],'| made as own:',r0.split('\n')[0].split('checksum')[1].strip(),'| after game code:',r.split('\n')[0],'OK' if ok else 'BAD')
print('cases',tot,'bad',bad)
