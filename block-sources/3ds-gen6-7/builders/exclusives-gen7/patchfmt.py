import struct,zlib,sys
sys.path.insert(0,'/home/gyarados/AI/is2l-cloud/results-logs/v105/takeall-gen67/wt/block-sources/3ds-gen6-7/builders/postgame/gen67/tools-q7')
import bps
def bps_make(src,dst):
    assert len(src)==len(dst)
    plan=[];i=0;n=len(dst)
    while i<n:
        j=i
        if src[i]==dst[i]:
            while j<n and src[j]==dst[j]: j+=1
            plan.append((i,j-i,i,None))
        else:
            while j<n and (src[j]!=dst[j] or (j+8<n and src[j:j+8]!=dst[j:j+8])): j+=1
            plan.append((i,j-i,None,dst[i:j]))
        i=j
    p=bps.make(src,dst,plan)
    assert bps.apply(src,p)==dst
    return p
def ips_apply(src,p):
    out=bytearray(src);i=5
    while p[i:i+3]!=b'EOF':
        o=int.from_bytes(p[i:i+3],'big');l=int.from_bytes(p[i+3:i+5],'big');i+=5
        if l==0:
            rl=int.from_bytes(p[i:i+2],'big');out[o:o+rl]=p[i+2:i+3]*rl;i+=3
        else: out[o:o+l]=p[i:i+l];i+=l
    return bytes(out)
def ips_make(src,dst):
    assert len(src)==len(dst)
    recs=[];i=0;n=len(src)
    while i<n:
        if src[i]==dst[i]: i+=1;continue
        j=i
        while j<n and j-i<0xFFFF:
            if dst[j]!=src[j]: j+=1;continue
            k=j
            while k<n and k-j<6 and dst[k]==src[k]: k+=1
            if k<n and k-j<6 and dst[k]!=src[k] and k-i<0xFFFF: j=k;continue
            break
        s=i
        if s==0x454F46: s-=1
        recs.append((s,dst[s:j]));i=j
    out=bytearray(b'PATCH')
    for o,d in recs:
        assert o<=0xFFFFFF
        out+=o.to_bytes(3,'big')+len(d).to_bytes(2,'big')+d
    out+=b'EOF'
    assert ips_apply(src,bytes(out))==dst
    return bytes(out)
