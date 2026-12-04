import sys, json, UnityPy
env = UnityPy.load(sys.argv[1]); want = set(sys.argv[3:])
for o in env.objects:
    if o.type.name == 'MonoBehaviour':
        d = o.read()
        if d.name in want:
            json.dump(o.read_typetree(), open(f"{sys.argv[2]}/{d.name}.json", 'w'), indent=0, ensure_ascii=False)
