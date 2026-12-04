"""Lane R2-rom-g45: after an earlier lane's gate wrote a folder (into this lane), add the post-create signature rows,
the README section and a fresh SHA1SUMS."""
import hashlib, json, os

import pc45

NOTE_OLD = ('- Not in the Gen 4 trainer format: EVs (trainer Pokemon get none), nature (from the trainer PID) and a free ability; '
            'HeartGold/SoulSilver use `ability_natural.slot` (first/second ability bit), D/P/Pt cannot pick it.')


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def section(gen, source, lane_from, find, rng_note):
    L = ['', '## REMATCH post-create (lane R2-rom-g45, 2026-12-03): EVs, nature and ability slot written after creation',
         '- The trainer data has no field for EVs or nature (and D/P/Pt none for the ability), so they are written into each '
         'rematch member while the game builds the party, through the game\'s own functions. Source: '
         '`r2-rematch-g45/pc45.py` (switch `POSTCREATE`), `src/pc_glue_ds.c`, `tools/g45pc.py` (sites by code shape), '
         '`tools/pclink.py`; built over %s, whose folders were not written.' % lane_from]
    if gen == 4:
        L.append('- Sites: the builder\'s BL to the trainer-party reader 0x%08X -> pc_load; its four BLs to Pokemon_InitWith '
                 '0x%08X (%s) -> pc_init. pc_init keeps the personality\'s low byte (gender; HGSS: the ability bit the trainer data '
                 'asks for) and moves the high bits to the nearest value that gives the wanted nature (personality mod 25); '
                 'D/P/Pt put the natural ability slot in bit 0. Then Pokemon_InitWith, EVs through Pokemon_SetValue 0x%08X '
                 '(13-18) and Pokemon_CalcLevelAndStats 0x%08X.' % (
                     find['load'], find['init'], ', '.join('0x%08X' % s for s in find['init_sites']), find['setvalue'], find['calcstats']))
    else:
        L.append('- Sites: TrainerUtil_LoadParty\'s BL to TrainerData_ReadParty 0x%08X -> pc_load; its four BLs to '
                 'TrainerUtil_SetupPkm 0x%08X (%s) -> pc_setup: the game\'s SetupPkm (friendship, form, the ability from the '
                 'trainer data, including the hidden one), then EVs through PokeParty_SetParam 0x%08X (0x0D-0x12) and '
                 'PokeParty_SetNature 0x%08X (recalculates the stats; PokeParty_RecalcStats 0x%08X when there is no nature).' % (
                     find['load'], find['setup'], ', '.join('0x%08X' % s for s in find['setup_sites']), find['setparam'],
                     find['setnature'], find['recalc']))
    L.append('- Values: %s Only the rematch trainers (%s) are touched; every other trainer is built as before.' % (
        'LIVE: the generated member\'s nature, natural ability slot and EV value (255 per stat, the generator\'s set); members '
        'the generator did not write keep the baked team\'s values.' if source == 'LIVE' else
        'POOL: the baked team\'s nature, natural ability slot and EVs (255 per stat) from the same `rematch/out` team the '
        'trainer was baked from (team = (trainer - first) mod %d).' % pc45.pclink.CTX['pc']['n_teams'], rng_note))
    L.append('- Add-ons: the post-create sites belong to REMATCH; %s' % (
        'the post-create code is in the ITCM cave of every non-empty mix (as the LIVE/E2 cave), so the ARM9 layout is the '
        'same for every mix and the add-ons still stack (proofs above).' if gen == 4 else
        'Gen 5 ships every subset as its own add-on; the cave is in each mix that has REMATCH (POOL) or REMATCH/FACILITYHACKMONS (LIVE).'))
    L.append('- Not checked on a game: the stats of a rematch member after the step, the nature/ability shown in battle.')
    return L


def finish(outdir, source, gen, lane_from, row_style, expect_blocks):
    if sorted(pc45.LAST_PC.get('blocks', [])) != sorted(expect_blocks):
        raise SystemExit('last build was not the full build: %s' % pc45.LAST_PC.get('blocks'))
    cp = os.path.join(outdir, 'caps-signatures.json')
    rows = json.load(open(cp))
    g, rev = rows[0]['game'], rows[0]['revision']
    for r in pc45.pc_rows():
        rows.append(row_style(g, rev, source, r))
    json.dump(rows, open(cp, 'w'), indent=1)
    rp = os.path.join(outdir, 'README.md')
    L = open(rp).read().rstrip('\n').split('\n')
    if not L[0].startswith('UNTESTED DRAFT'):
        raise SystemExit('README first line is not UNTESTED DRAFT')
    L[0] = 'UNTESTED DRAFT (2026-12-03, lane R2-rom-g45 over %s, source %s): built and applied to copies only; nobody has played it. Nothing went to the Compendium.' % (lane_from, source)
    L = [x for x in L if not x.startswith(NOTE_OLD[:40])]
    rng = pc45.pclink.CTX['pc']['rng']
    L += section(gen, source, lane_from, pc45.LAST_PC['find'], 'trainers ' + ', '.join('%d-%d' % r for r in rng))
    open(rp, 'w').write('\n'.join(L) + '\n')
    with open(os.path.join(outdir, 'SHA1SUMS'), 'w') as f:
        for fn in sorted(os.listdir(outdir)):
            if fn != 'SHA1SUMS':
                f.write('%s  %s\n' % (sha1(open(os.path.join(outdir, fn), 'rb').read()), fn))
    return len(pc45.pc_rows())
