import os, sys, struct
HERE=os.path.dirname(os.path.abspath(__file__)); PG=os.path.join(HERE,'..','..')
sys.path.insert(0,HERE)
import g45pc
sys.path.insert(0, os.path.join(PG,'gen5','bcaps'))
from gen5_postgame import Rom
import caps as C6
TRP={'bw1':93,'bw2':92}
for game in sys.argv[1:] or ['Black','White','Black Version 2','White Version 2']:
    path=game if os.path.exists(game) else os.path.join(PG,'gen5','out-q5','%s [Un-Nerf Postgame UNTESTED].nds'%game)
    rom=Rom(bytearray(open(path,'rb').read())); c=C6.Caps(rom, os.path.join(PG,'gen5','bcaps','blz'))
    A,ram=bytes(c.arm9),c.a9_ram; trp=TRP[c.fam]
    cand=[ram+q for q in range(0,len(A)-10,2) if A[q+1]==0x4B and A[q+2:q+6]==bytes.fromhex('021c081c') and A[q+6]==trp and A[q+7]==0x21 and A[q+8:q+10]==bytes.fromhex('1847')]
    try: r=g45pc.find_g5(A,ram,cand[0]); print(game,{k:(hex(v) if isinstance(v,int) else [hex(x) for x in v]) for k,v in r.items()})
    except SystemExit as e: print(game,'cand',[hex(x) for x in cand],e)
