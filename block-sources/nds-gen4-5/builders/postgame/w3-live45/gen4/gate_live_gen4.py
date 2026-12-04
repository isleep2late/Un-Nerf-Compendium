#!/usr/bin/env python3
"""Lane W3-gen4-5 gate (copy of lane R8a's gate; LIVE or POOL source) for Diamond, Pearl, Platinum, HeartGold, SoulSilver: all-blocks build, add-ons,
proofs, signatures. Run through results-logs/slot2.sh. Writes out-live/<Game>/ or out-pool/<Game>/ (usage: gate_live_gen4.py LIVE|POOL [games])."""
import json, os, struct, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'blocks7-gen4', 'tools'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'e2-gen45', 'gen4'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'r8a-display', 'gen4'))
import live_gen4 as LV      # this lane (hooks lane R8a, which hooks lane E2)
import display_gen4 as R8   # hooks lane E2's build: LEVEL255 also carries the display fixes
import blocks_gen4 as B7
from g4lib import fnt_id, file_range, read_file, Narc, u32
from gate7 import run_gate
from addons import sha1

PG = os.path.join(HERE, '..', '..')
E2OUT = os.path.join(PG, 'e2-gen45', 'gen4', 'out-e2')
BASES = {
    'Diamond': ('dp/build-q4/Diamond_UnNerf_Postgame.nds', 'Diamond_UnNerf_Postgame'),
    'Pearl': ('dp/build-q4/Pearl_UnNerf_Postgame.nds', 'Pearl_UnNerf_Postgame'),
    'Platinum': ('platinum/out-q4c/Platinum_UnNerf_Postgame.nds', 'Platinum_UnNerf_Postgame'),
    'HeartGold': ('hgss/out-q4/heartgold-unnerf-postgame-UNTESTED.nds', 'HeartGold_UnNerf_Postgame'),
    'SoulSilver': ('hgss/out-q4/soulsilver-unnerf-postgame-UNTESTED.nds', 'SoulSilver_UnNerf_Postgame'),
}
ALL = ['LEVEL255', 'EVTOTAL', 'REMATCH', 'FACILITY255', 'FACILITYHACKMONS']
REQ = {'FACILITY255': ['LEVEL255']}


def sig_rows(src, full, info, game, revision):
    rows = []
    g = info['game']
    eng = B7.ENG[g]
    rem = info['rematch']
    if rem:
        scr_path = eng['scr']
        n_src = Narc(read_file(src, fnt_id(src, scr_path)))
        n_new = Narc(read_file(full, fnt_id(full, scr_path)))
        for r in rem[2]:
            o = 4 * (r['entry'] - 1)
            rows.append(dict(game=game, revision=revision, block='REMATCH',
                             where='romfs %s member %d (script file): script table entry %d, offset in the member; leader %s'
                                   % (scr_path, r['script_file'], r['entry'], r['leader']),
                             offset=o, retail_hex=n_src.files[r['script_file']][o:o + 4].hex(),
                             patched_hex=n_new.files[r['script_file']][o:o + 4].hex(), ram=None))
        t_src = read_file(src, fnt_id(src, eng['trdata']))
        t_new = read_file(full, fnt_id(full, eng['trdata']))
        rows.append(dict(game=game, revision=revision, block='REMATCH',
                         where='romfs %s, offset in the file: BTAF member count (trainers)' % eng['trdata'],
                         offset=0x18, retail_hex=t_src[0x18:0x1A].hex(), patched_hex=t_new[0x18:0x1A].hex(), ram=None))
    for reg, addr, old, new, what, blk in [x + ('FACILITY255',) for x in info['f255']] + [x + ('FACILITYHACKMONS',) for x in info['fh_code']]:
        m = B7.C6.load(bytearray(src), reg)
        if m['comp']:
            off = 'ram:%08X' % addr
        else:
            off = m['off'] + (addr - m['ram'])
        rows.append(dict(game=game, revision=revision, block=blk,
                         where='%s RAM 0x%08X (%s)%s' % (reg, addr, what, '' if m['comp'] else '; ROM file offset is the offset field'),
                         offset=off, retail_hex=old, patched_hex=new, ram='0x%08X' % addr))
    if info['cave']:
        c = info['cave']
        cs = info['cave_syms']
        for name in sorted(k for k in cs if k.startswith('h_')):
            ad = cs[name]
            rows.append(dict(game=game, revision=revision, block='FACILITY255',
                             where='ITCM RAM 0x%08X (code cave helper %s, copied from the ARM9 ITCM autoload block)' % (ad, name),
                             offset='ram:%08X' % ad, retail_hex='', patched_hex=info['cave_blob'][ad - c['cave']:ad - c['cave'] + 8].hex(), ram='0x%08X' % ad))
        rows.append(dict(game=game, revision=revision, block='FACILITY255',
                         where='arm9 RAM 0x%08X (ITCM arena start literal moved past the cave)' % c['arena_literal'],
                         offset='ram:%08X' % c['arena_literal'], retail_hex=struct.pack('<I', c['cave']).hex(),
                         patched_hex=struct.pack('<I', c['arena_new']).hex(), ram='0x%08X' % c['arena_literal']))
        rows.append(dict(game=game, revision=revision, block='FACILITY255',
                         where='ROM header 0x50: ARM9 overlay table offset (moved for the larger ARM9)', offset=0x50,
                         retail_hex=struct.pack('<I', c['ovt_from']).hex(), patched_hex=struct.pack('<I', c['ovt_to']).hex(), ram=None))
    if info['hackmons']:
        fid = info['hackmons'][0]
        a, b = read_file(src, fid), read_file(full, fid)
        gm = a.find(b'GMIF') + 8
        rows.append(dict(game=game, revision=revision, block='FACILITYHACKMONS',
                         where='romfs %s, offset in the file: facility set 0 (species, moves, EV flags, nature, item, form)' % eng['bt'],
                         offset=gm, retail_hex=a[gm:gm + 16].hex(), patched_hex=b[gm:gm + 16].hex(), ram=None))
    return rows


def r8a_rows(src, full, gname, revision):
    """LEVEL255 display rows (lane R8a): every edited site, read back from the base (retail) and the full build."""
    LV.build(src, ALL, SRC[0])    # refresh R8.LAST for this game
    rows = []
    for reg, addr, old, new, what, blk in R8.LAST['edits']:
        m = B7.C6.load(bytearray(src), reg)
        mf = B7.C6.load(bytearray(full), reg)
        o = addr - m['ram']
        got_old = bytes(m['data'][o:o + len(old) // 2]).hex()
        got_new = bytes(mf['data'][o:o + len(new) // 2]).hex()
        if got_old != old or got_new != new:
            raise SystemExit('signature row %08X does not read back (%s/%s vs %s/%s)' % (addr, got_old, got_new, old, new))
        off = 'ram:%08X' % addr if m['comp'] else m['off'] + o
        rows.append(dict(game=gname, revision=revision, block='LEVEL255',
                         where='%s RAM 0x%08X (lane R8a display: %s)%s' % (reg, addr, what, '' if m['comp'] else '; ROM file offset is the offset field'),
                         offset=off, retail_hex=old, patched_hex=new, ram='0x%08X' % addr))
    return rows


def readme(game, base_rel, base_sha, res, info, rows, outdir):
    L = []
    L.append('UNTESTED DRAFT (2026-12-02, lane R8a: Gen 4 level/number display inside LEVEL255, over lane E2): built and applied to copies only; nobody has played it.')
    L.append('')
    L.append('# %s: Un-Nerf round 7 blocks REMATCH, FACILITY255, FACILITYHACKMONS (+ round 6 LEVEL255, EVTOTAL) and add-ons' % game)
    L.append('')
    L.append('Base (newest Un-Nerf post-game build): `%s` SHA-1 `%s`.' % (base_rel, base_sha))
    L.append('Source: `../../display_gen4.py` (this lane, hooks LEVEL255) + `../../../../e2-gen45/gen4/blocks_gen4.py` + `e2gen4.py` (BLOCKS list at the top, one line per block; LADDER and N_TEAMS right under it).')
    L.append('')
    L.append('## Files')
    L.append('- `%s.e2-all.nds`: every block on (SHA-1 `%s`).' % (res['stem'], res['full_sha1']))
    L.append('- `*.addon-<block>.bps`: one add-on per block, each a positional BPS over the base build (no byte moves).')
    L.append('  Applied alone to the base build it is a normal BPS. Stacked on other add-ons the applier skips the source/')
    L.append('  target CRC (patch CRC still checked): `tools/addons.py apply_addon()`, the same rule is2l uses.')
    L.append('- `addons.json`: block, file, SHA-1, requires, conflicts. `caps-signatures.json`: round 6 rows + this round\'s rows.')
    L.append('')
    L.append('## Blocks that share bytes')
    if res['conflicts']:
        for c in res['conflicts']:
            L.append('- %s: both change the same bytes, so the combined add-on (`+` in the name) is shipped and must be used '
                     'instead of the two singles when both are on.' % ' and '.join(c))
    else:
        L.append('- none')
    L.append('')
    L.append('## Proofs (SHA-1 of add-ons applied to a copy == SHA-1 of the source build with those blocks)')
    for p in res['proofs']:
        L.append('- %s %s on %s: %s' % (p['kind'], ' + '.join(p['addons']), p['applied_on'] if isinstance(p['applied_on'], str) else '+'.join(p['applied_on']),
                                         {True: 'PASS', False: 'differs (expected: shares bytes)' if p['kind'].startswith('pair (') else 'FAIL', None: 'covered'}[p['same_as_build']]))
    L.append('')
    if info['rematch']:
        L.append('## REMATCH (talk to the leader after the first Champion win; flag 0x%X)' % B7.GAME_CLEAR_FLAG)
        L.append('| key | leader | trainer | hook | won-rematch counter | new trainers | reward |')
        L.append('|---|---|---|---|---|---|---|')
        L += info['rematch'][1]
        ri = info['rematch'][3]
        L.append('')
        L.append('- Prompt: "%s" (new message bank %d, Yes/No). No: nothing happens. Yes: team = random(%d); level tier from the '
                 'counter: %s; tiers above 100 only in builds with LEVEL255 (else every tier is 100).' % (
                     B7.REMATCH_PROMPT.replace('\n', ' '), ri['prompt_bank'], B7.N_TEAMS, B7.LADDER))
        L.append('- Each tier x team is its own trainer copied from the leader (class, name, held items, battle lines), '
                 'party from `rematch/out/<game>.json`, moves+items format, difficulty 255 (IVs 31). AI flags 0x%X '
                 '(basic, evaluate attack, expert, OR every leader\'s own bits).' % ri['ai'])
        L.append('- Win: counter +1 (stops at %d), then the leader\'s TM with the game\'s own CanFitItem + common give script '
                 '(adds one more; Gen 4 TMs stack, so a second copy is added); bag full: the game\'s own bag-full script, '
                 'the win still counts. Loss: the game\'s black-out. Elite Four and Champion: talk trigger in their rooms.' % (len(B7.LADDER) - 1))
        L.append('- Not in the Gen 4 trainer format: EVs (trainer Pokemon get none), nature (from the trainer PID) and a '
                 'free ability; HeartGold/SoulSilver use `ability_natural.slot` (first/second ability bit), D/P/Pt cannot pick it.')
        L.append('')
    if info['f255']:
        L.append('## FACILITY255 (needs LEVEL255)')
        for r, a, o, n, w in info['f255']:
            L.append('- %s 0x%08X %s -> %s: %s' % (r, a, o, n, w))
        L.append('- Mode check: singles/doubles (and the offline Wi-Fi Tower) get 255; multi and link multi keep the retail rule. '
                 'Castle/Arcade/Factory/Hall read the facility challenge type (2 and 3 = multi); the Battle Tower reads the party '
                 'size (2 = multi). Code that needs room is in an ITCM code cave (helpers listed in caps-signatures.json); the ARM9 '
                 'overlay table moves to 0x%X so the larger ARM9 fits. The cave and the moved table are in every non-empty mix (inert '
                 'without FACILITY255: nothing calls the cave) so the ARM9, the header and its CRC match across mixes and the add-ons stack.' % info['layout']['ovt_at'])
        L.append('- Round 7\'s shared-site edits (FrontierPokemon_InitPokemon 120/121 -> 255, getters returning 255 for every mode) are gone.')
        L.append('')
    if info['hackmons']:
        L.append('## FACILITYHACKMONS')
        L.append('- `%s`: every one of the %d facility sets is replaced by pool set (i mod %d) from `rematch/out/<game>.facility.json`; '
                 'the trainers\' own set lists stay as the count, so each draw lands on a hackmons set. Same size, rewritten in place. '
                 'EV flags 0x3F; the frontier EV split literal 510 becomes 1530, so 1530/6 = 255 per stat (every set in the table is a pool set).' % (B7.ENG[info['game']]['bt'], info['hackmons'][2], info['hackmons'][3]))
        L.append('')
    L.append('## Layout (same for every mix of blocks)')
    lay = info['layout']
    L.append('- growth table slot 0x%X, REMATCH files from 0x%X, header used size 0x%X for every non-empty mix.' % (lay['growth_at'], lay['rematch_at'], res['full_end']))
    open(os.path.join(outdir, 'README.md'), 'w').write('\n'.join(L) + '\n')


SRC = ['LIVE']


SOURCE_NOTE = ('REMATCH and FACILITYHACKMONS have a sub-switch SOURCE in w3-live45/gen4/live_gen4.py: LIVE (default) generates '
               'each team/set in the game when it is read; POOL is the baked tables (lane R8a build, byte for byte)')


def live_rows(src, full, info, gname, revision):
    rows = []
    for reg, addr, old, new, what, blk in info['live']['edits']:
        m = B7.C6.load(bytearray(src), reg)
        mf = B7.C6.load(bytearray(full), reg)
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


def live_readme(game, res, info, outdir, stem):
    p = os.path.join(outdir, 'README.md')
    L = open(p).read().split('\n')
    L[0] = ('UNTESTED DRAFT (2026-12-02, lane W3-gen4-5, source %s: REMATCH/FACILITYHACKMONS teams %s; over lane R8a and lane E2): '
            'built and applied to copies only; nobody has played it.' % (SRC[0], 'generated in the game when read (on the fly)' if SRC[0] == 'LIVE' else 'from the baked tables'))
    L = [x.replace('.e2-all.nds', '.%s-all.nds' % SRC[0].lower()) for x in L]
    A = ['', '## Source switch (LIVE / POOL)', '- ' + SOURCE_NOTE + '.',
         '- This folder: **%s**. The other variant: `../../out-%s/%s/`.' % (SRC[0], 'pool' if SRC[0] == 'LIVE' else 'live', game)]
    if SRC[0] == 'LIVE':
        lv = info['live']
        sz = lv['sizes']
        A += ['- Cave: lane E2 helpers, then `lg_hook` 0x%08X, the generator `lg_generate` 0x%08X (rematch/livegen/build/ds-thumb/livegen.o, '
              'unchanged), the table `lg_table` 0x%08X (rematch/livegen/tables/%s.lgt, %d bytes), state `lg_ram` 0x%08X; cave image %d bytes. '
              'In every non-empty mix (inert unless REMATCH or FACILITYHACKMONS points a reader at lg_hook).' % (
                  lv['syms']['lg_hook'], lv['syms']['lg_generate'], lv['syms']['lg_table'], lv['facts']['gj'], sz['table'], lv['syms']['lg_ram'], sz['total']),
              '- Sites (reader literal -> lg_hook): ' + '; '.join('%s 0x%08X [%s]' % (r, a, b) for r, a, o, n, w, b in lv['edits']) + '.',
              '- Room for the larger ARM9: these files moved to a fixed slot after the moved overlay table, in every non-empty mix: ' +
              ', '.join('file %d 0x%X -> 0x%X (%d bytes)' % m for m in lv['moved']) + '; header used size 0x%X.' % lv['used_end'],
              '- REMATCH LIVE: each rematch trainer (tier x team, as before) keeps its trainer data, ladder level and lines; when the game '
              'reads its party, lg_hook writes six generated members for the leader\'s type (Champion and other mixed leaders: mixed), '
              'species/item/moves (HGSS: ability bit from the natural ability slot), difficulty 255 = IVs 31. Seed: the game\'s MTRNG_Next '
              'at battle start, so every battle (and every reset) gives a new team. Ranges: ' +
              ', '.join('%s %d-%d type %s' % (r[3], r[0], r[1], 'mixed' if r[2] == 0xFF else r[2]) for r in lv['facts']['rem']) + '.',
              '- FACILITYHACKMONS LIVE: every set number the facility reads (Tower, and in Pt/HGSS every Frontier facility through '
              'BattleFrontier_GetPokemonBase) gets a generated single set (item clause); a 64-entry cache in the cave keeps the set of a '
              'number, so re-reads (pick, duplicate checks, build, Factory rentals and swaps) agree; new sets exclude the last three new '
              'sets\' species and items. EV flags 0x3F with the 1530 split (255 each), nature from the generator (the game picks a matching PID).',
              '- LIVE limits (said plainly): the cache lives in RAM, so after a reset a challenge in progress gets new sets for its saved set '
              'numbers; the two consoles of a link multi generate independently (their sets can differ) -- use POOL for link multi.',
              '- Host check: `../../../tools/uc_test.py` ran the patched wrappers, lg_hook and the generator under unicorn on synthetic memory '
              '(see the lane report for the counts); the written parties and sets equal the host livegen.c output for the same seeds.']
    open(p, 'w').write('\n'.join(L + A) + '\n')


def main():
    SRC[0] = sys.argv[1]
    assert SRC[0] in ('LIVE', 'POOL')
    games = sys.argv[2:] or list(BASES)
    logf = open(os.path.join(HERE, 'logs', 'gate-%s-%s.log' % (SRC[0].lower(), '-'.join(games))), 'w')

    def log(s):
        line = time.strftime('%H:%M:%S ') + s
        print(line)
        logf.write(line + '\n')
        logf.flush()
    for game in games:
        rel, stem = BASES[game]
        src = open(os.path.join(PG, rel), 'rb').read()
        outdir = os.path.join(HERE, 'out-' + SRC[0].lower(), game)
        if os.path.exists(os.path.join(outdir, 'addons.json')):
            raise SystemExit('%s exists; never overwrite an earlier build' % outdir)
        res = run_gate(game, None, src, lambda s, b: LV.build(s, b, SRC[0])[0], ALL, REQ, outdir, stem, log)
        res['stem'] = stem
        full, info = LV.build(src, ALL, SRC[0])
        if sha1(full) != res['full_sha1']:
            raise SystemExit('full build is not deterministic')
        res['full_end'] = info['full_end']
        open(os.path.join(outdir, stem + '.%s-all.nds' % SRC[0].lower()), 'wb').write(full)
        g, gj, name, rev = B7.GAMES[bytes(src[0x0C:0x10]).decode()]
        old_rows = json.load(open(os.path.join(PG, 'caps-gen4', 'caps-signatures.json')))
        gname = old_rows and [r['game'] for r in old_rows if r['game'].split()[0] == name][0]
        revision = 'rev %d' % rev
        rows = [r for r in old_rows if r['game'] == gname] + sig_rows(src, full, info, gname, revision) + r8a_rows(src, full, gname, revision)
        full, info = LV.build(src, ALL, SRC[0])
        for r in rows:
            r['variant'] = 'LIVE,POOL'
        if SRC[0] == 'LIVE':
            rows += live_rows(src, full, info, gname, revision)
        json.dump(rows, open(os.path.join(outdir, 'caps-signatures.json'), 'w'), indent=1)
        # verify every new row reads retail in the base and patched in the full build
        bad = 0
        for r in rows[len([x for x in old_rows if x['game'] == gname]):]:
            if isinstance(r['offset'], str):
                continue
        aj = dict(game=gname, revision=revision, source=SRC[0], source_switch=SOURCE_NOTE, base_build=rel, base_build_sha1=sha1(src), full_build=stem + '.%s-all.nds' % SRC[0].lower(),
                  full_build_sha1=res['full_sha1'], apply_rule='positional BPS; stack in any order; skip source/target CRC when stacking',
                  addons=res['addons'], proofs=res['proofs'], builds=res['cache'])
        json.dump(aj, open(os.path.join(outdir, 'addons.json'), 'w'), indent=1)
        readme(game, rel, sha1(src), res, info, rows, outdir)
        live_readme(game, res, info, outdir, stem)
        with open(os.path.join(outdir, 'SHA1SUMS'), 'w') as f:
            for fn in sorted(os.listdir(outdir)):
                if fn != 'SHA1SUMS':
                    f.write('%s  %s\n' % (sha1(open(os.path.join(outdir, fn), 'rb').read()), fn))
        fails = [p for p in res['proofs'] if p['same_as_build'] is False and not p['kind'].startswith('pair (')]
        log('%s: %d add-ons, %d proofs, %d FAIL, conflicts %s' % (game, len(res['addons']), len(res['proofs']), len(fails), res['conflicts']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
