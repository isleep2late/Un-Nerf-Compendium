"""msgfind <english bundle> <regex on label or text>...: print label -> plain text for matching message rows."""
import sys, re, UnityPy
env = UnityPy.load(sys.argv[1]); pats = [re.compile(p) for p in sys.argv[2:]]
for o in env.objects:
    if o.type.name != 'MonoBehaviour': continue
    d = o.read(); t = o.read_typetree()
    for row in t.get('labelDataArray', []):
        txt = ' '.join(w.get('str', '') for wd in row.get('wordDataArray', []) for w in [wd])
        lab = '%s%%%s' % (d.name.replace('english_', ''), row['labelName'])
        if any(p.search(lab) or p.search(txt) for p in pats):
            print(lab, '|', txt[:200])
