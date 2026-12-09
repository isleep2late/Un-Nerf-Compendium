import struct,sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from garc import lz11
from lz11 import compress
def pack_mini(ident,subs):
    n=len(subs);hdr=4+4*(n+1);offs=[];o=hdr
    hdr_len=hdr
    body=b''
    for s in subs:
        offs.append(o);body+=s;o+=len(s)
    offs.append(o)
    return ident+struct.pack('<H',n)+struct.pack('<%dI'%(n+1),*offs)+body
def patch_garc(b,newpacks,orig):
    b=bytearray(b)
    hs=struct.unpack_from('<I',b,4)[0];doff=struct.unpack_from('<I',b,0x10)[0]
    o=hs;fs=struct.unpack_from('<I',b,o+4)[0];o+=fs;p=o+12;cnt=struct.unpack_from('<I',b,o+8)[0]
    ent={}
    for i in range(cnt):
        bits=struct.unpack_from('<I',b,p)[0];k=p+4;p+=4
        assert bits==1
        ent[i]=k;p+=12
    stats=[]
    for i,subs in newpacks.items():
        k=ent[i];s,e,l=struct.unpack_from('<3I',b,k)
        dec=lz11(bytes(b[doff+s:doff+s+l]))
        ident=dec[:2]
        nn=struct.unpack_from('<H',dec,2)[0];assert nn==len(subs)
        offs=struct.unpack_from('<%dI'%(nn+1),dec,4)
        new=bytearray(dec)
        for q,x in enumerate(subs):
            assert len(x)==offs[q+1]-offs[q];new[offs[q]:offs[q+1]]=x
        new=bytes(new)
        c=compress(new);assert lz11(c)==new
        assert len(c)<=e-s,(i,len(c),e-s)
        b[doff+s:doff+e]=c+b'\xff'*(e-s-len(c))
        struct.pack_into('<I',b,k+8,len(c))
        stats.append((i,l,len(c),e-s))
    return bytes(b),stats
