#!/usr/bin/env python3
"""Lane R8c gate for Gen 4 hacks: all-blocks build, add-ons (singles, combined, pairs, full set, both orders), proofs,
signature rows at the hack's own addresses. Run through results-logs/slot2.sh. Writes out-r8c/<hack>/ (new folder)."""
import json, os, struct, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
R8C = '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/r8c-hacks45'   # lane R8c's folder: its bases are read, never written
sys.path.insert(0, HERE)
import h1_gen4 as R
B = R.B
sys.path.insert(0, os.path.join(R.PG, 'e2-gen45', 'gen4'))
import gate_gen4 as E2G
from gate7 import run_gate
from addons import sha1

BASES = {
    'frp': (R8C + '/roms/frp-un.nds', 'FRP2.0_UnNerf',
            "/home/gyarados/AI/Games/Pokemon/Pokemon ROMs/Unnerfed Hacks/Pokemon Following Renegade Platinum (v2.0) [Platinum] [Un-Nerf UNTESTED].nds"),
    'frp+pieces': (R8C + '/base/frp-un+pieces.nds', 'FRP2.0_UnNerf_Pieces',
                   'base/frp-un+pieces.nds (r8c_base4.py over the Un-Nerf build above; base/frp-pieces.over-UnNerf.bps)'),
}
ALL = list(R.BLOCKS)
REQ = {'FACILITY255': ['LEVEL255']}


def main():
    keys = sys.argv[1:] or list(BASES)
    logf = open(os.path.join(HERE, 'logs', 'gate4-h1-%s.log' % '-'.join(keys)), 'w')

    def log(s):
        line = time.strftime('%H:%M:%S ') + s
        print(line)
        logf.write(line + '\n')
        logf.flush()
    for key in keys:
        rel, stem, origin = BASES[key]
        stem = stem + '_H1'
        src = open(os.path.join(HERE, rel), 'rb').read()
        code, g, gj, name, _ = R.HACKS[key]
        outdir = os.path.join(HERE, 'out-h1', key)
        if os.path.exists(os.path.join(outdir, 'addons.json')):
            raise SystemExit('%s exists; never overwrite an earlier build' % outdir)
        os.makedirs(outdir, exist_ok=True)
        res = run_gate(name, None, src, lambda s, b: R.build(s, b, key)[0], ALL, REQ, outdir, stem, log)
        res['stem'] = stem
        full, info = R.build(src, ALL, key)
        if sha1(full) != res['full_sha1']:
            raise SystemExit('full build is not deterministic')
        res['full_end'] = info['full_end']
        open(os.path.join(outdir, stem + '.h1-all.nds'), 'wb').write(full)
        revision = 'hack-%s (rev %d)' % (key, src[0x1E])
        # round 6 rows (LEVEL255, EVTOTAL) at the hack's own addresses, from the relocated site list
        saved = B.C6.SITES[R.C6KEY[g]]['sites']
        B.C6.SITES[R.C6KEY[g]]['sites'] = info['sites']
        try:
            rows6 = B.C6.signature_rows(bytearray(src), R.C6KEY[g], name, revision, ['LEVEL255', 'EVTOTAL'])
        finally:
            B.C6.SITES[R.C6KEY[g]]['sites'] = saved
        sigs = {(r['site']): r for r in info['sigloc']}
        for r, s in zip([x for x in rows6 if x.get('ram')], info['sites']):
            r['signature'] = sigs[s[1]]['signature']
            r['retail_ram'] = sigs[s[1]]['retail_ram']
        rows = rows6 + E2G.sig_rows(src, full, info, name, revision)
        for r in rows:
            r['hack'] = key
        json.dump(rows, open(os.path.join(outdir, 'caps-signatures.json'), 'w'), indent=1)
        json.dump(info['sigloc'], open(os.path.join(outdir, 'sigloc.json'), 'w'), indent=1)
        aj = dict(game=name, hack=key, revision=revision, base_build=origin, base_build_sha1=sha1(src),
                  full_build=stem + '.h1-all.nds', full_build_sha1=res['full_sha1'],
                  apply_rule='positional BPS; stack in any order; skip source/target CRC when stacking',
                  addons=res['addons'], proofs=res['proofs'], builds=res['cache'])
        json.dump(aj, open(os.path.join(outdir, 'addons.json'), 'w'), indent=1)
        E2G.readme(name, origin, sha1(src), res, info, rows, outdir)
        p = os.path.join(outdir, 'README.md')
        txt = open(p).read().split('\n')
        txt[0] = 'UNTESTED DRAFT (2026-12-02, lane H1 over lane R8c + lane R8a): built and applied to copies only; nobody has played it.'
        txt = txt[:2] + ['Hack: %s. Source: `../../h1_gen4.py` (BLOCKS list at the top) over lane E2\'s `blocks_gen4.py`/`e2gen4.py`. '
                         'Round 6 code sites are found by masked signature in the hack (`sigloc.json`: reference address, hack address, '
                         'signature with `??` for masked BL/pointer bytes); E2 facility sites by E2\'s own patterns; REMATCH hooks by script search.' % name, ''] + txt[2:]
        open(p, 'w').write('\n'.join(txt))
        with open(os.path.join(outdir, 'SHA1SUMS'), 'w') as f:
            for fn in sorted(os.listdir(outdir)):
                if fn != 'SHA1SUMS':
                    f.write('%s  %s\n' % (sha1(open(os.path.join(outdir, fn), 'rb').read()), fn))
        fails = [p for p in res['proofs'] if p['same_as_build'] is False and not p['kind'].startswith('pair (')]
        log('%s: %d add-ons, %d proofs, %d FAIL, conflicts %s' % (key, len(res['addons']), len(res['proofs']), len(fails), res['conflicts']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
