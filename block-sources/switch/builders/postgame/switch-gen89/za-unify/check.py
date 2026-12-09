import os, sys, json, subprocess, tempfile, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fbr, trig, za_data as ZD

FLATC = os.environ.get('FLATC', os.path.expanduser('~/.nuget/packages/flatsharp.compiler/7.9.0/tools/net6.0/flatc/linux/flatc'))


def flatc_json(bfbs, data, tmp, name):
    p = os.path.join(tmp, name + '.bin')
    open(p, 'wb').write(data)
    subprocess.run([FLATC, '--json', '--raw-binary', '--strict-json', '-o', tmp, bfbs, '--', p], check=True, capture_output=True)
    return json.load(open(os.path.join(tmp, name + '.json')))


def main():
    out, clean = sys.argv[1], sys.argv[2]
    man = json.load(open(os.path.join(out, '0100F43008C44000', 'MANIFEST.json')))
    blocks = man['blocks']
    n = 0
    built = os.path.join(out, 'built-romfs')

    def rd(t, root=built):
        return open(os.path.join(root, t), 'rb').read()

    def cl(t):
        return open(os.path.join(clean, t[len('romfs/'):]), 'rb').read()

    for t, e in man['romfs'].items():
        if e['kind'] != 'bps':
            continue
        assert hashlib.sha1(rd(t)).hexdigest() == e['result_sha1']
        assert hashlib.sha1(cl(t)).hexdigest() == e['source_sha1']
        n += 2
    with tempfile.TemporaryDirectory() as tmp:
        if ZD.P_TRD in man['romfs']:
            bf = os.path.join(clean, ZD.P_TRD[len('romfs/'):-4] + '.bfbs')
            a = flatc_json(bf, rd(ZD.P_TRD), tmp, 'new')
            b = flatc_json(bf, cl(ZD.P_TRD), tmp, 'old')
            assert [t['trid'] for t in a['values']] == [t['trid'] for t in b['values']]
            for x, y in zip(a['values'], b['values']):
                trid = x['trid']
                fac = ZD.is_facility(trid)
                tier = ZD.rematch_tier(trid)
                ps = [(x.get('poke%d' % i) or {}, y.get('poke%d' % i) or {}) for i in range(1, 7)]
                live = [(p, q) for p, q in ps if q.get('devId')]
                assert len([p for p, q in ps if p.get('devId')]) == len(live)
                for p, q in live:
                    lv = p['level']
                    if fac and 'FACILITY255' in blocks:
                        assert lv == 255
                    elif tier and 'REMATCH' in blocks:
                        assert lv == ZD.REMATCH_LEVELS[tier]
                    else:
                        assert lv == q['level']
                    if fac and 'FACILITYHACKMONS' in blocks:
                        assert all(p['waza%d' % k].get('wazaId') for k in range(1, 5))
                        assert len({p['waza%d' % k]['wazaId'] for k in range(1, 5)}) == 4
                    else:
                        assert p['devId'] == q['devId'] and [p['waza%d' % k] for k in range(1, 5)] == [q['waza%d' % k] for k in range(1, 5)]
                    n += 3
                if not fac and not tier:
                    assert x == y
                    n += 1
        if ZD.P_PKD in man['romfs']:
            bf = os.path.join(clean, ZD.P_PKD[len('romfs/'):-4] + '.bfbs')
            a = flatc_json(bf, rd(ZD.P_PKD), tmp, 'pnew')
            b = flatc_json(bf, cl(ZD.P_PKD), tmp, 'pold')
            gifts = man['notes']['pcevents']['gifts']
            ids = {e['id']: e for v in a['values'] for e in v['root']}
            old = [e for v in b['values'] for e in v['root']]
            assert all(ids[e['id']] == e for e in old)
            assert len(ids) == len(old) + len(gifts)
            for g in gifts:
                e = ids[g['id']]
                assert e['devNo'] == g['species'] and e.get('formNo', 0) == g['form'] and e['minLevel'] == e['maxLevel'] == g['level']
                n += 1
            trs = trig.parse(rd(ZD.P_TRG))
            olds = trig.parse(cl(ZD.P_TRG))
            assert len(trs) == len(olds)
            ladies = {x['npc']: x['center'] for x in man['notes']['pcevents']['ladies']}
            seen = 0
            for t, o in zip(trs, olds):
                if t['type'] == 1 and t['args'] and t['args'][0] in ladies and len(t['seqs']) != len(o['seqs']):
                    k = len(gifts)
                    assert t['seqs'][k:] == o['seqs'] and len(t['seqs']) == k + len(o['seqs'])
                    for sq, g in zip(t['seqs'], gifts):
                        cm = sq['cmds'][0]
                        assert cm[0]['args'] == ['PokemonCenterEvent', ladies[t['args'][0]]]
                        assert cm[2]['type'] == 10 and cm[2]['args'][0] == g['id']
                        assert cm[3]['args'] == [g['flag'], 'TRUE']
                        assert [c[0]['name'] for c in sq['conds']] == ['phase_condition', 'flag_condition', 'add_item_whole_condition']
                        assert sq['conds'][1][0]['args'] == [g['flag']] and sq['conds'][1][0]['op'] == 2
                        n += 5
                    seen += 1
                else:
                    assert t == o
                    n += 1
            assert seen == len(ladies)
            assert len({g['flag'] for g in gifts}) == len(gifts)
    print(json.dumps({'checks': n, 'failures': 0, 'blocks': blocks}))


if __name__ == '__main__':
    main()
