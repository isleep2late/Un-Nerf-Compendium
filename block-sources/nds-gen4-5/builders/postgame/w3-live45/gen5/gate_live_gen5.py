#!/usr/bin/env python3
"""Lane W3-gen4-5 gate (copy of lane R8a's Gen 5 gate; LIVE or POOL source) for Black, White, Black 2, White 2.
usage: gate_live_gen5.py LIVE|POOL [games]; writes out-live/<Game>/ or out-pool/<Game>/. Run through results-logs/slot2.sh."""
import json, os, struct, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'blocks7-gen4', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'e2-gen45', 'gen5'))
import live_gen5 as LV        # this lane (imports lane R8a's display_gen5, which hooks lane E2)
R8, B7 = LV.R8, LV.B7
from gate7 import run_gate
from addons import sha1
from gen5_postgame import Rom

Q5 = os.path.join(HERE, '..', '..', 'gen5', 'out-q5')
GAMES = ['Black', 'White', 'Black Version 2', 'White Version 2']
REQ = {'FACILITY255': ['LEVEL255']}


SRC = ['LIVE']


SOURCE_NOTE = ('REMATCH and FACILITYHACKMONS have a sub-switch SOURCE in w3-live45/gen5/live_gen5.py: LIVE (default) generates '
               'each team/set in the game when it is read; POOL is the baked tables (lane R8a build, byte for byte)')


def main():
    SRC[0] = sys.argv[1]
    assert SRC[0] in ('LIVE', 'POOL')
    games = sys.argv[2:] or GAMES
    games = [g for g in games if not os.path.exists(os.path.join(HERE, 'out-' + SRC[0].lower(), g.replace(' Version ', ''), 'addons.json'))]
    logf = open(os.path.join(HERE, 'logs', 'gate-%s-%d.log' % (SRC[0].lower(), int(time.time()))), 'w')

    def log(s):
        line = time.strftime('%H:%M:%S ') + s
        print(line)
        logf.write(line + '\n')
        logf.flush()
    old = json.load(open(os.path.join(HERE, '..', '..', 'gen5', 'caps-signatures.json')))
    for game in games:
        rel = '%s [Un-Nerf Postgame UNTESTED].nds' % game
        src = open(os.path.join(Q5, rel), 'rb').read()
        stem = game.replace(' Version ', '') + '_UnNerf_Postgame'
        outdir = os.path.join(HERE, 'out-' + SRC[0].lower(), game.replace(' Version ', ''))
        if os.path.exists(os.path.join(outdir, 'addons.json')):
            raise SystemExit('%s exists; never overwrite an earlier build' % outdir)
        blocks = [b for b in B7.BLOCKS]
        full0 = LV.build(src, blocks, SRC[0])[0]
        pad_to = len(src)
        if len(full0) != len(src):      # B2W2: the ROM file grows; every mix is padded with 0xFF to one size
            pad_to = (len(full0) + 0x100000 + 0x1FF) & ~0x1FF
        orig = src

        def padded(b):
            b = bytes(b)
            if len(b) > pad_to:
                raise SystemExit('a mix is larger than the padded size')
            return b + b'\xff' * (pad_to - len(b))
        src = padded(orig)
        res = run_gate(game, None, src, lambda s, b: padded(LV.build(orig, b, SRC[0])[0]), blocks, REQ, outdir, stem, log)
        full, info = LV.build(orig, blocks, SRC[0])
        full = padded(full)
        if sha1(full) != res['full_sha1']:
            raise SystemExit('full build is not deterministic')
        open(os.path.join(outdir, stem + '.%s-all.nds' % SRC[0].lower()), 'wb').write(full)
        gname = info['game']
        rows = [r for r in old if r['game'] == gname]
        for reg, ram, o, n, w, bk in [x + ('FACILITY255',) for x in info['f255']] + [x + ('FACILITYHACKMONS',) for x in info['fh_code']]:
            rows.append(dict(game=gname, revision=rows[0]['revision'], block=bk,
                             where='%s, running memory while loaded (ROM copy stored uncompressed and moved)' % reg,
                             offset='0x%08X' % ram, retail_hex=o, patched_hex=n, what=w))
        for reg, ram, o, n, w, bk in R8.LAST['edits']:
            rows.append(dict(game=gname, revision=rows[0]['revision'], block=bk,
                             where=('arm9, running memory (the ROM copy is BLZ-compressed)' if reg == 'arm9' else
                                    '%s, running memory while loaded (ROM copy stored uncompressed and moved)' % reg),
                             offset='0x%08X' % ram, retail_hex=o, patched_hex=n, what='lane R8a: ' + w))
        r_src, r_full = Rom(orig), Rom(full)
        for path in info['hackmons'][0]:
            a, b = r_src.file(path), r_full.file(path)
            gm = a.find(b'GMIF') + 8 + 16      # set 1 (set 0 is the empty set)
            rows.append(dict(game=gname, revision=rows[0]['revision'], block='FACILITYHACKMONS',
                             where='romfs %s, offset in the file: set 1 (species, moves, EV flags, nature, item, form)' % path,
                             offset='0x%X' % gm, retail_hex=a[gm:gm + 16].hex(), patched_hex=b[gm:gm + 16].hex(),
                             what='facility set table'))
        if info['rematch']:
            import gen5_postgame as G5
            from blocks_gen5 import C6 as _C
            scr = _C.SCRIPT_ARC['bw1' if 'Version' not in game else 'bw2']
            sa = G5.narc_parse(r_src.file(scr))[0]
            sb = G5.narc_parse(r_full.file(scr))[0]
            for rr in info['rematch'][2]:
                o = 4 * (rr['entry'] - 1)
                rows.append(dict(game=gname, revision=rows[0]['revision'], block='REMATCH',
                                 where='romfs %s member %d (script file): script table entry %d, offset in the member; leader %s'
                                       % (scr, rr['script_file'], rr['entry'], rr['leader']),
                                 offset='0x%X' % o, retail_hex=sa[rr['script_file']][o:o + 4].hex(),
                                 patched_hex=sb[rr['script_file']][o:o + 4].hex(), what='rematch talk hook'))
        for r in rows:
            r['variant'] = 'LIVE,POOL'
        if SRC[0] == 'LIVE':
            for r in info['live']['rows']:
                rows.append(dict(game=gname, revision=rows[0]['revision'], block=r['block'], variant='LIVE',
                                 where=('arm9, running memory (the ROM copy is BLZ-compressed)' if r['reg'] == 'arm9' else
                                        'ITCM, running memory (LIVE code cave copied from the ARM9 autoload block)' if r['reg'] == 'itcm' else
                                        '%s, running memory while loaded' % r['reg']),
                                 offset='0x%08X' % r['ram'], retail_hex=r['old'], patched_hex=r['new'], what=r['what']))
        json.dump(rows, open(os.path.join(outdir, 'caps-signatures.json'), 'w'), indent=1)
        aj = dict(game=gname, revision=rows[0]['revision'], source=SRC[0], source_switch=SOURCE_NOTE, base_build='out-q5/' + rel, base_build_sha1=sha1(orig),
                  pad_base_to=pad_to if pad_to != len(orig) else None,
                  pad_rule=('before applying add-ons, extend the base build with 0xFF bytes to pad_base_to; the add-ons are positional over that' if pad_to != len(orig) else None),
                  full_build=stem + '.%s-all.nds' % SRC[0].lower(), full_build_sha1=res['full_sha1'],
                  apply_rule='positional BPS; stack in any order; skip source/target CRC when stacking',
                  addons=res['addons'], proofs=res['proofs'], builds=res['cache'])
        json.dump(aj, open(os.path.join(outdir, 'addons.json'), 'w'), indent=1)
        L = ['UNTESTED DRAFT (2026-12-02, lane W3-gen4-5, source %s: REMATCH/FACILITYHACKMONS teams %s; over lane R8a and lane E2): built and applied to copies only; nobody has played it.' % (SRC[0], 'generated in the game when read (on the fly)' if SRC[0] == 'LIVE' else 'from the baked tables'), '',
             '# %s: Un-Nerf round 7 blocks FACILITY255, FACILITYHACKMONS (+ round 6 LEVEL255, EVTOTAL) and add-ons' % gname, '',
             'Base: `out-q5/%s` SHA-1 `%s`%s. Source: `../../display_gen5.py` (this lane) + `../../../../e2-gen45/gen5/blocks_gen5.py` + `e2gen5.py` (BLOCKS list at the top of blocks_gen5.py).' % (rel, sha1(orig), ('; add-ons apply to it after padding with 0xFF to %d bytes (the ROM grows in this game)' % pad_to) if pad_to != len(orig) else ''), '',
             '## Files', '- `%s.%s-all.nds`: every written block on (SHA-1 `%s`).' % (stem, SRC[0].lower(), res['full_sha1']),
             '- `*.addon-<block>.bps`: positional BPS add-ons over the base build; stack in any order (skip source/target CRC when stacking).',
             '- `addons.json`, `caps-signatures.json` (round 6 rows of this game + this round\'s rows).', '',
             '## Blocks that share bytes']
        L += ['- %s: combined add-on shipped (use it instead of the singles when both are on).' % ' and '.join(c) for c in res['conflicts']] or ['- none']
        L += ['', '## Proofs']
        for p in res['proofs']:
            ao = p['applied_on'] if isinstance(p['applied_on'], str) else '+'.join(p['applied_on'])
            L.append('- %s %s on %s: %s' % (p['kind'], ' + '.join(p['addons']), ao,
                                             {True: 'PASS', False: 'differs (expected: shares bytes)' if p['kind'].startswith('pair (') else 'FAIL', None: 'covered'}[p['same_as_build']]))
        L += ['', '## Lane R8a sites (LEVEL255 display, FACILITY255 PWT)']
        L += ['- %s 0x%08X %s -> %s: %s [%s]' % x for x in R8.LAST['edits']]
        L += ['', '## FACILITY255 (needs LEVEL255)']
        L += ['- %s 0x%08X %s -> %s: %s' % x for x in info['f255']]
        L += ['- Mode check: Battle Subway singles, doubles, Wi-Fi train, super singles and super doubles (and the B2W2 Trial House) get 255 '
              'for both sides; multi, wireless multi, super multi and super wireless multi keep the retail 50. The helpers are ARM code in '
              'round 6\'s ITCM cave (made 0x100 bytes larger when FACILITY255 is on).',
              '- Round 7\'s setPartyLv50 edit is gone: that function is the infrared (link) battle\'s rule, not the Subway\'s.', '',
              '## FACILITYHACKMONS',
              '- Set tables %s: set 0 (empty) kept; set i becomes pool set (i-1 mod %d) (Subway) or the PWT teams flattened '
              '(B2W2 tournament tables, identity of each table marked verify). Same size, rewritten in place. EV flags 0x3F; the '
              'frontier EV split literal 510 becomes 1530, so every flagged stat gets 255.' % (
                  ', '.join(info['hackmons'][0]), info['hackmons'][1]), '',
              '## REMATCH (talk to the leader after the first Champion win; flag 0x960)',
              '| key | leader | trainer | hook | won-rematch counter | new trainers | reward |', '|---|---|---|---|---|---|---|']
        if info['rematch']:
            L += info['rematch'][1]
            L += ['', '- After the Champion flag: the leader\'s own pre-battle line (copied from the leader\'s script), Yes/No; '
                  'No: nothing. Yes: team = Random(%d), tier by the counter (ladder %s; above 100 only with LEVEL255, else 100), '
                  'battle with the game\'s own victory/lose handling, counter +1 (stops at 5), TM through the game\'s global give '
                  'script 2805 (ADD; its own no-room message). TM item ids are the lead\'s list (verify).' % (B7.N_TEAMS, B7.LADDER),
                  '- New trainers copy the leader (class, name, items, AI | 7), moves+items format, IV 255, ability slot from '
                  '`ability_natural.slot`; EVs and nature are not in the Gen 5 trainer format.',
                  '- Counters are saved work vars that no script uses (scan of every script file); code use of those vars needs a running game to rule out.']
        L += ['', '## Source switch (LIVE / POOL)', '- ' + SOURCE_NOTE + '.',
              '- This folder: **%s**. The other variant: `../../out-%s/%s/`.' % (SRC[0], 'pool' if SRC[0] == 'LIVE' else 'live', game.replace(' Version ', ''))]
        if SRC[0] == 'LIVE':
            lv = info['live']
            L += ['- LIVE cave appended to the ITCM autoload block at 0x%08X (%d bytes; after round 6\'s cave when LEVEL255 is on), only in mixes '
                  'with REMATCH or FACILITYHACKMONS: `lg_hook` 0x%08X, `lg_generate` 0x%08X (rematch/livegen/build/ds-thumb/livegen.o, unchanged), '
                  '`lg_table` 0x%08X (rematch/livegen/tables/%s.lgt, %d bytes), state `lg_ram` 0x%08X. The ITCM arena start moves past it.' % (
                      lv['cave'], lv['cave_size'], lv['syms']['lg_hook'], lv['syms']['lg_generate'], lv['syms']['lg_table'], lv['facts']['gj'],
                      lv['sizes']['table'], lv['syms']['lg_ram']),
                  '- Room for the larger ARM9 (full build): ' + ', '.join('%s 0x%X -> 0x%X (%d bytes)' % m for m in lv['moved']) + '.',
                  '- REMATCH LIVE: TrainerData_ReadParty\'s GFL_ArcSysRead literal -> lg_hook; when a rematch trainer\'s party is read, six '
                  'generated members for the leader\'s type (Champion: mixed) replace species, form, item, moves and the ability slot '
                  '(natural ability slot), level from the ladder as before, difficulty 255. Seed: GFL_RandomMT at battle start. Ranges: ' +
                  ', '.join('%s %d-%d type %s' % (r[3], r[0], r[1], 'mixed' if r[2] == 0xFF else r[2]) for r in lv['facts']['rem']) + '.',
                  '- FACILITYHACKMONS LIVE: the set reader\'s GFL_ArcSysRead literal -> lg_hook; archives %s get a generated single set per set number '
                  '(item clause), kept in a 64-entry cache so re-reads agree; new sets exclude the last three new sets\' species and items. '
                  'Other archives (a/2/5/7 rentals, a/2/6/1) pass through unchanged.' % ', '.join('%d (%s)' % (a, p) for a, p in sorted(lv['facts']['set_paths'].items())),
                  '- LIVE limits: after a reset a challenge in progress gets new sets for its saved set numbers; the two consoles of a wireless '
                  'multi generate independently -- use POOL for wireless multi.',
                  '- Host check: `../../../tools/uc_test.py` ran the patched wrappers, lg_hook and the generator under unicorn on synthetic '
                  'memory; the written parties and sets equal the host livegen.c output for the same seeds (counts in the lane report).']
        open(os.path.join(outdir, 'README.md'), 'w').write('\n'.join(L) + '\n')
        with open(os.path.join(outdir, 'SHA1SUMS'), 'w') as f:
            for fn in sorted(os.listdir(outdir)):
                if fn != 'SHA1SUMS':
                    f.write('%s  %s\n' % (sha1(open(os.path.join(outdir, fn), 'rb').read()), fn))
        fails = [p for p in res['proofs'] if p['same_as_build'] is False and not p['kind'].startswith('pair (')]
        log('%s: %d add-ons, %d proofs, %d FAIL, conflicts %s' % (game, len(res['addons']), len(res['proofs']), len(fails), res['conflicts']))


if __name__ == '__main__':
    main()
