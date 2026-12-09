import os, sys, json, hashlib, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unify as U
SU, T = U.SU, U.T

NAMES = {'scarlet': 'Pokemon Scarlet', 'violet': 'Pokemon Violet', 'legends-arceus': 'Pokemon Legends: Arceus'}


def mod_set(lines):
    return hashlib.sha256(b'\n'.join(sorted(l.encode('utf-8') for l in lines))).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', required=True)
    ap.add_argument('--tid', required=True)
    ap.add_argument('--ver', required=True)
    ap.add_argument('--extract', required=True)
    ap.add_argument('--clean')
    ap.add_argument('--root', required=True)
    ap.add_argument('--recipes', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--tag', default='unify-20261208')
    a = ap.parse_args()
    m = json.load(open(os.path.join(a.root, a.tid, 'MANIFEST.json')))
    pre = f'atmosphere/contents/{a.tid}/'
    entries, files, lines, sums = {}, [], [], []
    for target, r in sorted(m['romfs'].items()):
        if r['kind'] == 'trpfd-loose':
            rule = json.load(open(os.path.join(a.root, a.tid, r['path'])))
            b = T.loose(open(os.path.join(a.extract, target), 'rb').read(), [int(h, 16) for h in rule['loose']])
        else:
            src = os.path.join(a.clean, target[len('romfs/'):]) if r.get('container') else os.path.join(a.extract, target)
            b = SU.bps_apply(open(os.path.join(a.root, a.tid, r['path']), 'rb').read(), open(src, 'rb').read())
        assert SU.sha1(b) == r['result_sha1'], target
        entries[pre + target] = b
        files.append({'path': target, 'sha1': SU.sha1(b), 'sha256': SU.sha256(b), 'size': len(b)})
        lines.append('%s\t%d\t%s' % (target, len(b), SU.sha256(b)))
        sums.append(f'{SU.sha1(b)}  {a.game}/{pre}{target}')
    os.makedirs(a.out, exist_ok=True)
    zn = f'is2l-{a.game}-{a.ver}-{a.tag}.zip'
    zp = os.path.join(a.out, zn)
    if os.path.exists(zp):
        raise SystemExit('refusing an existing zip')
    zb = SU.zip_bytes(entries)
    open(zp, 'wb').write(zb)
    sums.append(f'{SU.sha1(zb)}  {zn}')
    rb = open(os.path.join(a.recipes, m['recipe']['name']), 'rb').read()
    row = {'package': a.tag, 'key': a.game, 'game': NAMES[a.game], 'platform': 'switch', 'titleId': a.tid, 'baseUpdate': a.ver,
           'zip': {'name': zn, 'sha1': SU.sha1(zb), 'sha256': SU.sha256(zb), 'size': len(zb)},
           'modSet': mod_set(lines), 'files': files, 'draft': True, 'published_in': None,
           'recipe': {'name': m['recipe']['name'], 'path': f'switch-recipes/{a.tag}/{m["recipe"]["name"]}', 'sha1': SU.sha1(rb),
                      'sha256': SU.sha256(rb), 'size': len(rb)}}
    open(os.path.join(a.out, f'SHA1SUMS-{a.game}'), 'w').write('\n'.join(sorted(sums)) + '\n')
    json.dump(row, open(os.path.join(a.out, f'row-{a.game}.json'), 'w'), indent=1)
    print(a.game, zn, row['zip']['sha1'], row['recipe']['sha1'], len(files))


if __name__ == '__main__':
    main()
