import os, sys, struct
HERE=os.path.dirname(os.path.abspath(__file__)); PG=os.path.join(HERE,'..','..')
sys.path.insert(0,HERE)
import g45pc
sys.path.insert(0, os.path.join(PG,'blocks7-gen4','tools')); sys.path.insert(0, os.path.join(PG,'caps-gen4'))
import caps_gen4 as C6
B4={'Diamond':'dp/build-q4/Diamond_UnNerf_Postgame.nds','Pearl':'dp/build-q4/Pearl_UnNerf_Postgame.nds','Platinum':'platinum/out-q4c/Platinum_UnNerf_Postgame.nds','HeartGold':'hgss/out-q4/heartgold-unnerf-postgame-UNTESTED.nds','SoulSilver':'hgss/out-q4/soulsilver-unnerf-postgame-UNTESTED.nds'}
def wrappers(A,ram):
    out=[]
    for q in range(0,len(A)-10,2):
        if A[q+1]==0x4B and A[q+2:q+6]==bytes.fromhex('021c081c') and A[q+7]==0x21 and A[q+8:q+10]==bytes.fromhex('1847'):
            out.append(ram+q)
    return out
for g,p in B4.items():
    d=bytearray(open(os.path.join(PG,p),'rb').read()); a=C6.load(d,'arm9'); A=bytes(a['data']); ram=a['ram']
    res=None
    for w in wrappers(A,ram):
        try: res=g45pc.find_g4(A,ram,w); break
        except SystemExit as e: last=e
    print(g, {k:(hex(v) if isinstance(v,int) else [hex(x) for x in v]) for k,v in res.items()} if res else last)
