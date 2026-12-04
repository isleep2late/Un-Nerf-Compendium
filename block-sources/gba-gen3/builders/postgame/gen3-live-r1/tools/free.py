import sys,os,glob
sys.path.insert(0,'/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-caps')
import caps
O='/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-caps/out-c1'
for g,G in caps.GAMES.items():
    roms=[caps.rd(G['clean'])]+[caps.rd(p) for p in G['bases'].values()]+[caps.rd(r) for (i,r) in G['postgame'].values()]
    roms+= [caps.rd(p) for p in glob.glob(O+'/both/'+g+'/*.gba')]
    c=G['cave']; 
    for lo,hi in [(c+0x2000,c+0xA000)]:
        ok=all(set(r[lo:hi])=={0xFF} for r in roms)
        print(g,hex(lo),hex(hi),ok,[len(r) for r in roms][:2])
    for v in {'fr':[0x40AB,0x40AC,0x40AD],'lg':[0x40AB,0x40AC,0x40AD],'ruby':[0x4077,0x4078,0x4079],'sapphire':[0x4077,0x4078,0x4079],'emerald':[0x40F7,0x40F8,0x40F9]}[g]:
        b=v.to_bytes(2,'little'); print('  var',hex(v),[r.count(bytes([0x16])+b)+r.count(bytes([0x21])+b)+r.count(bytes([0x19])+b) for r in roms])
