import struct,subprocess,tempfile,os
B=0x100000
HERE=os.path.dirname(os.path.abspath(__file__))
def bl(at,to):
    return 0xEB000000|(((to-at-8)>>2)&0xFFFFFF)
def assemble(cave,g):
    t=tempfile.mkdtemp()
    src=open(os.path.join(HERE,'exclusives6.s')).read()+''.join('    .hword %d\n'%s for s in g['species'])+'    .hword 0\n    .align 2\n'
    open(t+'/c.s','w').write(src)
    subprocess.check_call(['arm-none-eabi-as','-mcpu=mpcore','-o',t+'/c.o',t+'/c.s','--defsym','OTHER=%d'%g['other']])
    subprocess.check_call(['arm-none-eabi-ld','-Ttext=0x%x'%cave,'-o',t+'/c.elf',t+'/c.o','--defsym=MONS=0x%x'%g['mons'],'--defsym=SETV=0x%x'%g['setv']])
    subprocess.check_call(['arm-none-eabi-objcopy','-O','binary','-j','.text',t+'/c.elf',t+'/c.bin'])
    nm=subprocess.check_output(['arm-none-eabi-nm',t+'/c.elf']).decode()
    syms={l.split()[2]:int(l.split()[0],16) for l in nm.splitlines() if len(l.split())==3}
    return open(t+'/c.bin','rb').read(),syms
def build(code,g):
    d=bytearray(code)
    blob,s=assemble(g['cave'],g)
    co=g['cave']-B
    assert not any(d[co:co+len(blob)]) and (co+len(blob))<=((co+0xFFF)&~0xFFF)
    d[co:co+len(blob)]=blob
    for k in g['sites']:
        o=k-B;cur=struct.unpack_from('<I',d,o)[0]
        assert cur==bl(k,g['setv']),hex(k)
        assert struct.unpack_from('<3I',d,o-12)==(0xE3A00000|g['own'],0xE1A01000,struct.unpack_from('<I',d,o-4)[0])
        struct.pack_into('<I',d,o,bl(k,s['force']))
    return bytes(d),s,len(blob)
