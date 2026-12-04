"""Which TrainerIDs are referenced anywhere (scripts, placement, rematch table, tower)? Prints unreferenced ids."""
import sys, re, json, glob, UnityPy
B = '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/bdsp-q8'
dump = open(B + '/il2cpp/bd/dump.cs', encoding='utf-8', errors='replace').read()
i = dump.index('public enum TrainerID '); j = dump.index('}', i)
enum = {m.group(1): int(m.group(2)) for m in re.finditer(r'public const TrainerID (\w+) = (-?\d+);', dump[i:j])}
used = {}
for f in glob.glob(B + '/evparsed/bd/*.ev') + glob.glob(B + '/evparsed/sp/*.ev'):
    for line in open(f):
        for s in re.findall(r"'([A-Z0-9_]+)'", line):
            if s in enum: used.setdefault(enum[s], set()).add('ev')
        m = re.search(r'_TRAINER_BTL_SET\((\d+), (\d+)\)', line)
        if m:
            for v in m.groups(): used.setdefault(int(v), set()).add('ev-num')
env = UnityPy.load(B + '/extract/bd/romfs/Data/StreamingAssets/AssetAssistant/Dpr/masterdatas')
for o in env.objects:
    if o.type.name != 'MonoBehaviour': continue
    d = o.read()
    if d.name.startswith('PlaceData_'):
        for r in o.read_typetree().get('Data', []):
            if r.get('TrainerID'): used.setdefault(r['TrainerID'], set()).add('place')
    if d.name == 'TrainerTable':
        t = o.read_typetree()
        for r in t['TrainerRematch']:
            for k, v in r.items(): used.setdefault(v, set()).add('rematch')
names = {v: k for k, v in enum.items()}
free = [i for i in range(1, 707) if i not in used]
print('referenced', len([i for i in used if 0 < i < 707]), 'unreferenced', len(free))
print(json.dumps([(i, names.get(i)) for i in free]))
