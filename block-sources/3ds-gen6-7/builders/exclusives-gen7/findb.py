import struct,sys,capstone
d=open(sys.argv[1],'rb').read();B=0x100000;t=int(sys.argv[2],16);link=sys.argv[3]=='bl'
md=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_ARM)
n=len(d)//4;W=struct.unpack_from('<%dI'%n,d)
for i,w in enumerate(W):
    if (w>>25)&7==5 and w>>28==0xE and ((w>>24)&1)==link:
        imm=w&0xFFFFFF
        if imm&0x800000: imm-=1<<24
        if B+4*i+8+imm*4==t:
            a=B+4*i
            ctx=' ; '.join(f'{x.mnemonic} {x.op_str}' for x in md.disasm(d[a-B-12:a-B+4],a-12))
            print(hex(a),ctx)
