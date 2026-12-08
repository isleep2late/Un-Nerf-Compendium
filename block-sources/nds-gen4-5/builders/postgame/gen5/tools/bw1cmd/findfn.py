import json,struct,re
def load(d):
    m=json.load(open(d+'/meta.json')); segs=[(m['arm9'],open(d+'/arm9.bin','rb').read(),'arm9')]
    for k,v in m['ov'].items(): segs.append((v,open(d+'/ov%03d.bin'%int(k),'rb').read(),'ov'+k))
    return segs
B2=load('xb2'); B1=load('xb')
def get(segs,addr,size,seg=None):
    for base,b,n in segs:
        if (seg is None or n==seg) and base<=addr<base+len(b): return b[addr-base:addr-base+size]
def pattern(code):
    out=b''; i=0
    while i<len(code):
        h=struct.unpack_from('<H',code,i)[0]
        if 0xF000<=h<0xF800 and i+2<len(code) and struct.unpack_from('<H',code,i+2)[0]>=0xF800:
            out+=b'....'; i+=4
        else:
            out+=re.escape(code[i:i+2]); i+=2
    return re.compile(out,re.S)
fns={'VM_Read16':(0x020159e8,0x1a,'arm9'),'VM_Read32':(0x02015a04,0x30,'arm9'),'VM_Jump':(0x02015a68,4,'arm9'),'VM_Call':(0x02015a6c,0x10,'arm9'),'VM_Return':(0x02015a7c,0xc,'arm9'),'VM_SetNativeCallback':(0x02015a88,8,'arm9'),'VM_Halt':(0x02015924,8,'arm9'),'ScriptReadVar':(0x021548e8,0x28,'ov12'),'ScriptReadAny':(0x02154910,0x28,'ov12')}
if __name__!="__main__": fns={}
res={}
for n,(a,s,seg) in fns.items():
    c=get(B2,a,s,seg); p=pattern(c); hits=[]
    for base,b,sn in B1:
        if sn not in ('arm9','ov10'): continue
        for mm in p.finditer(b):
            if mm.start()%2==0: hits.append((sn,hex(base+mm.start()+1)))
    print(n,hits[:6]); res[n]=hits
