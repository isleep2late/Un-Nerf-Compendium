import os, sys, struct, subprocess, tempfile
HERE=os.path.dirname(os.path.abspath(__file__)); PG=os.path.join(HERE,'..','..')
sys.path.insert(0, os.path.join(PG,'gen5','bcaps')); sys.path.insert(0, os.path.join(PG,'e2-gen45','gen5'))
from gen5_postgame import Rom
import caps as C6
u32=lambda b,o: struct.unpack_from('<I',b,o)[0]
u16=lambda b,o: struct.unpack_from('<H',b,o)[0]
Q5=os.path.join(PG,'gen5','out-q5')
def load(game):
    rom=Rom(bytearray(open(os.path.join(Q5,'%s [Un-Nerf Postgame UNTESTED].nds'%game),'rb').read()))
    return rom, C6.Caps(rom, os.path.join(PG,'gen5','bcaps','blz'))
def dis(data, base, start, n):
    f=tempfile.NamedTemporaryFile(delete=False); f.write(bytes(data[start-base:start-base+n])); f.close()
    return subprocess.run(['arm-none-eabi-objdump','-D','-b','binary','-marm','-Mforce-thumb','--adjust-vma=0x%X'%start,f.name],capture_output=True,text=True).stdout.split('<.data>:')[1]
if __name__=='__main__':
    for game in ['Black','White','Black Version 2','White Version 2']:
        rom,c=load(game)
        lst,start,isz=c.itcm()
        a=c.arm9
        print(game, rom.code, 'ITCM size %X -> end %08X, free %d'%(isz, 0x01FF8000+isz, 0x02000000-0x01FF8000-isz), 'arm9 packed %X'%c.a9_size)
        hits=[c.a9_ram+i for i in range(0,len(a)-3,4) if u32(a,i)==0x01FF8000+isz]
        print('  arena literal', [hex(h) for h in hits])
        for lit in (0x9D2C5680,0xEFC60000):
            print('  MT lit %08X'%lit, [hex(c.a9_ram+i) for i in range(0,len(a)-3,4) if u32(a,i)==lit])
        for k,v in c.ov.items():
            if 0x01FF8000<=v['ram']<0x02000000: print('  ITCM overlay',k,hex(v['ram']),hex(v['size']))
