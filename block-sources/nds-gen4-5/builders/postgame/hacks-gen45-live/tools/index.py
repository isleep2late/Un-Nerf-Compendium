"""Lane K4: index.json, merged caps-signatures.json, and the POOL == lane H1 check (full builds and every add-on by SHA-1)."""
import json, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H1 = os.path.join(HERE, '..', 'hacks-gen45-h1', 'out-h1')
KEYS = ['frp+pieces', 'frp'] + [k + s for k in ('bb2r', 'bb2r-evless', 'vw2r', 'vw2r-evless') for s in ('+pieces', '')]
idx, rows, lines, bad = {}, [], [], 0
for k in KEYS:
    h = json.load(open(os.path.join(H1, k, 'addons.json')))
    e = {}
    for src in ('live', 'pool'):
        a = json.load(open(os.path.join(HERE, 'out-' + src, k, 'addons.json')))
        fails = [p for p in a['proofs'] if p['same_as_build'] is False and not p['kind'].startswith('pair (')]
        e[src] = dict(dir='out-%s/%s' % (src, k), full_build=a['full_build'], full_build_sha1=a['full_build_sha1'],
                      addons=len(a['addons']), proofs=len(a['proofs']), fail=len(fails), pad_base_to=a.get('pad_base_to'))
        if src == 'pool':
            same_full = a['full_build_sha1'] == h['full_build_sha1']
            hb = {x['block']: x['sha1'] for x in h['addons']}
            same_add = sorted(hb.values()) == sorted(x['sha1'] for x in a['addons']) and \
                all(hb.get(x['block']) == x['sha1'] for x in a['addons'])
            e['pool']['equals_h1'] = dict(full=same_full, addons=same_add)
            bad += (not same_full) + (not same_add)
        rows += json.load(open(os.path.join(HERE, 'out-' + src, k, 'caps-signatures.json'))) if src == 'live' else []
        bad += len(fails)
    e['live_table'] = json.load(open(os.path.join(HERE, 'out-live', k, 'addons.json')))['live_table']['file']
    idx[k] = e
    lines.append('%-20s LIVE %s (%d add-ons, %d proofs, %d FAIL)  POOL %s = H1 full %s, add-ons %s' % (
        k, e['live']['full_build_sha1'][:12], e['live']['addons'], e['live']['proofs'], e['live']['fail'],
        e['pool']['full_build_sha1'][:12], e['pool']['equals_h1']['full'], e['pool']['equals_h1']['addons']))
json.dump(dict(lane='K4-gen45-hacks-live-and-ai-fix', status='UNTESTED DRAFT (build gate only)', default='live', keys=idx),
          open(os.path.join(HERE, 'index.json'), 'w'), indent=1)
json.dump(rows, open(os.path.join(HERE, 'caps-signatures.json'), 'w'), indent=1)
lines.append('merged caps-signatures.json: %d rows (%d LIVE-only)' % (len(rows), sum(1 for r in rows if r.get('variant') == 'LIVE')))
lines.append('INDEX %s' % ('PASS' if not bad else 'FAIL %d' % bad))
open(os.path.join(HERE, 'logs', 'index.txt'), 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
