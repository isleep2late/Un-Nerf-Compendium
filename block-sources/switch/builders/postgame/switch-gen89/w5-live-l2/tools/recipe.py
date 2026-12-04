#!/usr/bin/env python3
"""recipe.py <out> <REMATCH=LIVE|POOL> <FACILITYHACKMONS=LIVE|POOL> - compose every game's all-blocks recipe from the
add-on folders with the chosen variant per block (UNTESTED DRAFT). Writes <out>/recipe-<R>-<F>/<game>/ + SHA1SUMS."""
import os, sys, json, shutil, hashlib
out = sys.argv[1]; V = dict(a.split('=') for a in sys.argv[2:])
dst = os.path.join(out, 'recipe-REMATCH_%s-FACILITYHACKMONS_%s' % (V['REMATCH'], V['FACILITYHACKMONS']))
assert not os.path.exists(dst)
res = {}
for g in sorted(os.listdir(os.path.join(out, 'layers'))):
    A = json.load(open(os.path.join(out, 'layers', g, 'addons.json')))
    singles, combos = [], []
    for e in A['addons']:
        if e.get('kind') != 'single add-on': combos.append(e); continue
        if 'variant' in e and e['variant'] != V.get(e['block'], 'LIVE'): continue
        singles.append(e)
    on = {e['block'] for e in singles}
    combos = [c for c in combos if set(c['block'].replace('COMBINED-', '').split('+')) <= on]
    combos.sort(key=lambda c: len(c['block'].split('+')))
    d = os.path.join(dst, g)
    for e in singles + combos:
        shutil.copytree(os.path.join(out, e['folder']), d, dirs_exist_ok=True, ignore=shutil.ignore_patterns('SHA1SUMS'))
    lines = []
    for dp, dn, fn in os.walk(d):
        for f in fn:
            p = os.path.join(dp, f); lines.append(f'{hashlib.sha1(open(p, "rb").read()).hexdigest()}  {os.path.relpath(p, d)}\n')
    s = ''.join(sorted(lines, key=lambda l: l[42:]))
    open(os.path.join(d, 'SHA1SUMS'), 'w').write(s)
    res[g] = hashlib.sha1(s.encode()).hexdigest()
json.dump(res, open(os.path.join(dst, 'trees.json'), 'w'), indent=1)
print(json.dumps(res))
