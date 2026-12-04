import sys, os, json, struct, importlib.util
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('caps', os.path.join(here, '..', 'caps_gen4.py'))
caps = importlib.util.module_from_spec(spec)
spec.loader.exec_module(caps)
OUT = os.path.join(here, '..', 'out-caps')
NEITHER = {}
for line in open(os.path.join(OUT, 'SHA1SUMS')):
    if line.startswith('neither '):
        sha, path = line.split()[1], line.split()[2]
        NEITHER[os.path.basename(os.path.dirname(path)) + '/' + os.path.basename(path)] = path
allrows = []
bad = 0
for g in ['Diamond', 'Pearl', 'Platinum', 'HeartGold', 'SoulSilver']:
    rows = json.load(open(os.path.join(OUT, g, 'signatures-both.json')))
    neither = [p for p in NEITHER.values() if g.lower() in os.path.basename(p).lower()][0]
    roms = {'neither': open(neither, 'rb').read()}
    for t in ('both', 'level', 'ev'):
        roms[t] = open(os.path.join(OUT, g, '%s_UnNerf_Postgame.caps-%s.nds' % (g, t)), 'rb').read()
    for r in rows:
        r['game'] = g + ' (USA)' + (' Rev 5' if g in ('Diamond', 'Pearl') else '')
        if g == 'Platinum':
            r['revision'] = 'rev 1 (Un-Nerf Full q4c and its post-game builds)'
        for t, d in roms.items():
            want_patched = (t == 'both') or (t == 'level' and r['block'] == 'LEVEL255') or (t == 'ev' and r['block'] == 'EVTOTAL')
            n = len(r['retail_hex']) // 2
            if r['where'].startswith('romfs'):
                path = r['where'].split()[1].rstrip(',')
                fid = caps.fnt_id(d, path)
                s, e = caps.file_range(d, fid)
                cur = d[s + 0x1C:s + 0x1C + n].hex()
                if want_patched:
                    head, btnf, files = caps.narc_parse(d[s:e])
                    for k, f in enumerate(files):
                        v = struct.unpack('<256I', f)
                        if any(v[i] > v[i + 1] for i in range(1, 255)) or v[100] != caps.curve_exp(caps.CURVES[k], 100):
                            print('BAD table', g, t, k); bad += 1
            else:
                reg = r['where'].split()[0]
                m = caps.load(d, reg)
                a = int(r['ram'], 16)
                cur = bytes(m['data'][a - m['ram']:a - m['ram'] + n]).hex()
                if isinstance(r['offset'], int):
                    if d[r['offset']:r['offset'] + n].hex() != cur:
                        print('BAD offset', g, t, r['where']); bad += 1
            exp = r['patched_hex'] if want_patched else r['retail_hex']
            if cur != exp:
                print('BAD', g, t, r['block'], r['where'], cur, exp); bad += 1
        allrows.append({k: r[k] for k in ('game', 'revision', 'block', 'where', 'offset', 'retail_hex', 'patched_hex')} | ({'ram': r['ram']} if 'ram' in r else {}))
json.dump(allrows, open(os.path.join(here, '..', 'caps-signatures.json'), 'w'), indent=1)
print('rows', len(allrows), 'bad', bad)
