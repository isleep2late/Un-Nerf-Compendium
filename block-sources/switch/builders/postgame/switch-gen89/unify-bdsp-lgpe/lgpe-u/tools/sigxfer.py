# Find SwSh caps sites in LGPE main by masked-instruction signatures. UNTESTED DRAFT (is2l quant8 R8d).
import sys,struct,re
sys.path.insert(0,'../caps/tools')
import spec_swsh
def mask(w):
    if (w & 0x7C000000)==0x14000000: return w & 0xFC000000          # B/BL
    if (w & 0xFF000010)==0x54000000: return w & 0xFF00001F          # B.cond
    if (w & 0x7E000000)==0x34000000: return w & 0xFF00001F          # CBZ/CBNZ
    if (w & 0x7E000000)==0x36000000: return w & 0xFFF8001F          # TBZ/TBNZ
    if (w & 0x1F000000)==0x10000000: return w & 0x9F00001F          # ADR/ADRP
    if (w & 0x3B000000)==0x18000000: return w & 0xFF00001F          # LDR literal
    if (w & 0xFF800000)==0x91000000: return w & 0xFFC003FF if False else w & 0xFF8003FF  # ADD imm (page offsets) -> mask imm
    if (w & 0x3B000000)==0x39000000 and False: return w
    return w
def words(img,a,n): return [struct.unpack_from('<I',img,a+4*i)[0] for i in range(n)]
def find(img,text_end,pat,lo=0):
    # pat: list of masked words (None = wildcard); scan aligned
    import numpy as np
    arr=np.frombuffer(bytes(img[:text_end]),dtype='<u4')
    m=np.vectorize(mask,otypes=[np.uint32]) if False else None
    return arr
if __name__=='__main__':
    import numpy as np
    sw=open('../caps/nso/sword.bin','rb').read(); lg=open(sys.argv[1],'rb').read()
    TEXT=0xd32ba8 if 'lgp' in sys.argv[1] else 0xd32b98
    A=np.frombuffer(lg[:TEXT//4*4],dtype='<u4').astype(np.int64)
    def vmask(x):
        x=x.copy(); o=x.copy()
        c=(o & 0x7C000000)==0x14000000; x[c]=o[c]&0xFC000000
        c=(o & 0xFF000010)==0x54000000; x[c]=o[c]&0xFF00001F
        c=(o & 0x7E000000)==0x34000000; x[c]=o[c]&0xFF00001F
        c=(o & 0x7E000000)==0x36000000; x[c]=o[c]&0xFFF8001F
        c=(o & 0x1F000000)==0x10000000; x[c]=o[c]&0x9F00001F
        c=(o & 0x3B000000)==0x18000000; x[c]=o[c]&0xFF00001F
        c=(o & 0xFF800000)==0x91000000; x[c]=o[c]&0xFF8003FF
        return x
    MA=vmask(A)
    sites=[(a,s,'LEVEL255') for a,s in spec_swsh.LEVEL255]+[(a,s,'EVTOTAL') for a,s in spec_swsh.EV]+[(spec_swsh.GROW_GETMINEXP,'GetMinExp','LEVEL255')]
    for a,s,blk in sites:
        res=None
        for before,after in ((8,8),(6,6),(5,4),(4,4),(3,3),(2,3)):
            p=np.array(words(sw,a-4*before,before+after+1),dtype=np.int64); mp=vmask(p)
            n=len(mp)
            # candidate positions where the anchor-first word matches
            idx=np.nonzero(MA[:len(MA)-n]==mp[0])[0]
            ok=[i for i in idx if (MA[i:i+n]==mp).all()]
            if len(ok)==1: res=(before,after,hex((ok[0]+before)*4)); break
            if len(ok)>1 and res is None: res=('multi',len(ok),before)
        print(blk,hex(a),s,'->',res)
