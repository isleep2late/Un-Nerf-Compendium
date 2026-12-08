import sys
def apply(src, p):
    o=bytearray(src); assert p[:5]==b'PATCH'; i=5
    while p[i:i+3]!=b'EOF':
        off=int.from_bytes(p[i:i+3],'big'); n=int.from_bytes(p[i+3:i+5],'big'); i+=5
        if n==0:
            r=int.from_bytes(p[i:i+2],'big'); v=p[i+2]; i+=3; data=bytes([v])*r; n=r
        else:
            data=p[i:i+n]; i+=n
        if off+n>len(o): o.extend(b'\xff'*(off+n-len(o)))
        o[off:off+n]=data
    return bytes(o)
if __name__=='__main__':
    open(sys.argv[3],'wb').write(apply(open(sys.argv[1],'rb').read(),open(sys.argv[2],'rb').read()))
