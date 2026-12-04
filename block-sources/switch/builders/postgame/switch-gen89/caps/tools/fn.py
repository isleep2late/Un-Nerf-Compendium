import sys, struct, capstone
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
import os
img = open(os.environ.get("IMG", sys.argv[1]),"rb").read()
def start(a):
    while a>0:
        p = struct.unpack_from('<I',img,a-4)[0]
        if p in (0xd65f03c0, 0) or (p & 0xFC000000)==0x14000000 and struct.unpack_from('<I',img,a-8)[0] in (0xd65f03c0,0): return a
        a-=4
    return a
def end(a, lim=4000):
    b=a
    for k in range(lim):
        w=struct.unpack_from('<I',img,b)[0]
        if w==0 and k>0: return b
        b+=4
    return b
def show(a, only=None):
    s=start(a); e=end(s)
    out=[]
    for i in md.disasm(img[s:e], s):
        out.append(f"{i.address:8x}: {i.bytes.hex()}  {i.mnemonic} {i.op_str}")
    return s,e,out
if __name__=='__main__':
    for x in sys.argv[2:]:
        s,e,out=show(int(x,16))
        print(f"### {x} fn {s:x}-{e:x} ({(e-s)//4} ins)")
        if len(sys.argv)>1 and (e-s)//4>300:
            out=[l for l in out if '#0x64' in l or '#0x65' in l or 'bl ' in l and False]
        print("\n".join(out))
