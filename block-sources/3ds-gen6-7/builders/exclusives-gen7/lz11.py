def compress(d):
    n=len(d);out=bytearray([0x11,n&0xFF,(n>>8)&0xFF,(n>>16)&0xFF]);i=0
    heads={}
    def find(i):
        best=(0,0)
        k=d[i:i+3]
        if len(k)<3: return best
        for j in reversed(heads.get(k,[])):
            if i-j>0x1000: break
            l=0;m=min(0x10110,n-i)
            while l<m and d[j+l]==d[i+l]: l+=1
            if l>best[0]: best=(l,i-j)
            if l==m: break
        return best
    def add(i):
        if i+3<=n: heads.setdefault(d[i:i+3],[]).append(i)
    while i<n:
        fp=len(out);out.append(0);fl=0
        for b in range(8):
            if i>=n: break
            l,dist=find(i)
            if l>=3:
                fl|=0x80>>b;dd=dist-1
                if l<=0x10:
                    out+=bytes([((l-1)<<4)|(dd>>8),dd&0xFF])
                elif l<=0x110:
                    x=l-0x11;out+=bytes([x>>4,((x&0xF)<<4)|(dd>>8),dd&0xFF])
                else:
                    x=l-0x111;out+=bytes([0x10|(x>>12),(x>>4)&0xFF,((x&0xF)<<4)|(dd>>8),dd&0xFF])
                for k in range(l): add(i+k)
                i+=l
            else:
                out.append(d[i]);add(i);i+=1
        out[fp]=fl
    return bytes(out)
