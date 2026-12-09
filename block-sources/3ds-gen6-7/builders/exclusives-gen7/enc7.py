from garc import *
import struct,os,pickle
def load(path):
    c=path.replace('/','_')+'.ea.pkl'
    if os.path.exists(c): return None,pickle.load(open(c,'rb'))
    g=read(open(path,'rb').read()); out={}
    for i,x in enumerate(g):
        if not x or not x[0] or x[0][0]!=0x11 or x[0][5:7]!=b'EA': continue
        d=lz11(x[0])
        out[i]=(x[0],d,mini(d)[1])
    pickle.dump(out,open(c,'wb'))
    return g,out
def tables(z):
    r=[]
    for t in range(2):
        o=4+t*0x164
        if o+0x164>len(z): break
        r.append((o,z[o:o+12],list(struct.unpack_from('<86I',z,o+12))))
    return r
