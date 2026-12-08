import struct
BP=[0,1,2,3,0,1,3,2,0,2,1,3,0,3,1,2,0,2,3,1,0,3,2,1,1,0,2,3,1,0,3,2,2,0,1,3,3,0,1,2,2,0,3,1,3,0,2,1,1,2,0,3,1,3,0,2,2,1,0,3,3,1,0,2,2,3,0,1,3,2,0,1,1,2,3,0,1,3,2,0,2,1,3,0,3,1,2,0,2,3,1,0,3,2,1,0]
def sv(b): return ((struct.unpack_from('<I',b,0)[0]>>13)&31)%24
def shuffle(b,s):
    o=bytearray(b)
    for i in range(4): o[8+56*i:8+56*i+56]=b[8+56*BP[s*4+i]:8+56*BP[s*4+i]+56]
    return bytes(o)
def inv(s):
    for t in range(24):
        if all(BP[t*4+BP[s*4+i]]==i for i in range(4)): return t
def xor(b):
    b=bytearray(b);s=struct.unpack_from('<I',b,0)[0]
    for o in range(8,0xE8,2):
        s=(s*0x41C64E6D+0x6073)&0xFFFFFFFF
        struct.pack_into('<H',b,o,struct.unpack_from('<H',b,o)[0]^(s>>16))
    return bytes(b)
