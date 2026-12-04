import sys, UnityPy
env = UnityPy.load(sys.argv[1])
for o in env.objects:
    if o.type.name == 'MonoBehaviour':
        d = o.read()
        try:
            t = o.read_typetree()
            print(d.name, o.path_id, {k:(len(v) if isinstance(v,list) else '') for k,v in t.items() if isinstance(v,list)})
        except Exception as e:
            print(d.name, 'ERR', e)
