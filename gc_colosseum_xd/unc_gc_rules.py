import sys,os,struct,zlib,subprocess,shutil,tempfile
LI1=0x38000001
LI0=0x38000000
LIMAX=0x38007fff
NOP=0x60000000
P={
 'GXXE':[
  (0x8004bbac,0x88040018,LI1,'XD legendary ban: rule+0x18 forced to allowed'),
  (0x8004c604,0x8805000c,LI1,'XD species clause (per-Pokemon)'),
  (0x8004c6c4,0x8805000d,LI1,'XD item clause (per-Pokemon)'),
  (0x8004c950,0xa8170004,LIMAX,'XD team level-sum limit'),
  (0x8004c968,0x8817000c,LI1,'XD species clause (team)'),
  (0x8004c98c,0x8817000d,LI1,'XD item clause (team)'),
  (0x8004cb24,0xa81e0000,LI0,'XD minimum level'),
  (0x8004cb44,0xa81e0002,LIMAX,'XD maximum level'),
  (0x8004d1ac,0x9bbc0052,NOP,'XD Soul Dew item ban flag'),
 ],
 'GC6E':[
  (0x80076154,0xa81c0000,LI0,'Col minimum level (check A)'),
  (0x80076178,0xa81c0002,LIMAX,'Col maximum level (check A)'),
  (0x800768c4,0xa81a0000,LI0,'Col minimum level (check B)'),
  (0x800768e8,0xa81a0002,LIMAX,'Col maximum level (check B)'),
  (0x80076adc,0x8805000c,LI1,'Col species clause (per-Pokemon)'),
  (0x80076cbc,0x8805000d,LI1,'Col item clause (per-Pokemon)'),
  (0x800771ac,0xa8170004,LIMAX,'Col team level-sum limit'),
  (0x800771c8,0x8817000c,LI1,'Col species clause (team)'),
  (0x800771f0,0x8817000d,LI1,'Col item clause (team)'),
  (0x8007733c,0xa81d0000,LI0,'Col minimum level (check C)'),
  (0x80077360,0xa81d0002,LIMAX,'Col maximum level (check C)'),
 ]}
def be(d,o):return struct.unpack('>I',d[o:o+4])[0]
def a2f(dol,a):
    for i in range(18):
        fo,b,s=be(dol,4*i),be(dol,0x48+4*i),be(dol,0x90+4*i)
        if s and b<=a<b+s:return fo+a-b
def patch_dol(gid,dol):
    dol=bytearray(dol)
    for a,old,new,_ in P[gid]:
        o=a2f(dol,a);cur=be(dol,o)
        if cur==new:continue
        if cur!=old:raise SystemExit('unexpected bytes at %x: %08x'%(a,cur))
        dol[o:o+4]=struct.pack('>I',new)
    return bytes(dol)
def num(n):
    out=bytearray()
    while True:
        x=n&0x7f;n>>=7
        if n==0:out.append(0x80|x);return bytes(out)
        out.append(x);n-=1
def bps(src,dst):
    out=bytearray(b'BPS1'+num(len(src))+num(len(dst))+num(0))
    i=0;n=len(dst)
    while i<n:
        if i<len(src) and src[i]==dst[i]:
            j=i
            while j<n and j<len(src) and src[j]==dst[j]:j+=1
            out+=num(((j-i-1)<<2)|0);i=j
        else:
            j=i
            while j<n and not(j<len(src) and src[j]==dst[j]):j+=1
            out+=num(((j-i-1)<<2)|1)+dst[i:j];i=j
    out+=struct.pack('<I',zlib.crc32(src))+struct.pack('<I',zlib.crc32(dst))
    out+=struct.pack('<I',zlib.crc32(out));return bytes(out)
def main():
    src,dst=sys.argv[1],sys.argv[2]
    if not src.lower().endswith('.iso'):
        tool=os.environ.get('DOLPHIN_TOOL','dolphin-tool')
        subprocess.check_call([tool,'convert','-i',src,'-o',dst,'-f','iso'])
    else:
        shutil.copyfile(src,dst)
    with open(dst,'r+b') as f:
        hdr=f.read(0x440);gid=hdr[:4].decode()
        if gid not in P:raise SystemExit('unsupported game id '+gid)
        doloff=be(hdr,0x420);f.seek(doloff);h=f.read(0x100)
        size=max(be(h,4*i)+be(h,0x90+4*i) for i in range(18))
        f.seek(doloff);dol=f.read(size);new=patch_dol(gid,dol)
        f.seek(doloff);f.write(new)
    print(gid,'patched',sum(a!=b for a,b in zip(dol,new)),'bytes')
if __name__=='__main__':main()
