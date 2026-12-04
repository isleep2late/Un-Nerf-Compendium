import sys,struct,numpy as np
im=open(sys.argv[1],'rb').read(); K=int(sys.argv[2],16)
# rodata search
b=struct.pack('<Q',K); i=im.find(b)
while i>=0: print('data',hex(i)); i=im.find(b,i+1)
w=np.frombuffer(im[:0x343fc90-0x343fc90%4],dtype='<u4')
# movz/movk x-reg halves
parts=[(K>>(16*h))&0xffff for h in range(4)]
for h in range(4):
    # movk/movz 64-bit: sf=1; movz 0xD2800000, movk 0xF2800000 ; hw in bits 21-22, imm16 5-20
    for base in (0xD2800000,0xF2800000):
        pat=base|(h<<21)|(parts[h]<<5)
        idx=np.nonzero((w&0xFFFFFFE0)==pat)[0]
        for a in idx[:20]: print('mov',h,hex(base),hex(a*4))
