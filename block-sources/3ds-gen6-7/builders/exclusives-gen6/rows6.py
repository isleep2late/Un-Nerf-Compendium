import sys,json;sys.path.insert(0,'/home/gyarados/AI/is2l-cloud/results-logs/v105/takeall-gen67b/wt/block-sources/3ds-gen6-7/builders/exclusives-gen6')
import enc6
V={'X':24,'Y':25,'AS':26,'OR':27}
for a,b,p,k in [('X','Y','a/0/1/2','xy'),('Y','X','a/0/1/2','xy'),('OR','AS','a/0/1/3','oras'),('AS','OR','a/0/1/3','oras')]:
    lay=enc6.XY if k=='xy' else enc6.ORAS
    _,_,A=enc6.load(a+'/'+p,k);_,_,B=enc6.load(b+'/'+p,k)
    ex,new,pl,un=enc6.merge(A,B,lay)
    rows=[[sp,fo,V[b],lo,hi,V[a]] for sp,fo,lo,hi in sorted({(p[3],p[4],p[5],p[6]) for p in pl})]
    json.dump(rows,open('rows-%s.json'%a,'w'));json.dump(dict(ex=ex,placed=pl,left=un),open('merge-%s.json'%a,'w'))
    print(a,rows)
