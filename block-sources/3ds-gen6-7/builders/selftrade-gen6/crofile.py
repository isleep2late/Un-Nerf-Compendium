import struct
def u32(b,o): return struct.unpack_from('<I',b,o)[0]
def cstr(b,o): return b[o:b.index(b'\0',o)].decode('latin1')
class Cro:
    def __init__(s,b):
        s.b=b;h=lambda o:(u32(b,o),u32(b,o+4))
        s.code=h(0xB0);s.data=h(0xB8);s.segt=h(0xC8);s.nexp=h(0xD0);s.iexp=h(0xD8);s.imod=h(0xF0)
        s.ipat=h(0x100);s.nimp=h(0x100);s.iimp=h(0x108);s.aimp=h(0x110);s.rel=h(0x128)
        s.segs=[struct.unpack_from('<3I',b,s.segt[0]+12*i) for i in range(s.segt[1])]
    def segoff(s,v,base=0):
        return base+s.segs[v&15][0]+(v>>4)
    def exports(s,base=0):
        b=s.b;return {cstr(b,u32(b,s.nexp[0]+8*i)):s.segoff(u32(b,s.nexp[0]+8*i+4),base) for i in range(s.nexp[1])}
    def iexports(s,base=0):
        return [s.segoff(u32(s.b,s.iexp[0]+4*i),base) for i in range(s.iexp[1])]
    def batch(s,o):
        out=[]
        while True:
            t,ty,last,seg,_,add=struct.unpack_from('<IBBBBI',s.b,o)
            out.append((t,ty,add));o+=12
            if last: break
        return out
    def named_imports(s):
        b=s.b;return [(cstr(b,u32(b,s.nimp[0]+8*i)),s.batch(u32(b,s.nimp[0]+8*i+4))) for i in range(s.nimp[1])]
    def modules(s):
        b=s.b;r=[]
        for i in range(s.imod[1]):
            o=s.imod[0]+20*i;n,ih,ic,ah,ac=struct.unpack_from('<5I',b,o)
            r.append((cstr(b,n),[(u32(b,ih+8*k),s.batch(u32(b,ih+8*k+4))) for k in range(ic)],[(u32(b,ah+8*k),s.batch(u32(b,ah+8*k+4))) for k in range(ac)]))
        return r
    def relocs(s):
        return [struct.unpack_from('<IBBBBI',s.b,s.rel[0]+12*i) for i in range(s.rel[1])]
    def load(s,base,resolve):
        m=bytearray(s.b)
        def patch(t,ty,add,val):
            a=s.segoff(t);v=val+add
            if ty==2: struct.pack_into('<I',m,a,v&0xffffffff)
            elif ty==3: struct.pack_into('<I',m,a,(v-(base+a))&0xffffffff)
            elif ty in(10,28): 
                w=u32(m,a);off=((v-(base+a)-8)>>2)&0xffffff;struct.pack_into('<I',m,a,(w&0xff000000)|off)
            else: raise ValueError(ty)
        for t,ty,ts,_,_,add in s.relocs():
            patch(t,ty,add,base+s.segs[ts][0])
        for n,bt in s.named_imports():
            v=resolve(('name',n))
            for t,ty,add in bt: patch(t,ty,add,v)
        for mn,idx,anon in s.modules():
            for k,bt in idx:
                v=resolve(('idx',mn,k))
                for t,ty,add in bt: patch(t,ty,add,v)
            for so,bt in anon:
                v=resolve(('anon',mn,so))
                for t,ty,add in bt: patch(t,ty,add,v)
        return bytes(m)
