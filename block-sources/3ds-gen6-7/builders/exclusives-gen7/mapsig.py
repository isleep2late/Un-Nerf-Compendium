import struct,sys
B=0x100000
def words(d,a,n): return struct.unpack_from('<%dI'%n,d,a-B)
def mask(w): return w&0x0F000000 if (w>>25)&7==5 else w
def mapaddr(d0,d1,a,pre=8,post=8):
    pat=[mask(w) for w in words(d0,a-4*pre,pre+post)]
    n=len(d1)//4; W=struct.unpack_from('<%dI'%n,d1,0); hits=[]
    first=pat[0]
    for i in range(n-len(pat)):
        if mask(W[i])==first and all(mask(W[i+k])==pat[k] for k in range(1,len(pat))): hits.append(B+4*i+4*pre)
    return hits
if __name__=='__main__':
    d0=open(sys.argv[1],'rb').read();d1=open(sys.argv[2],'rb').read()
    for a in sys.argv[3:]:
        print(a,[hex(h) for h in mapaddr(d0,d1,int(a,16),0,12)],[hex(h) for h in mapaddr(d0,d1,int(a,16))])
