import sys,struct
d=open(sys.argv[1],'rb').read();B=0x100000
for a in sys.argv[2:]:
    a=int(a,16)
    while True:
        w=struct.unpack_from('<I',d,a-B)[0]
        if (w&0xFFFF0000)==0xE92D0000 and (w&0x4000): break
        a-=4
    print(hex(a))
