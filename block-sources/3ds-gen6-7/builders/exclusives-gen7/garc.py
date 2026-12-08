import struct
def read(b):
    assert b[:4]==b'CRAG'
    hs=struct.unpack_from('<I',b,4)[0]; doff=struct.unpack_from('<I',b,0x10)[0]
    o=hs; assert b[o:o+4]==b'OTAF'; fs=struct.unpack_from('<I',b,o+4)[0]; n=struct.unpack_from('<H',b,o+8)[0]
    o+=fs; assert b[o:o+4]==b'BTAF'; fbs=struct.unpack_from('<I',b,o+4)[0]; cnt=struct.unpack_from('<I',b,o+8)[0]
    p=o+12; out=[]
    for i in range(cnt):
        bits=struct.unpack_from('<I',b,p)[0];p+=4
        subs=[]
        for k in range(32):
            if bits>>k&1:
                s,e,l=struct.unpack_from('<3I',b,p);p+=12;subs.append(b[doff+s:doff+e])
        out.append(subs)
    return out
def mini(b):
    ident=b[:2];n=struct.unpack_from('<H',b,2)[0]
    offs=struct.unpack_from('<%dI'%(n+1),b,4)
    return ident,[b[offs[i]:offs[i+1]] for i in range(n)]
def lz11(b):
    assert b[0]==0x11
    n=b[1]|b[2]<<8|b[3]<<16; p=4
    if n==0: n=struct.unpack_from('<I',b,4)[0];p=8
    out=bytearray()
    while len(out)<n:
        f=b[p];p+=1
        for k in range(8):
            if len(out)>=n: break
            if f&0x80:
                a=b[p];t=a>>4
                if t==0:
                    l=((a&0xF)<<4|b[p+1]>>4)+0x11;d=((b[p+1]&0xF)<<8|b[p+2])+1;p+=3
                elif t==1:
                    l=((a&0xF)<<12|b[p+1]<<4|b[p+2]>>4)+0x111;d=((b[p+2]&0xF)<<8|b[p+3])+1;p+=4
                else:
                    l=t+1;d=((a&0xF)<<8|b[p+1])+1;p+=2
                for _ in range(l): out.append(out[-d])
            else:
                out.append(b[p]);p+=1
            f=(f<<1)&0xFF
    return bytes(out)
