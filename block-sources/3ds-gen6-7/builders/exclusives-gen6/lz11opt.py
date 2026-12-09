def compress(d):
    n=len(d);heads={};ml=[0]*n;md=[0]*n
    for i in range(n):
        k=d[i:i+3]
        if len(k)==3:
            best=0;bd=0
            ch=heads.get(k)
            if ch:
                m=min(0x10110,n-i);tries=0
                for j in reversed(ch):
                    if i-j>0x1000: break
                    l=3
                    while l<m and d[j+l]==d[i+l]: l+=1
                    if l>best: best=l;bd=i-j
                    tries+=1
                    if l==m or tries>256: break
            ml[i]=best;md[i]=bd
            heads.setdefault(k,[]).append(i)
    INF=1<<60;cost=[0]*(n+1);ch=[0]*(n+1)
    for i in range(n-1,-1,-1):
        c=9+cost[i+1];b=1
        L=ml[i]
        if L>=3:
            for l in range(3,min(L,0x110)+1):
                cc=(17 if l<=0x10 else 25)+cost[i+l]
                if cc<c: c=cc;b=l
            if L>0x110:
                cc=33+cost[i+L]
                if cc<c: c=cc;b=L
        cost[i]=c;ch[i]=b
    out=bytearray([0x11,n&0xFF,(n>>8)&0xFF,(n>>16)&0xFF]);i=0
    while i<n:
        fp=len(out);out.append(0);fl=0
        for b in range(8):
            if i>=n: break
            l=ch[i]
            if l>=3:
                fl|=0x80>>b;dd=md[i]-1
                if l<=0x10: out+=bytes([((l-1)<<4)|(dd>>8),dd&0xFF])
                elif l<=0x110:
                    x=l-0x11;out+=bytes([x>>4,((x&0xF)<<4)|(dd>>8),dd&0xFF])
                else:
                    x=l-0x111;out+=bytes([0x10|(x>>12),(x>>4)&0xFF,((x&0xF)<<4)|(dd>>8),dd&0xFF])
                i+=l
            else:
                out.append(d[i]);i+=1
        out[fp]=fl
    return bytes(out)
