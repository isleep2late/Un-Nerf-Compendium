import sys,capstone
md=capstone.Cs(capstone.CS_ARCH_ARM64,capstone.CS_MODE_ARM); md.skipdata=True
b=open(sys.argv[1],'rb').read()[:int(sys.argv[2],0)]
with open(sys.argv[3],'w') as f:
    for i in md.disasm_lite(b,0):
        f.write('%x\t%s %s\n'%(i[0],i[2],i[3]))
