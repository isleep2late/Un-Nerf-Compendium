"""Lane R2-rom-g45 (is2l v1.0.4 quant14, 2026-12-03). UNTESTED DRAFT.

REMATCH post-create step for Gens 4-5 (retail and the five hacks): EVs, nature and the natural ability slot written
into each rematch member while the game builds the party (see src/pc_glue_ds.c). This module hooks the lanes that
build the blocks, without writing into their folders:

    install_g4(LV)   LV = lane W3's live_gen4 or lane K4's live_hack4 (both LIVE and POOL sources)
    install_g5(LV)   LV = lane W3's live_gen5 or lane K4's live_hack5

The switch: POSTCREATE below (True = on). With it off the builds are the earlier lanes' builds byte for byte.
"""
import json, os, struct, sys

POSTCREATE = True

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'tools'))
import g45pc       # noqa: E402
import pclink      # noqa: E402

LAST_PC = {}


def u32(b, o):
    return struct.unpack_from('<I', b, o)[0]


def bl(src, dst):
    return g45pc.bl(src, dst & ~1)


def pc_rows(blocks_note=''):
    rows = []
    for reg, ram, old, new, what in LAST_PC.get('edits', []):
        rows.append(dict(reg=reg, ram=ram, old=old, new=new, what=what))
    blob, cave = LAST_PC.get('blob'), LAST_PC.get('cave')
    for name in LAST_PC.get('names', []):
        ad = LAST_PC['syms'][name] & ~1
        rows.append(dict(reg='itcm', ram=ad, old='', new=blob[ad - cave:ad - cave + 8].hex(),
                         what='REMATCH post-create: %s in the ITCM code cave (copied from the ARM9 autoload block)' % name))
    return rows


# ------------------------------------------------------------------------------------------------ Gen 4
def install_g4(LV, work):
    E2, B7, R8 = LV.E2, LV.B7, LV.R8
    LV.WORK = work
    if not POSTCREATE:
        return
    LV.lglink.link_cave = pclink.make_link_cave(LV.lglink)
    LV.lglink.LG, LV.lglink.LG_OBJ = pclink.LG, pclink.LG_OBJ
    inner_asm, inner_plan = E2.assemble, E2.plan
    json_dir = getattr(LV, 'REMATCH_JSON', None) or B7.REMATCH_JSON

    def _asm(src, base, workdir, tag):
        if tag.startswith('cave-') and LV.STATE['source'] == 'POOL':
            wd = os.path.join(LV.WORK, LV.STATE['gj'] or 'x', 'pool')
            blob, syms, sizes = pclink.link_pool(src, base, wd, tag, pclink.CTX['pc'])
            LAST_PC.update(blob=blob, cave=base, syms=syms)
            return blob, syms
        blob, syms = inner_asm(src, base, workdir, tag)
        if tag.startswith('cave-'):
            LAST_PC.update(blob=blob, cave=base, syms=syms)
        return blob, syms

    def _plan(d, g, with_f255, with_fh, workdir):
        gj = B7.GAMES[bytes(d[0x0C:0x10]).decode()][1]
        facts = LV.game_facts(d, g, gj)
        a9 = B7.C6.load(d, 'arm9')
        A, ram = bytes(a9['data']), a9['ram']
        f = g45pc.find_g4(A, ram, facts['fns']['REMATCH'][0])
        rng, data = pclink.table(facts['rem'], os.path.join(json_dir, gj + '.json'), B7.N_TEAMS)
        pclink.CTX['pc'] = dict(fmt=facts['fmt'], rng=rng, data=data, n_teams=B7.N_TEAMS,
                                addrs=dict(PC_LOAD_ADDR=f['wrapper'] | 1, PC_INIT_ADDR=f['init'] | 1,
                                           PC_SETV_ADDR=f['setvalue'] | 1, PC_CALC_ADDR=f['calcstats'] | 1))
        LAST_PC.clear()
        r = inner_plan(d, g, with_f255, with_fh, workdir)
        LAST_PC['find'] = f
        LAST_PC['blocks'] = list(R8.CUR['blocks'])
        LAST_PC['edits'] = []
        LAST_PC['names'] = ['pc_load', 'pc_init']
        if 'REMATCH' in R8.CUR['blocks']:
            S = r['cave_syms']
            if not S or 'pc_load' not in S:
                raise SystemExit('the cave has no pc_load')
            ed = [(f['load'], 'pc_load', 'trainer party builder: BL to the trainer-party reader -> pc_load (reads, then picks the six members\' nature/slot/EV)')]
            ed += [(s, 'pc_init', 'trainer party builder: BL Pokemon_InitWith -> pc_init (personality with the wanted nature%s; then EVs and CalcLevelAndStats)'
                    % ('' if facts['fmt'] == 3 else ' and the natural ability slot in bit 0')) for s in f['init_sites']]
            for site, name, what in ed:
                o = site - ram
                e = ('arm9', site, A[o:o + 4].hex(), bl(site, S[name]).hex(), 'REMATCH post-create: ' + what, 'REMATCH')
                r['edits'] = r['edits'] + [e]
                LAST_PC['edits'].append(e[:5])
        return r

    E2.assemble = _asm
    E2.plan = _plan


# ------------------------------------------------------------------------------------------------ Gen 5
def install_g5(LV, work):
    LV.WORK = work
    if not POSTCREATE:
        return
    C6, B7 = LV.C6, LV.B7
    LV.lglink.link_cave = pclink.make_link_cave(LV.lglink)
    LV.lglink.LG, LV.lglink.LG_OBJ = pclink.LG, pclink.LG_OBJ
    json_dir = getattr(LV, 'REMATCH_JSON', None) or B7.REMATCH_JSON

    def cave_pass(d, blocks, n_trainers, source):
        rom = LV.Rom(bytearray(d))
        c = C6.Caps(rom, LV.BLZ)
        gj = B7.GAMES[rom.code][0]
        f = LV.facts(c, gj, n_trainers)
        A, ram = bytes(c.arm9), c.a9_ram
        pf = g45pc.find_g5(A, ram, f['fns']['REMATCH'][0])
        rng, data = pclink.table(f['rem'], os.path.join(json_dir, gj + '.json'), B7.N_TEAMS)
        pclink.CTX['pc'] = dict(fmt=5, rng=rng, data=data, n_teams=B7.N_TEAMS,
                                addrs=dict(PC_LOAD_ADDR=pf['wrapper'] | 1, PC_SETUP_ADDR=pf['setup'] | 1,
                                           PC_SETPARAM_ADDR=pf['setparam'] | 1, PC_SETNAT_ADDR=pf['setnature'] | 1,
                                           PC_RECALC_ADDR=pf['recalc'] | 1))
        lst, start, isz = c.itcm()
        cave = LV.ITCM + isz
        if cave % 0x20:
            raise SystemExit('ITCM end not aligned')
        wd = os.path.join(LV.WORK, gj)
        if source == 'LIVE':
            blob, syms, sizes = LV.lglink.link_cave('', cave, wd, 'cave-live', gj, 5, f['trp'], f['set_arcs'],
                                                    [r[:3] for r in f['rem']], f['read'], f['mt'])
        else:
            blob, syms, sizes = pclink.link_pool('', cave, os.path.join(wd, 'pool'), 'cave-pool', pclink.CTX['pc'])
        blob = blob + b'\0' * ((-len(blob)) % 0x20)
        n = len(blob)
        if cave + n > 0x02000000:
            raise SystemExit('ITCM: the cave needs %d bytes, %d free' % (n, 0x02000000 - cave))
        a = c.arm9
        hits = [i for i in range(0, len(a) - 3, 4) if u32(a, i) == cave]
        if len(hits) != 1:
            raise SystemExit('ITCM arena start literal found %d times' % len(hits))
        rows = []
        if source == 'LIVE':
            rows += [dict(block=b, ram=c.a9_ram + hits[0], old=struct.pack('<I', cave).hex(), new=struct.pack('<I', cave + n).hex(),
                          what='LIVE: ITCM arena start moved past the LIVE cave', reg='arm9') for b in ('REMATCH', 'FACILITYHACKMONS') if b in blocks]
        struct.pack_into('<I', a, hits[0], cave + n)
        a[start + isz:start + isz] = blob
        lst += n
        struct.pack_into('<I', a, lst + 4, isz + n)
        struct.pack_into('<I', a, c.mp, u32(a, c.mp) + n)
        struct.pack_into('<I', a, c.mp + 4, u32(a, c.mp + 4) + n)
        c.arm9_dirty = True
        if source == 'LIVE':
            hook = syms['lg_hook'] | 1
            for blk in ('REMATCH', 'FACILITYHACKMONS'):
                if blk not in blocks:
                    continue
                for k, lit, what in f['hooks'][blk]:
                    data_ = c.arm9 if k is None else c.ov[k]['data']
                    base = c.a9_ram if k is None else c.ov[k]['ram']
                    o = lit - base
                    if u32(data_, o) != f['read']:
                        raise SystemExit('%s literal is not retail' % what)
                    struct.pack_into('<I', data_, o, hook)
                    c.mark(k)
                    rows.append(dict(block=blk, ram=lit, old=struct.pack('<I', f['read']).hex(), new=struct.pack('<I', hook).hex(),
                                     what='LIVE: ' + what, reg='arm9' if k is None else 'ov%d' % k))
            for name in ('lg_hook', 'lg_generate', 'lg_table'):
                off = syms[name] - cave
                for blk in ('REMATCH', 'FACILITYHACKMONS'):
                    if blk in blocks:
                        rows.append(dict(block=blk, ram=syms[name], old='', new=blob[off:off + 8].hex(), reg='itcm',
                                         what='LIVE: %s in the ITCM cave (copied from the ARM9 autoload block)' % name))
        LAST_PC.clear()
        LAST_PC.update(find=pf, blocks=list(blocks), edits=[], names=['pc_load', 'pc_setup'], blob=blob, cave=cave, syms=syms)
        if 'REMATCH' in blocks:
            ed = [(pf['load'], 'pc_load', 'TrainerUtil_LoadParty: BL TrainerData_ReadParty -> pc_load (reads, then picks the six members\' nature/EV)')]
            ed += [(s, 'pc_setup', 'TrainerUtil_LoadParty: BL TrainerUtil_SetupPkm -> pc_setup (SetupPkm, then EVs 0x0D-0x12 and PokeParty_SetNature)')
                   for s in pf['setup_sites']]
            for site, name, what in ed:
                o = site - ram
                old = bytes(a[o:o + 4])
                if g45pc.bl_target(a, o, ram) not in (pf['wrapper'], pf['setup']):
                    raise SystemExit('post-create site 0x%08X is not retail' % site)
                new = bl(site, syms[name])
                a[o:o + 4] = new
                LAST_PC['edits'].append(('arm9', site, old.hex(), new.hex(), 'REMATCH post-create: ' + what))
        moved = LV.make_room(rom, c, u32(rom.d, 0x20) + u32(rom.d, 0x2C) + n + 0x400)
        LV._orig_wb(c)
        return bytes(rom.d), dict(moved=moved, facts=f, rows=rows, sizes=sizes, cave=cave, cave_size=n,
                                  syms={k: v for k, v in syms.items() if k.startswith('lg_') or k.startswith('pc_')})

    def finish(src, d, info, blocks, src_):
        T = LV.narc_parse(LV.Rom(bytearray(src)).file(B7.TRD[B7.GAMES[bytes(src[0x0C:0x10]).decode()][2]][0]))[0]
        if src_ == 'LIVE' and ('REMATCH' in blocks or 'FACILITYHACKMONS' in blocks):
            d, live = cave_pass(d, blocks, len(T), 'LIVE')
            info['live'] = live
        elif src_ == 'POOL' and 'REMATCH' in blocks:
            d, pc = cave_pass(d, blocks, len(T), 'POOL')
            info['pc_pool'] = pc
        else:
            LAST_PC.clear()
        return d, info

    if not hasattr(LV, 'H'):
        def build(src, blocks, source=None):
            src_ = source or LV.SOURCE
            LV.STATE['source'] = src_
            try:
                d, info = LV._r8_build(src, blocks)
            finally:
                LV.STATE['source'] = LV.SOURCE
            return finish(src, d, info, blocks, src_)
    else:
        LV.TABLES = os.path.join(work, 'tables')

        def build(src, blocks, key, source=None):
            src_ = source or LV.SOURCE
            LV.STATE['source'] = src_
            try:
                d, info = LV.H.build(src, blocks, key)
            finally:
                LV.STATE['source'] = LV.SOURCE
            if src_ == 'LIVE' and ('REMATCH' in blocks or 'FACILITYHACKMONS' in blocks):
                gj, tab, names = LV.hack_table(src, key)
                LV.lglink.TABLE[gj] = tab
                try:
                    d, info = finish(src, d, info, blocks, src_)
                finally:
                    LV.lglink.TABLE.pop(gj, None)
                info['live']['table'], info['live']['table_report'] = tab, names['rom_report']
                return d, info
            return finish(src, d, info, blocks, src_)

    LV.build = build
