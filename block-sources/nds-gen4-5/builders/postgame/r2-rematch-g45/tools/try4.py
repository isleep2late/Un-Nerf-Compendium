import os, sys, time, hashlib
HERE=os.path.dirname(os.path.abspath(__file__)); LANE=os.path.join(HERE,'..')
sys.dont_write_bytecode=True
sys.path.insert(0,LANE); sys.path.insert(0,os.path.join(LANE,'..','w3-live45','gen4'))
import gate_live_gen4 as G, pc45
pc45.install_g4(G.LV, os.path.join(os.environ['TRYDIR'],'build4'))
G.R8.HERE=os.environ['TRYDIR']; G.B7.HERE=os.environ['TRYDIR']
game, source = sys.argv[1], sys.argv[2]
blocks = sys.argv[3].split(',') if len(sys.argv)>3 else G.ALL
src=open(os.path.join(G.PG,G.BASES[game][0]),'rb').read()
t=time.time(); d,info=G.LV.build(src,blocks,source)
print(game,source,blocks,hashlib.sha1(d).hexdigest(),'%.1fs'%(time.time()-t),'cave',info['cave'] and hex(info['cave']['cave']),info['cave'] and info['cave']['cave_size'])
print({k:hex(v) for k,v in pc45.LAST_PC['syms'].items() if k.startswith('pc_') or k.startswith('lg_')})
for e in pc45.LAST_PC['edits']: print(e[0],hex(e[1]),e[2],e[3])
open(os.path.join(os.environ['TRYDIR'],'%s-%s.nds'%(game,source)),'wb').write(d)
