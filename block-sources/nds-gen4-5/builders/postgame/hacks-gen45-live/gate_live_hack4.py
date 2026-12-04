#!/usr/bin/env python3
"""Lane K4 gate for Following Renegade Platinum, copy of lane H1's gate_h1_gen4.py with the LIVE/POOL source switch
(usage: gate_live_hack4.py LIVE|POOL [keys]): all-blocks build, add-ons, proofs, signature rows at the hack's own addresses
(+ the LIVE rows, lane W3's shape). Run through results-logs/slot2.sh. Writes out-live/<key>/ or out-pool/<key>/."""
import json, os, struct, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
R8C = '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/r8c-hacks45'   # lane R8c's folder: its bases are read, never written
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'gen4'))
import live_hack4 as LV
R = LV.H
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


SRC = ['LIVE']
SOURCE_NOTE = ('REMATCH and FACILITYHACKMONS have a sub-switch SOURCE in hacks-gen45-live/gen4/live_hack4.py: LIVE (default) generates '
               'each team/set in the game when it is read, from a table built from the hack\'s own data; POOL is the baked tables (lane H1 build, byte for byte)')


def live_rows(src, full, info, gname, revision):
    rows = []
    for reg, addr, old, new, what, blk in info['live']['edits']:
        m = B.C6.load(bytearray(src), reg)
        mf = B.C6.load(bytearray(full), reg)
        o = addr - m['ram']
        if bytes(m['data'][o:o + 4]).hex() != old or bytes(mf['data'][o:o + 4]).hex() != new:
            raise SystemExit('LIVE row %08X does not read back' % addr)
        off = 'ram:%08X' % addr if m['comp'] else m['off'] + o
        rows.append(dict(game=gname, revision=revision, block=blk, variant='LIVE',
                         where='%s RAM 0x%08X (%s)%s' % (reg, addr, what, '' if m['comp'] else '; ROM file offset is the offset field'),
                         offset=off, retail_hex=old, patched_hex=new, ram='0x%08X' % addr))
    c = info['cave']
    for name in ('lg_hook', 'lg_generate', 'lg_table'):
        ad = info['live']['syms'][name]
        for blk in ('REMATCH', 'FACILITYHACKMONS'):
            rows.append(dict(game=gname, revision=revision, block=blk, variant='LIVE',
                             where='ITCM RAM 0x%08X (LIVE %s in the code cave, copied from the ARM9 ITCM autoload block)' % (ad, name),
                             offset='ram:%08X' % ad, retail_hex='', patched_hex=info['cave_blob'][ad - c['cave']:ad - c['cave'] + 8].hex(),
                             ram='0x%08X' % ad))
    return rows


def main():
    SRC[0] = sys.argv[1]
    assert SRC[0] in ('LIVE', 'POOL')
    keys = sys.argv[2:] or list(BASES)
    logf = open(os.path.join(HERE, 'logs', 'gate4-%s-%s.log' % (SRC[0].lower(), '-'.join(keys))), 'w')

    def log(s):
        line = time.strftime('%H:%M:%S ') + s
        print(line)
        logf.write(line + '\n')
        logf.flush()
    for key in keys:
        rel, stem, origin = BASES[key]
        stem = stem + '_K4' + SRC[0][0]
        src = open(os.path.join(HERE, rel), 'rb').read()
        code, g, gj, name, _ = R.HACKS[key]
        outdir = os.path.join(HERE, 'out-' + SRC[0].lower(), key)
        if os.path.exists(os.path.join(outdir, 'addons.json')):
            raise SystemExit('%s exists; never overwrite an earlier build' % outdir)
        os.makedirs(outdir, exist_ok=True)
        res = run_gate(name, None, src, lambda s, b: LV.build(s, b, key, SRC[0])[0], ALL, REQ, outdir, stem, log)
        res['stem'] = stem
        full, info = LV.build(src, ALL, key, SRC[0])
        if sha1(full) != res['full_sha1']:
            raise SystemExit('full build is not deterministic')
        res['full_end'] = info['full_end']
        open(os.path.join(outdir, stem + '.%s-all.nds' % SRC[0].lower()), 'wb').write(full)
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
            r['variant'] = 'LIVE,POOL'
        if SRC[0] == 'LIVE':
            rows += [dict(r, hack=key) for r in live_rows(src, full, info, name, revision)]
        json.dump(rows, open(os.path.join(outdir, 'caps-signatures.json'), 'w'), indent=1)
        json.dump(info['sigloc'], open(os.path.join(outdir, 'sigloc.json'), 'w'), indent=1)
        aj = dict(game=name, hack=key, revision=revision, source=SRC[0], source_switch=SOURCE_NOTE, base_build=origin, base_build_sha1=sha1(src),
                  full_build=stem + '.%s-all.nds' % SRC[0].lower(), full_build_sha1=res['full_sha1'],
                  apply_rule='positional BPS; stack in any order; skip source/target CRC when stacking',
                  addons=res['addons'], proofs=res['proofs'], builds=res['cache'])
        if SRC[0] == 'LIVE':
            aj['live_table'] = dict(file=os.path.relpath(info['live']['table'], HERE), sha1=sha1(open(info['live']['table'], 'rb').read()),
                                    source=info['live']['table_report'])
        json.dump(aj, open(os.path.join(outdir, 'addons.json'), 'w'), indent=1)
        E2G.readme(name, origin, sha1(src), res, info, rows, outdir)
        p = os.path.join(outdir, 'README.md')
        txt = open(p).read().split('\n')
        txt[0] = 'UNTESTED DRAFT (2026-12-02, lane K4, source %s, over lane H1 / R8c / R8a / E2 and lane W3\'s LIVE wiring): built and applied to copies only; nobody has played it.' % SRC[0]
        txt = [x.replace('.e2-all.nds', '.%s-all.nds' % SRC[0].lower()) for x in txt]
        A = ['', '## Source switch (LIVE / POOL)', '- ' + SOURCE_NOTE + '.',
             '- This folder: **%s**. The other variant: `../../out-%s/%s/`.' % (SRC[0], 'pool' if SRC[0] == 'LIVE' else 'live', key)]
        if SRC[0] == 'LIVE':
            lv = info['live']
            tr = lv['table_report']
            A += ['- Table: `%s` (%d bytes), built from this hack ROM by `../../tools/gen_tables.py` build_rom(): %d types (%s), type chart %s; '
                  'species with hack stats/types/abilities/evolutions; %d moves from the ROM move data under their ROM names (%d replaced moves: %s).' % (
                      os.path.relpath(lv['table'], HERE), lv['sizes']['table'], len(tr['types']), ', '.join(tr['types'][-2:]), tr['chart'], tr['moves'],
                      len(tr['moves_renamed']), ', '.join('%d %s' % tuple(x) for x in tr['moves_renamed'])),
                  '- Cave (lane E2 ITCM cave, in every non-empty mix): lg_hook 0x%08X, lg_generate 0x%08X, lg_table 0x%08X, lg_ram 0x%08X; image %d bytes.' % (
                      lv['syms']['lg_hook'], lv['syms']['lg_generate'], lv['syms']['lg_table'], lv['syms']['lg_ram'], lv['sizes']['total']),
                  '- Sites (reader literal -> lg_hook): ' + '; '.join('%s 0x%08X [%s]' % (r, a, b) for r, a, o, n, w, b in lv['edits']) + '.',
                  '- Moved for the larger ARM9 (fixed slot after the moved overlay table, every non-empty mix): ' +
                  (', '.join('file %d 0x%X -> 0x%X (%d bytes)' % m for m in lv['moved']) or 'nothing') + '; header used size 0x%X.' % lv['used_end'],
                  '- REMATCH ranges: ' + ', '.join('%s %d-%d type %s' % (r[3], r[0], r[1], 'mixed' if r[2] == 0xFF else r[2]) for r in lv['facts']['rem']) + '.',
                  '- LIVE limits: the set cache is in RAM (a reset mid-challenge regenerates the saved set numbers); link multi consoles generate independently: use POOL for link multi.']
        txt += A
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
