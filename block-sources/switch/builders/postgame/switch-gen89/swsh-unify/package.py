import os, sys, json, hashlib, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unify as U

NAMES = {'sword': 'Pokemon Sword', 'shield': 'Pokemon Shield'}


def mod_set(lines):
    return hashlib.sha256(b'\n'.join(sorted(l.encode('utf-8') for l in lines))).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--extract', required=True)
    ap.add_argument('--root', required=True)
    ap.add_argument('--recipes', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--tag', default='unify-20261208')
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit('refusing an existing folder')
    rows, sums = [], []
    for g, t in U.GAMES.items():
        m = json.load(open(os.path.join(a.root, t['tid'], 'MANIFEST.json')))
        pre = f'atmosphere/contents/{t["tid"]}/'
        entries, files, lines = {}, [], []
        for target, r in sorted(m['romfs'].items()):
            b = open(os.path.join(a.root, t['tid'], r['path']), 'rb').read()
            if r['kind'] == 'bps':
                b = U.bps_apply(b, open(os.path.join(a.extract, g, target), 'rb').read())
            assert U.sha1(b) == r['result_sha1']
            p = os.path.join(a.out, g, pre + target)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'wb').write(b)
            entries[pre + target] = b
            sums.append(f'{U.sha1(b)}  {g}/{pre}{target}')
            files.append({'path': target, 'sha1': U.sha1(b), 'sha256': U.sha256(b), 'size': len(b)})
            lines.append('%s\t%d\t%s' % (target, len(b), U.sha256(b)))
        zn = f'is2l-{g}-1.3.1-{a.tag}.zip'
        zb = U.zip_bytes(entries)
        open(os.path.join(a.out, zn), 'wb').write(zb)
        sums.append(f'{U.sha1(zb)}  {zn}')
        rb = open(os.path.join(a.recipes, m['recipe']['name']), 'rb').read()
        rows.append({'package': a.tag, 'key': g, 'game': NAMES[g], 'platform': 'switch', 'titleId': t['tid'], 'baseUpdate': '1.3.1',
                     'zip': {'name': zn, 'sha1': U.sha1(zb), 'sha256': U.sha256(zb), 'size': len(zb)},
                     'modSet': mod_set(lines), 'files': files, 'draft': True, 'published_in': None,
                     'recipe': {'name': m['recipe']['name'], 'path': f'switch-recipes/{a.tag}/{m["recipe"]["name"]}', 'sha1': U.sha1(rb),
                                'sha256': U.sha256(rb), 'size': len(rb)}})
    open(os.path.join(a.out, 'SHA1SUMS'), 'w').write('\n'.join(sorted(sums)) + '\n')
    json.dump(rows, open(os.path.join(a.out, 'switch-mods-rows.json'), 'w'), indent=1)
    for r in rows:
        print(r['key'], r['zip']['name'], r['zip']['sha1'], r['recipe']['sha1'], len(r['files']))


if __name__ == '__main__':
    main()
