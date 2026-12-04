import sys; sys.argv=['x']; sys.path.insert(0,'/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/bdsp-q8/tools')
import evtool, UnityPy
env=UnityPy.load('/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/bdsp-q8/extract/bd/romfs/Data/StreamingAssets/AssetAssistant/Dpr/ev_script')
asm,labels=evtool.asm_files(['/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/bdsp-q8/evparsed/bd/d27r0101.ev'])
labels+=evtool.bundle_labels(env,set(asm))
for o in env.objects:
  if o.type.name!='MonoBehaviour': continue
  d=o.read()
  if d.name!='d27r0101': continue
  t=o.read_typetree(); u=evtool.convert('d27r0101',*asm['d27r0101'],labels)
  a=evtool.norm(t); b=evtool.norm(u)
  print(a[1]==b[1], len(a[2]), len(b[2]), a[2][:5], b[2][:5])
  for i,(x,y) in enumerate(zip(a[0],b[0])):
    if x!=y:
      for j,(c1,c2) in enumerate(zip(x,y)):
        if c1!=c2: print(a[1][i], j, c1, c2); break
      else: print(a[1][i], 'len', len(x), len(y))
