"""Proof for evpatch: (1) its disassembly equals ev-as ev_parse for every label of every script ev_parse could read
(commands with no args aside), (2) a load/save with no change gives the same typetrees for every object."""
import sys, os, glob, json, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import evpatch
src, parsed, tmp = sys.argv[1], sys.argv[2], sys.argv[3]
b = evpatch.Bundle(src)
ok = bad = 0
for f in sorted(glob.glob(parsed + '/*.ev')):
    name = os.path.basename(f)[:-3]
    if name not in b.objs: continue
    ref = {}; cur = None
    for line in open(f):
        line = line.rstrip('\n')
        if not line: continue
        if not line.startswith('\t'):
            cur = line[:-1]; ref[cur] = []
        else:
            ref[cur].append(line.strip())
    s = b.script(name)
    for lab in s.labels():
        mine = [l for l in s.listing(lab) if l != '<empty>']
        if lab in ref and mine == ref[lab]: ok += 1
        else: bad += 1
b.trees.clear()
b.save(tmp)
b2 = evpatch.Bundle(tmp); b1 = evpatch.Bundle(src)
same = sum(1 for n in b1.objs if json.dumps(b1.objs[n].read_typetree(), sort_keys=True) == json.dumps(b2.objs[n].read_typetree(), sort_keys=True))
print(json.dumps({'labels_match_ev_parse': ok, 'labels_differ': bad, 'objects': len(b1.objs), 'objects_identical_after_resave': same}))
