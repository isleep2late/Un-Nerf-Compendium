# LGPE LEVEL255 site search: map SwSh pml functions by masked signature, then list callers + level-100 compares. UNTESTED DRAFT.
import sys,struct,numpy as np,capstone
md=capstone.Cs(capstone.CS_ARCH_ARM64,capstone.CS_MODE_ARM)
def vmask(o):
    x=o.copy()
    for m,v,k in ((0x7C000000,0x14000000,0xFC000000),(0xFF000010,0x54000000,0xFF00001F),(0x7E000000,0x34000000,0xFF00001F),
                  (0x7E000000,0x36000000,0xFFF8001F),(0x1F000000,0x10000000,0x9F00001F),(0x3B000000,0x18000000,0xFF00001F),(0xFF800000,0x91000000,0xFF8003FF)):
        c=(o&m)==v; x[c]=o[c]&k
    return x
def load(p,text):
    b=open(p,'rb').read(); A=np.frombuffer(b[:text],dtype='<u4').astype(np.int64); return b,A,vmask(A)
def mapfn(swA,swM,lgM,addr,maxn=24):
    i=addr//4
    for n in range(6,maxn+1,2):
        p=swM[i:i+n]; idx=np.nonzero(lgM[:len(lgM)-n]==p[0])[0]
        ok=[j for j in idx if (lgM[j:j+n]==p).all()]
        if len(ok)==1: return ok[0]*4,n
        if not ok: return None,n
    return ('multi',len(ok)),n
def callers(A,target):
    # BL imm26
    idx=np.arange(len(A)); bl=(A&0xFC000000)==0x94000000
    imm=(A&0x3FFFFFF); imm=np.where(imm&0x2000000,imm-0x4000000,imm)
    return [int(i)*4 for i in np.nonzero(bl & ((idx+imm)==target//4))[0]]
if __name__=='__main__':
    sw,swA,swM=load('../caps/nso/sword.bin',0x1900e50//4*4)
    g=sys.argv[1]; T=0xd32ba8 if g.endswith('lgp.bin') else 0xd32b98
    lg,lgA,lgM=load(g,T//4*4)
    for f in (0x77a5f0,0x764b10,0x764ba0,0x788630,0x786fb0,0x11b64c0):
        print(hex(f),mapfn(swA,swM,lgM,f))
