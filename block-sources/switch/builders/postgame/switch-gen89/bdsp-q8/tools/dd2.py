import sys, os
sys.path.insert(0, '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/bdsp-q8/tools')
import evpatch
B='/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/bdsp-q8'
b=evpatch.Bundle(B+'/extract/bd/romfs/Data/StreamingAssets/AssetAssistant/Dpr/ev_script')
import collections; diffs=collections.Counter(); n=0
for name in ['d27r0101','c03gym0101','c10r0113','c10r0103','d17r0104','common_scr']:
    ref={};cur=None
    for line in open(f'{B}/evparsed/bd/{name}.ev'):
        line=line.rstrip('\n')
        if not line: continue
        if not line.startswith('\t'): cur=line[:-1]; ref[cur]=[]
        else: ref[cur].append(line.strip())
    s=b.script(name)
    for lab in s.labels():
        mine=[l for l in s.listing(lab) if l!='<empty>']
        if mine!=ref.get(lab):
            for x,y in zip(mine,ref.get(lab,[])):
                if x!=y: diffs[(x[:60],y[:60])]+=1; break
            else: diffs[('len',len(mine),len(ref.get(lab,[])))]+=1
for k,v in diffs.most_common(12): print(v,k)
