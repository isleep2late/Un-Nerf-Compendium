#!/usr/bin/env python3
"""Lane K4 (hacks-gen45-live): LIVE (on-the-fly, default) / POOL sub-switch of REMATCH and FACILITYHACKMONS for the
Gen 4 hack Following Renegade Platinum 2.0. UNTESTED DRAFT.

    SOURCE = "LIVE"   teams/sets generated in the game when read, by the shared generator (rematch/livegen, linked
                      unchanged) with a table built from THIS HACK's own data (base stats, types incl. the hack's Fairy
                      type, abilities, evolutions, move data and replaced moves, type chart): ../tools/gen_tables.py
                      build_rom(), a copy of the shared gen_tables.py with a from-ROM source.
    SOURCE = "POOL"   exactly lane H1's build (lane R8c + R8a over lane E2), byte for byte.

Copy of lane W3-gen4-5's live_gen4.py, wrapped around lane H1's h1_gen4.py (copy in ../h1_gen4.py; BLOCKS list there,
one line per block). Every LIVE site is found by code shape in the hack (W3's rules); nothing is taken from a retail
address. Only W3's build() changed: it takes the hack key and builds the hack's table first.
"""
import argparse, json, os, struct, sys

SOURCE = "LIVE"      # "LIVE" (default) or "POOL"

HERE = os.path.dirname(os.path.abspath(__file__))
LANE = os.path.join(HERE, '..')
PG = os.path.join(LANE, '..')
sys.dont_write_bytecode = True
sys.path.insert(0, LANE)
sys.path.insert(0, os.path.join(LANE, 'tools'))
import h1_gen4 as H            # noqa: E402  lane H1 (copy): hack site relocation, R8a display copy, E2 blocks
import display_gen4 as R8      # noqa: E402  the copy H1 imports (../gen4/display_gen4.py)
import lglink                  # noqa: E402  lane W3's linker (copy, + TABLE)
import gen_tables as GT        # noqa: E402  shared gen_tables.py copy + from-ROM source
B7, E2 = R8.B7, R8.E2
from g4lib import fnt_id, read_file, Narc   # noqa: E402

WORK = os.path.join(HERE, 'build', os.environ.get('K4_TAG', 'main'))   # one build folder per gate process (they run in parallel)
STATE = {'source': SOURCE, 'game': None}
LAST = {}
MT_HEAD = bytes.fromhex('f8b53848016827200001814254db401c814202d1')   # MTRNG_Next prologue (Platinum xMAP 0x0201D35C)
FMT = {'DP': 1, 'PT': 2, 'HG': 3}
REMATCH_JSON = B7.REMATCH_JSON


def u32(b, o):
    return struct.unpack_from('<I', b, o)[0]


def narc_index(A, ram, path):
    sys.path.insert(0, os.path.join(LANE, 'tools'))
    from narcid import narc_index as ni
    return ni(A, ram, path)[0]


def game_facts(d, g, gj):
    """Everything LIVE needs from this ROM: reader, MT, archive ids, hook literals, rematch ranges."""
    eng = B7.ENG[g]
    a9 = B7.C6.load(d, 'arm9')
    A, ram = bytes(a9['data']), a9['ram']
    trp, bt = narc_index(A, ram, eng['trpoke']), narc_index(A, ram, eng['bt'])
    # trainer-party wrapper: ldr r3,=Read; adds r2,r0,#0; adds r0,r1,#0; movs r1,#TRPOKE; bx r3
    cand = []
    for q in range(0, len(A) - 10, 2):
        if A[q + 1] == 0x4B and A[q + 2:q + 6] == bytes.fromhex('021c081c') and A[q + 6] == trp and A[q + 7] == 0x21 \
                and A[q + 8:q + 10] == bytes.fromhex('1847'):
            L = ((q + 4) & ~3) + A[q] * 4
            cand.append((ram + q, ram + L, u32(A, L)))
    if len(cand) != 1:
        raise SystemExit('Trainer_LoadParty wrapper found %d times' % len(cand))
    read = cand[0][2]
    hooks = {'REMATCH': [('arm9', cand[0][1], 'Trainer_LoadParty wrapper 0x%08X: reader literal -> lg_hook' % cand[0][0])],
             'FACILITYHACKMONS': []}
    fns = {'REMATCH': [cand[0][0]], 'FACILITYHACKMONS': []}
    fm = E2.facility_module(None, g)
    for reg in ('arm9', fm):
        m = B7.C6.load(d, reg)
        for fn, la, code, pre in lglink.tail_wrappers(bytes(m['data']), m['ram'], read):
            if code == bytes([0x01, 0x4B, 0x0A, 0x1C, bt, 0x21, 0x18, 0x47]):
                hooks['FACILITYHACKMONS'].append((reg, la, 'facility set reader 0x%08X (archive %d): reader literal -> lg_hook' % (fn, bt)))
                fns['FACILITYHACKMONS'].append((reg, fn, 'fixed', bt))
            elif code == bytes.fromhex('014b1847') and pre == bytes.fromhex('0b1c111c1a1c'):
                hooks['FACILITYHACKMONS'].append((reg, la, 'Frontier set reader 0x%08X (archive in r2): reader literal -> lg_hook' % (fn - 6)))
                fns['FACILITYHACKMONS'].append((reg, fn - 6, 'swap4', bt))
    want = {'DP': 1, 'PT': 2, 'HG': 2}[g]
    if len(hooks['FACILITYHACKMONS']) != want:
        raise SystemExit('facility set readers: %d, expected %d' % (len(hooks['FACILITYHACKMONS']), want))
    lits = [i for i in range(0, len(A) - 3, 4) if u32(A, i) == 0x9D2C5680]
    if len(lits) != 1 or A[lits[0] - 0x10C:lits[0] - 0x10C + len(MT_HEAD)] != MT_HEAD:
        raise SystemExit('MTRNG_Next not found')
    mt = ram + lits[0] - 0x10C + 1
    # rematch trainer ranges (same ids in every mix: appended after the base trainers, leader by leader)
    J = json.load(open(os.path.join(REMATCH_JSON, gj + '.json')))
    n0 = len(Narc(read_file(d, fnt_id(d, eng['trdata']))).files)
    per = len(B7.tier_levels()) * B7.N_TEAMS
    rem = []
    keys = [L for L in J['leaders'] if L['key'] in eng['leaders']]
    for li, L in enumerate(keys):
        for t in L['teams'][:B7.N_TEAMS]:
            if len(t['party']) != 6:
                raise SystemExit('%s: a baked team has %d members; LIVE writes 6' % (L['key'], len(t['party'])))
        th = L.get('theme_types') or []
        rem.append((n0 + li * per, n0 + li * per + per - 1, th[0]['id'] if len(th) == 1 else 0xFF, L['key']))
    return dict(fmt=FMT[g], trp=trp, bt=bt, read=read, mt=mt, hooks=hooks, fns=fns, rem=rem,
                trp_path=eng['trpoke'], bt_path=eng['bt'], fac_module=fm, gj=gj,
                set_arcs=[bt], set_fns=fns['FACILITYHACKMONS'])


# ------------------------------------------------------------------ hooks into lane E2 / R8a
_orig_assemble = E2.assemble
_r8_plan = E2.plan          # lane R8a's wrapper of lane E2's plan


def _assemble(src, base, workdir, tag):
    wd = os.path.join(WORK, STATE['gj'] or 'x', STATE['source'].lower())
    if tag.startswith('cave-') and STATE['source'] == 'LIVE':
        f = STATE['facts']
        blob, syms, sizes = lglink.link_cave(src, base, wd, tag, STATE['gj'], f['fmt'], f['trp'], [f['bt']],
                                             [r[:3] for r in f['rem']], f['read'], f['mt'])
        LAST['sizes'] = sizes
        LAST['syms'] = syms
        LAST['blob'] = blob
        return blob, syms
    return _orig_assemble(src, base, wd, tag)


def _plan(d, g, with_f255, with_fh, workdir):
    gj = B7.GAMES[bytes(d[0x0C:0x10]).decode()][1]
    STATE['gj'] = gj
    if STATE['source'] == 'LIVE':
        STATE['facts'] = game_facts(d, g, gj)
    r = _r8_plan(d, g, with_f255, with_fh, workdir)
    LAST['edits'] = []
    if STATE['source'] == 'LIVE' and r['cave_syms']:
        hook = r['cave_syms']['lg_hook'] | 1
        f = STATE['facts']
        for blk in ('REMATCH', 'FACILITYHACKMONS'):
            if blk not in R8.CUR['blocks']:
                continue
            for reg, lit, what in f['hooks'][blk]:
                e = (reg, lit, struct.pack('<I', f['read']).hex(), struct.pack('<I', hook).hex(), 'LIVE: ' + what, blk)
                r['edits'] = r['edits'] + [e]
                LAST['edits'].append(e)
    return r


_orig_install = E2.install_cave
MOVE_MARGIN = 0x2000        # room kept free after the ARM9 beyond its size with the cave (compressed ARM9 varies by mix)


def _install(d, blob, ovt_at):
    """LIVE: the cave holds the generator and its table, so the ARM9 grows by about 16 KB. The files right after the ARM9
    (the first overlay files) move to a fixed slot after the moved overlay table, in every non-empty mix, so the layout
    stays the same for every mix. The FAT entries are updated; nothing else refers to file offsets."""
    if STATE['source'] == 'LIVE':
        a9, a9s = u32(d, 0x20), u32(d, 0x2C)
        need_end = a9 + STATE['a9_base_size'] + len(blob) + MOVE_MARGIN
        fat, fsz = u32(d, 0x48), u32(d, 0x4C)
        for k, x in ((0x30, 'ARM7'), (0x40, 'FNT'), (0x48, 'FAT')):
            if a9 < u32(d, k) < need_end:
                raise SystemExit('%s sits right after the ARM9; not moved by this lane' % x)
        mv = sorted((u32(d, fat + 8 * i), u32(d, fat + 8 * i + 4), i) for i in range(fsz // 8)
                    if a9 < u32(d, fat + 8 * i) < need_end and u32(d, fat + 8 * i + 4) > u32(d, fat + 8 * i))
        at = ovt_at + B7.al(u32(d, 0x54))
        moved = []
        for s, e, i in mv:
            if set(d[at:at + (e - s)]) - {0xFF}:
                raise SystemExit('moved-file slot 0x%X is not free' % at)
            d[at:at + (e - s)] = d[s:e]
            d[s:e] = b'\xff' * (e - s)
            struct.pack_into('<II', d, fat + 8 * i, at, at + (e - s))
            moved.append((i, s, at, e - s))
            at = B7.al(at + (e - s))
        LAST['moved'] = moved
        LAST['used_end'] = at
    return _orig_install(d, blob, ovt_at)


E2.assemble = _assemble
E2.plan = _plan
E2.install_cave = _install


TABLES = os.path.join(HERE, 'build', 'tables')


def hack_table(src, key):
    """The hack's own generator table (from its personal/move/evolution NARCs, move names and type chart)."""
    import hashlib
    gj = H.HACKS[key][2]
    blob, names = GT.build_rom(gj, src, 4)
    os.makedirs(TABLES, exist_ok=True)
    p = os.path.join(TABLES, '%s-%s.lgt' % (key, hashlib.sha1(blob).hexdigest()[:12]))
    if not os.path.exists(p):              # written atomically: parallel gate processes share this folder
        t = '%s.%d.tmp' % (p, os.getpid())
        json.dump(names, open(t + 'n', 'w'), indent=0)
        os.replace(t + 'n', p[:-4] + '.names.json')
        open(t, 'wb').write(blob)
        os.replace(t, p)
    return gj, p, names


def build(src, blocks, key, source=None):
    STATE['source'] = source or SOURCE
    STATE['a9_base_size'] = u32(src, 0x2C)
    LAST['moved'], LAST['used_end'] = [], None
    gj, tab, names = hack_table(src, key)
    lglink.TABLE[gj] = tab
    try:
        d, info = H.build(src, blocks, key)
    finally:
        STATE['source'] = SOURCE
        lglink.TABLE.pop(gj, None)
    if (source or SOURCE) == 'LIVE' and blocks:
        d = bytearray(d)
        struct.pack_into('<I', d, 0x80, LAST['used_end'])
        B7.fix_header_crc(d)
        info['live'] = dict(facts=STATE['facts'], moved=list(LAST['moved']), used_end=LAST['used_end'], sizes=LAST.get('sizes'),
                            edits=list(LAST['edits']), syms={k: v for k, v in LAST.get('syms', {}).items() if k.startswith('lg_')},
                            table=tab, table_report=names['rom_report'])
    return d, info


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('hack', choices=sorted(H.HACKS))
    ap.add_argument('rom')
    ap.add_argument('--out')
    ap.add_argument('--blocks')
    ap.add_argument('--source', choices=['LIVE', 'POOL'])
    a = ap.parse_args()
    blocks = [b.strip() for b in a.blocks.split(',') if b.strip()] if a.blocks is not None else list(H.BLOCKS)
    src = open(a.rom, 'rb').read()
    d, info = build(src, blocks, a.hack, a.source)
    if a.out:
        if os.path.abspath(a.out) == os.path.abspath(a.rom) or os.path.exists(a.out):
            raise SystemExit('refusing to overwrite')
        open(a.out, 'wb').write(d)
    print(H.HACKS[a.hack][3], a.source or SOURCE, ','.join(blocks), B7.sha1(d))


if __name__ == '__main__':
    sys.exit(main())
