import os,sys
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cards6
H=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out=sys.argv[1]
os.makedirs(out,exist_ok=True)
for g in ('OR','AS'):
    R=cards6.select(g,tsv=os.path.join(H,'dates-oras.tsv'))
    open(os.path.join(out,g+'.bin'),'wb').write(b''.join(r['raw'] for r in R))
    print(g,len(R))
