#!/usr/bin/env python3
"""Lane K4 gate for the Gen 5 hacks (Redux), copy of lane H1's gate_h1_gen5.py with the LIVE/POOL source switch
(usage: gate_live_hack5.py LIVE|POOL [keys]). All-blocks build, add-ons, proofs, signature rows at the hack's own addresses
(+ the LIVE rows). Run through results-logs/slot2.sh. Writes out-live/<key>/ or out-pool/<key>/ (new folders)."""
import json, os, struct, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
R8C = '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/r8c-hacks45'   # lane R8c's folder: its bases are read, never written
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'gen5'))
import live_hack5 as LV
R = LV.H
B = R.B
sys.path.insert(0, os.path.join(R.PG, 'blocks7-gen4', 'tools'))
from gate7 import run_gate
from addons import sha1
from gen5_postgame import Rom
import gen5_postgame as G5

UH = "/home/gyarados/AI/Games/Pokemon/Pokemon ROMs/Unnerfed Hacks/"
BASES = {
    'bb2r': (R8C + '/roms/bb2r-un.nds', 'BB2Redux1.4.1_UnNerf', UH + 'Pokemon Black 2 Redux Complete (v1.4.1) [Un-Nerf].nds'),
    'bb2r-evless': (R8C + '/roms/bb2r-evless-un.nds', 'BB2ReduxEVless1.4.1_UnNerf', UH + 'Pokemon Black 2 Redux Complete EVless (v1.4.1) [Un-Nerf].nds'),
    'vw2r': (R8C + '/roms/vw2r-un.nds', 'VW2Redux1.4.1_UnNerf', UH + 'Pokemon Volt White 2 Redux Complete (v1.4.1) [Un-Nerf].nds'),
    'vw2r-evless': (R8C + '/roms/vw2r-evless-un.nds', 'VW2ReduxEVless1.4.1_UnNerf', UH + 'Pokemon Volt White 2 Redux Complete EVless (v1.4.1) [Un-Nerf].nds'),
}
for _k in list(BASES):
    BASES[_k + '+pieces'] = (R8C + '/base/%s-un+pieces.nds' % _k, BASES[_k][1] + '_Pieces',
                             'base/%s-un+pieces.nds (r8c_base5.py over the Un-Nerf build above; base/%s-pieces.over-UnNerf.bps)' % (_k, _k))
REQ = {'FACILITY255': ['LEVEL255']}
PATS = {p['name']: p['pat'] for p in B.C6.LEVEL255 + B.C6.EVTOTAL if 'pat' in p}


SRC = ['LIVE']
SOURCE_NOTE = ('REMATCH and FACILITYHACKMONS have a sub-switch SOURCE in hacks-gen45-live/gen5/live_hack5.py: LIVE (default) generates '
               'each team/set in the game when it is read, from a table built from the hack\'s own data; POOL is the baked tables (lane H1 build, byte for byte)')


def main():
    SRC[0] = sys.argv[1]
    assert SRC[0] in ('LIVE', 'POOL')
    keys = sys.argv[2:] or list(BASES)
    logf = open(os.path.join(HERE, 'logs', 'gate5-%s-%s.log' % (SRC[0].lower(), '-'.join(keys))), 'w')

    def log(s):
        line = time.strftime('%H:%M:%S ') + s
        print(line)
        logf.write(line + '\n')
        logf.flush()
    for key in keys:
        rel, stem, origin = BASES[key]
        stem = stem + '_K4' + SRC[0][0]
        code, gj, name, skip = R.HACKS[key]
        orig = open(os.path.join(HERE, rel), 'rb').read()
        outdir = os.path.join(HERE, 'out-' + SRC[0].lower(), key)
        if os.path.exists(os.path.join(outdir, 'addons.json')):
            raise SystemExit('%s exists; never overwrite an earlier build' % outdir)
        os.makedirs(outdir, exist_ok=True)
        blocks = R.blocks_for(key)
        full0 = LV.build(orig, blocks, key, SRC[0])[0]
        pad_to = len(orig)
        if len(full0) != len(orig):
            pad_to = (len(full0) + 0x100000 + 0x1FF) & ~0x1FF

        def padded(b):
            b = bytes(b)
            if len(b) > pad_to:
                raise SystemExit('a mix is larger than the padded size')
            return b + b'\xff' * (pad_to - len(b))
        src = padded(orig)
        res = run_gate(name, None, src, lambda s, b: padded(LV.build(orig, b, key, SRC[0])[0]), blocks, REQ, outdir, stem, log)
        full, info = LV.build(orig, blocks, key, SRC[0])
        full = padded(full)
        if sha1(full) != res['full_sha1']:
            raise SystemExit('full build is not deterministic')
        open(os.path.join(outdir, stem + '.%s-all.nds' % SRC[0].lower()), 'wb').write(full)
        revision = 'hack-%s' % key
        rows = []
        for r in info['caps_rows']:
            r = dict(r, game=name, revision=revision, hack=key)
            if r.get('what') in PATS:
                r['signature'] = PATS[r['what']]
            rows.append(r)
        r_src, r_full = Rom(bytearray(orig)), Rom(bytearray(full))
        if info['hackmons']:
            for path in info['hackmons'][0]:
                a, b = r_src.file(path), r_full.file(path)
                gm = a.find(b'GMIF') + 8 + 16
                rows.append(dict(game=name, revision=revision, hack=key, block='FACILITYHACKMONS',
                                 where='romfs %s, offset in the file: set 1 (species, moves, EV flags, nature, item, form)' % path,
                                 offset='0x%X' % gm, retail_hex=a[gm:gm + 16].hex(), patched_hex=b[gm:gm + 16].hex(), what='facility set table'))
        if info['rematch']:
            scr = B.C6.SCRIPT_ARC['bw2']
            sa = G5.narc_parse(r_src.file(scr))[0]
            sb = G5.narc_parse(r_full.file(scr))[0]
            for rr in info['rematch'][2]:
                o = 4 * (rr['entry'] - 1)
                rows.append(dict(game=name, revision=revision, hack=key, block='REMATCH',
                                 where='romfs %s member %d (script file): script table entry %d, offset in the member; leader %s'
                                       % (scr, rr['script_file'], rr['entry'], rr['leader']),
                                 offset='0x%X' % o, retail_hex=sa[rr['script_file']][o:o + 4].hex(),
                                 patched_hex=sb[rr['script_file']][o:o + 4].hex(), what='rematch talk hook'))
        for r in rows:
            r['variant'] = 'LIVE,POOL'
        if SRC[0] == 'LIVE':
            for r in info['live']['rows']:
                rows.append(dict(r, game=name, revision=revision, hack=key, variant='LIVE', offset='ram:%08X' % r['ram'],
                                 ram='0x%08X' % r['ram'], retail_hex=r['old'], patched_hex=r['new'],
                                 where='%s RAM 0x%08X (%s)' % (r['reg'], r['ram'], r['what'])))
        json.dump(rows, open(os.path.join(outdir, 'caps-signatures.json'), 'w'), indent=1)
        aj = dict(game=name, hack=key, revision=revision, source=SRC[0], source_switch=SOURCE_NOTE, base_build=origin, base_build_sha1=sha1(orig),
                  pad_base_to=pad_to if pad_to != len(orig) else None,
                  pad_rule=('before applying add-ons, extend the base build with 0xFF bytes to pad_base_to; the add-ons are positional over that' if pad_to != len(orig) else None),
                  blocks_left_out=skip, full_build=stem + '.%s-all.nds' % SRC[0].lower(), full_build_sha1=res['full_sha1'],
                  apply_rule='positional BPS; stack in any order; skip source/target CRC when stacking',
                  addons=res['addons'], proofs=res['proofs'], builds=res['cache'])
        if SRC[0] == 'LIVE':
            aj['live_table'] = dict(file=os.path.relpath(info['live']['table'], HERE), sha1=sha1(open(info['live']['table'], 'rb').read()),
                                    source=info['live']['table_report'])
        json.dump(aj, open(os.path.join(outdir, 'addons.json'), 'w'), indent=1)
        L = ['UNTESTED DRAFT (2026-12-02, lane K4, source %s, over lane H1 / R8c / R8a / E2 and lane W3\'s LIVE wiring): built and applied to copies only; nobody has played it.' % SRC[0], '',
             '# %s: Un-Nerf blocks %s and add-ons' % (name, ', '.join(blocks)), '',
             'Base: the hack\'s Un-Nerf build `%s` SHA-1 `%s`%s.' % (origin, sha1(orig), ('; add-ons apply to it after padding with 0xFF to %d bytes' % pad_to) if pad_to != len(orig) else ''),
             'Source: `../../h1_gen5.py` (BLOCKS list at the top) over lane E2\'s `blocks_gen5.py`/`e2gen5.py` and round 6 `caps.py`. '
             'Every code site is found by its masked byte pattern in the hack\'s own module (`signature` in caps-signatures.json); '
             'Redux\'s battle overlay 167 sits 0x180 lower and is 0x180 larger than retail, and the rows give the hack\'s addresses.', '']
        for b, why in skip.items():
            L.append('- %s left out for this hack: %s.' % (b, why))
        L += ['', '## Files', '- `%s.%s-all.nds`: every block written for this hack (SHA-1 `%s`).' % (stem, SRC[0].lower(), res['full_sha1']),
              '- `*.addon-<block>.bps`: positional BPS add-ons over the (padded) base build; stack in any order (skip source/target CRC when stacking).',
              '- `addons.json`, `caps-signatures.json` (hack addresses).', '', '## Blocks that share bytes']
        L += ['- %s: combined add-on shipped (use it instead of the singles when both are on).' % ' and '.join(c) for c in res['conflicts']] or ['- none']
        L += ['', '## Proofs']
        for p in res['proofs']:
            ao = p['applied_on'] if isinstance(p['applied_on'], str) else '+'.join(p['applied_on'])
            L.append('- %s %s on %s: %s' % (p['kind'], ' + '.join(p['addons']), ao,
                                             {True: 'PASS', False: 'differs (expected: shares bytes)' if p['kind'].startswith('pair (') else 'FAIL', None: 'covered'}[p['same_as_build']]))
        L += ['', '## FACILITY255 (needs LEVEL255)'] + ['- %s 0x%08X %s -> %s: %s' % x for x in info['f255']]
        if info['hackmons']:
            L += ['', '## FACILITYHACKMONS', '- Set tables %s rewritten in place from the B2W2 pool (`rematch/out/%s.facility.json`); frontier EV split 510 -> 1530.' % (', '.join(info['hackmons'][0]), gj)]
        L += ['', '## REMATCH (after the first Champion win; flag 0x960)', '| key | leader | trainer | hook | won-rematch counter | new trainers | reward |', '|---|---|---|---|---|---|---|']
        if info['rematch']:
            L += info['rematch'][1]
            L += ['', '- Redux keeps the retail leaders and their types, so the teams are the retail B2W2 roster (`rematch/out/%s.json`), ladder %s, %d teams per tier.' % (gj, B.LADDER, B.N_TEAMS),
                  '- Redux\'s trainer-name text has 2326 entries for 891 trainers (entries 891 on are leftover copies of the dialogue text that the game reads from member 381); new trainer k takes name entry k.']
        L += ['', '## Source switch (LIVE / POOL)', '- ' + SOURCE_NOTE + '.',
              '- This folder: **%s**. The other variant: `../../out-%s/%s/`.' % (SRC[0], 'pool' if SRC[0] == 'LIVE' else 'live', key)]
        if SRC[0] == 'LIVE':
            lv = info['live']
            tr = lv['table_report']
            L += ['- Table: `%s` (%d bytes), built from this hack ROM by `../../tools/gen_tables.py` build_rom(): %d types (%s), type chart %s; '
                  'species with hack stats/types/abilities/evolutions; %d moves from the ROM move data under their ROM names (%d replaced moves: %s).' % (
                      os.path.relpath(lv['table'], HERE), lv['sizes']['table'], len(tr['types']), ', '.join(tr['types'][-2:]), tr['chart'], tr['moves'],
                      len(tr['moves_renamed']), ', '.join('%d %s' % tuple(x) for x in tr['moves_renamed'])),
                  '- Cave 0x%08X (%d bytes) appended to the ITCM autoload block: lg_hook 0x%08X, lg_generate 0x%08X, lg_table 0x%08X.' % (
                      lv['cave'], lv['cave_size'], lv['syms']['lg_hook'], lv['syms']['lg_generate'], lv['syms']['lg_table']),
                  '- Sites: ' + '; '.join(r['what'] for r in lv['rows'] if 'literal' in r['what']) + '.',
                  '- Moved for the larger ARM9: ' + (', '.join('%s 0x%X -> 0x%X (%d bytes)' % m for m in lv['moved']) or 'nothing') + '.',
                  '- REMATCH ranges: ' + ', '.join('%s %d-%d type %s' % (r[3], r[0], r[1], 'mixed' if r[2] == 0xFF else r[2]) for r in lv['facts']['rem']) + '.',
                  '- LIVE limits: the set cache is in RAM (a reset mid-challenge regenerates the saved set numbers); link multi consoles generate independently: use POOL for link multi.']
        open(os.path.join(outdir, 'README.md'), 'w').write('\n'.join(L) + '\n')
        with open(os.path.join(outdir, 'SHA1SUMS'), 'w') as f:
            for fn in sorted(os.listdir(outdir)):
                if fn != 'SHA1SUMS':
                    f.write('%s  %s\n' % (sha1(open(os.path.join(outdir, fn), 'rb').read()), fn))
        fails = [p for p in res['proofs'] if p['same_as_build'] is False and not p['kind'].startswith('pair (')]
        log('%s: %d add-ons, %d proofs, %d FAIL, conflicts %s' % (key, len(res['addons']), len(res['proofs']), len(fails), res['conflicts']))


if __name__ == '__main__':
    main()
