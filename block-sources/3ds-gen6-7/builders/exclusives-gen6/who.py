import struct,glob,sys,capstone
d=open('../%s/code.bin'%sys.argv[1],'rb').read();B=0x100000
n=len(d)//4;W=struct.unpack_from('<%dI'%n,d)
def entry(a):
    i=(a-B)//4
    while not ((W[i]&0xFFFF0000)==0xE92D0000 and W[i]&0x4000): i-=1
    return B+4*i
def callers(t):
    r=[]
    for i,w in enumerate(W):
        if (w>>25)&7==5:
            imm=w&0xFFFFFF
            if imm&0x800000: imm-=1<<24
            if B+4*i+8+imm*4==t: r.append(B+4*i)
        if w==t: r.append(('lit',B+4*i))
    return r
cros={p:open(p,'rb').read() for p in glob.glob('../%s/*.cro'%sys.argv[1])}
for s in [int(x,16) for x in sys.argv[2:]]:
    e=entry(s);c=callers(e)
    hits=[]
    for p,b in cros.items():
        for v in (e-B, ((e-B)<<4), e):
            if struct.pack('<I',v) in b: hits.append((p.split('/')[-1],hex(v)))
    print(hex(s),'fn',hex(e),'static callers',[x if isinstance(x,tuple) else hex(x) for x in c][:8],'cro refs',hits[:8])
    for x in c[:4]:
        if not isinstance(x,tuple):
            e2=entry(x);print('    caller fn',hex(e2),'its callers',[y if isinstance(y,tuple) else hex(y) for y in callers(e2)][:6])
