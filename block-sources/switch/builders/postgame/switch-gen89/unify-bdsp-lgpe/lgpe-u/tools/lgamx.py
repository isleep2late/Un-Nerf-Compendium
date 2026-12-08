# LGPE GF AMX (compact-encoded, 32-bit cells) reader/writer. UNTESTED DRAFT tool (is2l quant8 R8d).
import struct,sys
HDR=struct.Struct("<IHBBHHIIIIIIIIIIII")
F=("size","magic","file_version","amx_version","flags","defsize","cod","dat","hea","stp","cip","publics","natives","libraries","pubvars","tags","nametable","overlays")
def hdr(b): return dict(zip(F,HDR.unpack_from(b,0)))
def expand(stream,bits=32):
    cells=[];i=0;n=len(stream);M=(1<<bits)-1
    while i<n:
        c=0;s=i
        while True:
            x=stream[i];c=(c<<7)|(x&0x7F);i+=1
            if not x&0x80: break
        nb=7*(i-s)
        if stream[s]&0x40 and nb<bits: c|=(~0<<nb)
        cells.append(c&M)
    return cells
def enc(v,bits=32):
    v&=(1<<bits)-1
    sv=v-(1<<bits) if v>>(bits-1) else v
    t=[]
    while True:
        t.append(sv&0x7F); sv>>=7
        if (sv==0 and not t[-1]&0x40) or (sv==-1 and t[-1]&0x40): break
    out=bytearray()
    for k in range(len(t)-1,0,-1): out.append(t[k]|0x80)
    out.append(t[0]); return bytes(out)
def compact(cells,bits=32): return b''.join(enc(c,bits) for c in cells)
def load(b):
    h=hdr(b); assert h['magic']==0xF1E1,hex(h['magic'])
    cells=expand(b[h['cod']:h['size']])
    return h,cells
def names(b,h):
    # publics/natives tables: defsize entries (address u32, nameofs u32) [+pad]
    def tbl(a,z):
        out=[];p=a
        while p<z:
            addr,no=struct.unpack_from('<II',b,p);e=b.index(b'\0',no);out.append((addr,b[no:e].decode('latin1')));p+=h['defsize']
        return out
    return tbl(h['publics'],h['natives']),tbl(h['natives'],h['libraries'])
if __name__=='__main__':
    b=open(sys.argv[1],'rb').read();h,c=load(b);print(h,len(c),len(c)*4,'code cells',(h['dat']-h['cod'])//4)
    print(compact(c)==b[h['cod']:h['size']])
