import sys, os, json, ndspy.rom, ndspy.codeCompression
rom=ndspy.rom.NintendoDSRom.fromFile(sys.argv[1]); out=sys.argv[2]; os.makedirs(out,exist_ok=True)
a9=ndspy.codeCompression.decompress(rom.arm9)
open(out+'/arm9.bin','wb').write(a9)
meta={'arm9':rom.arm9RamAddress,'ov':{}}
for i,o in rom.loadArm9Overlays().items():
    open(out+'/ov%03d.bin'%i,'wb').write(o.data); meta['ov'][i]=o.ramAddress
json.dump(meta,open(out+'/meta.json','w'))
print(len(a9), len(meta['ov']))
