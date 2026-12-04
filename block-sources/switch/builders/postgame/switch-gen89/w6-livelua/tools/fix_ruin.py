# Fix the four Ruin ability ids (PKHeX Ability enum: Vessel 284, Sword 285, Tablets 286, Beads 287) in the lane's copy of the baked SV tables.
import json, sys, os
RUIN = {'Vessel of Ruin': 284, 'Sword of Ruin': 285, 'Tablets of Ruin': 286, 'Beads of Ruin': 287}
d = sys.argv[1]; n = 0
def walk(o):
    global n
    if isinstance(o, dict):
        if o.get('name') in RUIN and 'id' in o and o['id'] != RUIN[o['name']]:
            o['id'] = RUIN[o['name']]; n += 1
        for v in o.values(): walk(v)
    elif isinstance(o, list):
        for v in o: walk(v)
for g in ('scarlet', 'violet'):
    for s in ('.json', '.tournament.json', '.tera.json'):
        p = os.path.join(d, g + s); j = json.load(open(p)); before = n; walk(j)
        json.dump(j, open(p, 'w'), indent=1, ensure_ascii=False); print(p, n - before, 'ids changed')
