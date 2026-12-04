import sys,json
def enc(v):
    for r in range(16):
        x=((v<<(2*r))|(v>>(32-2*r)))&0xFFFFFFFF if r else v
        if x<256: return (r<<8)|x
f,key=sys.argv[1],sys.argv[2]; vals=[int(x,0) for x in sys.argv[3].split(',')]
meta=json.load(open('code-clean/meta.json'))[key]
d=open(f,'rb').read(); n=meta['text'][1]
for v in vals:
    e=enc(v); hits=[]
    if e is None: print(hex(v),'not encodable'); continue
    for o in range(0,n,4):
        w=int.from_bytes(d[o:o+4],'little')
        if (w&0x0FF0F000)==0x03500000 and (w&0xFFF)==e: hits.append(hex(0x100000+o))
    print(hex(v),len(hits),hits[:20])
