import sys, struct, re
for f, base in [("pt-ov104.bin",0x222dac0),("pt-arm9.bin",0x2000000),("hg-ov80.bin",0x2229ee0),("hg-arm9.bin",0x2000000),("dia-ov6.bin",0x22396a0),("dia-arm9.bin",0x2000000)]:
    b = open('dump/'+f,'rb').read()
    for L in range(0, len(b)-3, 4):
        if struct.unpack_from('<I', b, L)[0] != 510: continue
        users = []
        for p in range(max(0, L-1024), L, 2):
            h = b[p] | b[p+1]<<8
            if (h & 0xF800) == 0x4800:
                t = ((p + 4) & ~3) + (h & 0xFF)*4
                if t == L: users.append(base+p)
        print(f, 'lit@%X users %s' % (base+L, [hex(u) for u in users]))
