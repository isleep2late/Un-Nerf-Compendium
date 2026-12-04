import sys
sys.path.insert(0, __file__.rsplit('/',1)[0])
from fn import show
import re
img=sys.argv[1]
for x in sys.argv[2:]:
    a=int(x,16); s,e,out=show(a)
    print(f"### call {x} fn {s:x} ({(e-s)//4} ins)")
    for k,l in enumerate(out):
        ad=int(l.split(':')[0],16)
        if abs(ad-a)<=4*int(__import__('os').environ.get('W','14')) or re.search(r'#0x6[45]\b|#0xff\b|#0x63\b', l):
            print(l)
