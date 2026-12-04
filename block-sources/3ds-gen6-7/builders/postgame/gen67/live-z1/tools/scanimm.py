import sys, collections, json
f=sys.argv[1]; imms=[int(x,0) for x in sys.argv[2].split(',')]
meta=json.load(open('code-clean/meta.json'))[sys.argv[3]]
d=open(f,'rb').read(); n=meta['text'][1]
ins=[int.from_bytes(d[o:o+4],'little') for o in range(0,n,4)]
hits=collections.Counter(); where=collections.defaultdict(list)
for i,w in enumerate(ins):
    if (w & 0xFFF0F000)==0xE3A00000 and (w&0xFFF) in imms:
        for j in range(i+1,min(i+7,len(ins))):
            x=ins[j]
            if (x>>24)==0xEB:
                off=x&0xFFFFFF
                if off&0x800000: off-=0x1000000
                t=0x100000+4*j+8+off*4
                hits[(w&0xFFF,t)]+=1; where[(w&0xFFF,t)].append(hex(0x100000+4*i)); break
for k,v in hits.most_common(25): print(hex(k[0]),hex(k[1]),v,where[k][:6])
