import sys, struct
for p in sys.argv[1:]:
    d = open(p,'rb').read()
    t = struct.pack('<I',125)
    i = d.find(t)
    while i!=-1:
        for s in range(4,64,4):
            if i-3*s>=0 and i+s+4<=len(d) and struct.unpack_from('<I',d,i-s)[0]==64 and struct.unpack_from('<I',d,i-2*s)[0]==27 and struct.unpack_from('<I',d,i-3*s)[0]==8 and struct.unpack_from('<I',d,i+s)[0]==216:
                print(p,'stride',s,hex(i-3*s))
        i=d.find(t,i+1)
