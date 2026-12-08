import struct,subprocess,tempfile,os,sys,hashlib,json
B=0x100000
HERE=os.path.dirname(os.path.abspath(__file__))
def bl(at,to,link=True,cond=0xE):
    off=(to-at-8)>>2
    return (cond<<28)|((0xB if link else 0xA)<<24)|(off&0xFFFFFF)
def assemble(cave,sym,species):
    t=tempfile.mkdtemp()
    src=open(os.path.join(HERE,sym.pop('ASM','exclusives7.s'))).read()+''.join('    .hword %d\n'%s for s in species)+'    .hword 0\n    .align 2\n'
    open(t+'/c.s','w').write(src)
    ds=[]
    for k,v in sym.items(): ds+=['--defsym','%s=%d'%(k,v)]
    subprocess.check_call(['arm-none-eabi-as','-mcpu=mpcore','-o',t+'/c.o',t+'/c.s']+ds)
    subprocess.check_call(['arm-none-eabi-ld','-Ttext=0x%x'%cave,'-o',t+'/c.elf',t+'/c.o']+['--defsym=%s=0x%x'%(k,v) for k,v in sym.items() if k!='OTHER'])
    subprocess.check_call(['arm-none-eabi-objcopy','-O','binary','-j','.text',t+'/c.elf',t+'/c.bin'])
    nm=subprocess.check_output(['arm-none-eabi-nm',t+'/c.elf']).decode()
    syms={l.split()[2]:int(l.split()[0],16) for l in nm.splitlines() if len(l.split())==3}
    return open(t+'/c.bin','rb').read(),syms
def build(code,g):
    d=bytearray(code)
    sym=dict(TAIL=g['tail'],GETV=g['getv'],MONS=g['mons'],SETV=g['setv'],OTHER=g['other'])
    if 'form' in g: sym['FORM']=g['form'];sym['ASM']='exclusives7f.s'
    blob,s=assemble(g['cave'],sym,g['species'])
    co=g['cave']-B
    assert not any(d[co:co+len(blob)]) and (co+len(blob))<=((co+0xFFF)&~0xFFF)
    d[co:co+len(blob)]=blob
    def put(at,old,new):
        o=at-B;cur=struct.unpack_from('<I',d,o)[0]
        assert cur==old,(hex(at),hex(cur),hex(old))
        struct.pack_into('<I',d,o,new)
    put(g['hookA'],bl(g['hookA'],g['tail'],False),bl(g['hookA'],s['caveA'],False))
    put(g['hookB'],0xE28DD008,bl(g['hookB'],s['caveB'],False))
    for k in g['keep']:
        put(k,bl(k,g['setv']),bl(k,s['keep']))
    return bytes(d),s,len(blob)
