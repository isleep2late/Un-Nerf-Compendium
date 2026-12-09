import re,glob,sys,os,hashlib,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import patchlib as P
v,consts,origdir,newdir,clean,patch,out=sys.argv[1:8]
c=open(consts).read()
ids={m.group(1):int(m.group(2),16) for m in re.finditer(r'const (\w+)\s*;\s*\$([0-9A-F]{2})',c)}
def vlines(lines,v):
    keep=[];stack=[]
    for l in lines:
        t=l.strip();m=re.match(r'IF DEF\((_\w+)\)',t)
        if m: stack.append(m.group(1)==v);continue
        if t=='ELSE' and stack: stack[-1]=not stack[-1];continue
        if t=='ENDC' and stack: stack.pop();continue
        if all(stack): keep.append(l)
    return keep
def tb(path,v):
    b=bytearray()
    for l in vlines(open(path).read().split('\n'),v):
        m=re.match(r'\s*db\s+(\d+)\s*;',l)
        if m: b.append(int(m.group(1)));continue
        m=re.match(r'\s*db\s+(\d+),\s*(\w+)',l)
        if m: b+=bytes([int(m.group(1)),ids[m.group(2)]])
    return bytes(b)
rom=bytearray(P.ips_apply(open(clean,'rb').read(),open(patch,'rb').read())[0])
print('base',hashlib.sha1(rom).hexdigest())
pairs=collections.defaultdict(set)
for f in sorted(glob.glob(origdir+'/*.asm')):
    if not os.path.exists(os.path.join(newdir,os.path.basename(f))): continue
    o=tb(f,v);n=tb(os.path.join(newdir,os.path.basename(f)),v)
    assert len(o)==len(n)
    if o!=n: pairs[o].add(n)
cnt=0
for o,ns in pairs.items():
    assert len(ns)==1,ns
    n=ns.pop();k=rom.count(o);assert k>=1,o.hex()
    st=0
    while True:
        i=rom.find(o,st)
        if i<0: break
        assert 0xc000<=i<0x10000,hex(i)
        rom[i:i+len(o)]=n;st=i+len(o);cnt+=1
sum_=(sum(rom)-rom[0x14e]-rom[0x14f])&0xffff;rom[0x14e]=sum_>>8;rom[0x14f]=sum_&0xff
open(out,'wb').write(rom);print(cnt,'tables',hashlib.sha1(rom).hexdigest())
