import sys,os,re
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from probe5 import *
from lglink import tail_wrappers
TRP={'bw1':93,'bw2':92}
for game in ['Black','White','Black Version 2','White Version 2']:
    rom,c=load(game); a=bytes(c.arm9); fam=c.fam
    pat=bytes.fromhex('024b021c081c')+bytes([TRP[fam],0x21])+bytes.fromhex('1847')
    hs=[m.start() for m in re.finditer(re.escape(pat),a) if m.start()%2==0]
    print(game,fam,'trp wrappers',[hex(c.a9_ram+h) for h in hs])
    h=hs[0]; lit=u32(a,((h+4)&~3)+2*4)
    print('  ArcSysRead literal %08X'%lit)
    for k,v in sorted(c.ov.items()):
        for fn,la,code,pre in tail_wrappers(bytes(v['data']),v['ram'],lit):
            if pre==bytes.fromhex('031c081c191c'): print('  ov%d swap-wrapper %08X lit@%08X code %s'%(k,fn-6,la,code.hex()))
