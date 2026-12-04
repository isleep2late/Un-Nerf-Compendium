#!/usr/bin/env python3
"""Lane K4 (hacks-gen45-live): LIVE (on-the-fly, default) / POOL sub-switch of REMATCH and FACILITYHACKMONS for the
Gen 5 hacks Blaze Black 2 Redux 1.4.1 and Volt White 2 Redux 1.4.1 (and their EVless builds). UNTESTED DRAFT.

    SOURCE = "LIVE"   teams/sets generated in the game when read, by the shared generator (rematch/livegen, linked
                      unchanged) with a table built from THIS HACK's own data (base stats, types incl. Redux's Fairy
                      type 17, abilities, evolutions, move data and replaced moves, the 18x18 type chart in ov167):
                      ../tools/gen_tables.py build_rom(), a copy of the shared gen_tables.py with a from-ROM source.
    SOURCE = "POOL"   exactly lane H1's build (lane R8c + R8a over lane E2), byte for byte.

Copy of lane W3-gen4-5's live_gen5.py, wrapped around lane H1's h1_gen5.py (copy in ../h1_gen5.py; BLOCKS list there,
one line per block). Every LIVE site is found by code shape in the hack (W3's rules). Only build() changed: it takes
the hack key, builds the hack's table first, then runs W3's live pass over H1's build.
"""
import argparse, json, os, struct, sys

SOURCE = "LIVE"      # "LIVE" (default) or "POOL"

HERE = os.path.dirname(os.path.abspath(__file__))
LANE = os.path.join(HERE, '..')
PG = os.path.join(LANE, '..')
WORK = os.path.join(HERE, 'build', os.environ.get('K4_TAG', 'main'))   # one build folder per gate process (they run in parallel)
sys.path.insert(0, os.path.join(LANE, 'tools'))
sys.path.insert(0, os.path.join(PG, 'e2-gen45', 'gen5'))
import e2gen5 as _E2              # noqa: E402
_orig_arm_words = _E2.arm_words


def _arm_words(src, workdir, tag):   # earlier lanes' helper assembly goes to this lane's build folder, never theirs
    return _orig_arm_words(src, os.path.join(WORK, 'helpers', os.path.basename(workdir)), tag)


_E2.arm_words = _arm_words
sys.dont_write_bytecode = True
sys.path.insert(0, LANE)
import h1_gen5 as H               # noqa: E402  lane H1 (copy): Redux keys, name-bank rule, R8a display copy, E2 blocks
import display_gen5 as R8         # noqa: E402  the copy H1 imports (../gen5/display_gen5.py)
import lglink                     # noqa: E402  lane W3's linker (copy, + TABLE)
import gen_tables as GT           # noqa: E402  shared gen_tables.py copy + from-ROM source
B7, C6 = R8.B7, R8.C6
from gen5_postgame import Rom, narc_parse   # noqa: E402

BLZ = os.path.join(PG, 'gen5', 'bcaps', 'blz')
ITCM = 0x01FF8000
STATE = {'source': SOURCE}
TRP = {'bw1': (93, 'a/0/9/3'), 'bw2': (92, 'a/0/9/2')}
SETS = {'bw1': {214: 'a/2/1/4'}, 'bw2': {211: 'a/2/1/1', 250: 'a/2/5/0', 253: 'a/2/5/3', 256: 'a/2/5/6'}}
MT = {'bw2': (0x128, bytes.fromhex('f8b542480168272080010958')), 'bw1': (0x14C, bytes.fromhex('10402de934419fe5000094e5'))}


def u32(b, o):
    return struct.unpack_from('<I', b, o)[0]


def facts(c, gj, n_trainers):
    fam = c.fam
    A, ram = bytes(c.arm9), c.a9_ram
    trp, trp_path = TRP[fam]
    cand = []
    for q in range(0, len(A) - 10, 2):
        if A[q + 1] == 0x4B and A[q + 2:q + 6] == bytes.fromhex('021c081c') and A[q + 6] == trp and A[q + 7] == 0x21 \
                and A[q + 8:q + 10] == bytes.fromhex('1847'):
            L = ((q + 4) & ~3) + A[q] * 4
            cand.append((ram + q, ram + L, u32(A, L)))
    if len(cand) != 1:
        raise SystemExit('TrainerData_ReadParty wrapper found %d times' % len(cand))
    read = cand[0][2]
    hooks = {'REMATCH': [(None, cand[0][1], 'TrainerData_ReadParty wrapper 0x%08X: GFL_ArcSysRead literal -> lg_hook' % cand[0][0])],
             'FACILITYHACKMONS': []}
    set_fns = []
    for k, v in sorted(c.ov.items()):
        for fn, la, code, pre in lglink.tail_wrappers(bytes(v['data']), v['ram'], read):
            if fam == 'bw2' and code == bytes.fromhex('014b1847') and pre == bytes.fromhex('031c081c191c'):
                hooks['FACILITYHACKMONS'].append((k, la, 'BtlInst_ReadPokemonData 0x%08X (overlay %d): GFL_ArcSysRead literal -> lg_hook' % (fn - 6, k)))
                set_fns.append(('ov%d' % k, fn - 6, 'swap5', 211))
            if fam == 'bw1' and code == bytes([0x01, 0x4B, 0x0A, 0x1C, 214, 0x21, 0x18, 0x47]):
                hooks['FACILITYHACKMONS'].append((k, la, 'Subway set reader 0x%08X (overlay %d, archive 214): GFL_ArcSysRead literal -> lg_hook' % (fn, k)))
                set_fns.append(('ov%d' % k, fn, 'fixed', 214))
    if len(hooks['FACILITYHACKMONS']) != 1:
        raise SystemExit('facility set reader found %d times' % len(hooks['FACILITYHACKMONS']))
    back, head = MT[fam]
    lits = [i for i in range(0, len(A) - 3, 4) if u32(A, i) == 0x9D2C5680]
    if len(lits) != 1 or A[lits[0] - back:lits[0] - back + len(head)] != head:
        raise SystemExit('GFL_RandomMT not found')
    mt = ram + lits[0] - back + (1 if fam == 'bw2' else 0)
    J = json.load(open(os.path.join(B7.REMATCH_JSON, gj + '.json')))
    per = len(B7.tiers()[1]) * B7.N_TEAMS
    rem = []
    for li, L in enumerate(J['leaders']):
        for t in L['teams'][:B7.N_TEAMS]:
            if len(t['party']) != 6:
                raise SystemExit('%s: a baked team has %d members; LIVE writes 6' % (L['key'], len(t['party'])))
        th = L.get('theme_types') or []
        a = n_trainers + li * per
        rem.append((a, a + per - 1, th[0]['id'] if len(th) == 1 else 0xFF, L['key']))
    return dict(fmt=5, trp=trp, trp_path=trp_path, read=read, mt=mt, hooks=hooks, rem=rem, gj=gj,
                set_arcs=sorted(SETS[fam]), set_paths=SETS[fam], set_fns=set_fns, fns={'REMATCH': [cand[0][0]]},
                fac_ovs=sorted({k for k, la, w in hooks['FACILITYHACKMONS']}))


def live_pass(d, blocks, n_trainers):
    """Append the LIVE cave to the ITCM autoload block and point the wrappers' literals at lg_hook."""
    rom = Rom(bytearray(d))
    c = C6.Caps(rom, BLZ)
    gj = B7.GAMES[rom.code][0]
    f = facts(c, gj, n_trainers)
    lst, start, isz = c.itcm()
    cave = ITCM + isz
    if cave % 0x20:
        raise SystemExit('ITCM end not aligned')
    blob, syms, sizes = lglink.link_cave('', cave, os.path.join(WORK, gj), 'cave-live', gj, 5, f['trp'], f['set_arcs'],
                                         [r[:3] for r in f['rem']], f['read'], f['mt'])
    blob = blob + b'\0' * ((-len(blob)) % 0x20)
    n = len(blob)
    if cave + n > 0x02000000:
        raise SystemExit('ITCM: the LIVE cave needs %d bytes, %d free' % (n, 0x02000000 - cave))
    a = c.arm9
    hits = [i for i in range(0, len(a) - 3, 4) if u32(a, i) == cave]
    if len(hits) != 1:
        raise SystemExit('ITCM arena start literal found %d times' % len(hits))
    struct.pack_into('<I', a, hits[0], cave + n)
    a[start + isz:start + isz] = blob
    lst += n
    struct.pack_into('<I', a, lst + 4, isz + n)
    struct.pack_into('<I', a, c.mp, u32(a, c.mp) + n)
    struct.pack_into('<I', a, c.mp + 4, u32(a, c.mp + 4) + n)
    c.arm9_dirty = True
    hook = syms['lg_hook'] | 1
    rows = [dict(block=b, ram=c.a9_ram + hits[0], old=struct.pack('<I', cave).hex(), new=struct.pack('<I', cave + n).hex(),
                 what='LIVE: ITCM arena start moved past the LIVE cave', reg='arm9') for b in ('REMATCH', 'FACILITYHACKMONS') if b in blocks]
    for blk in ('REMATCH', 'FACILITYHACKMONS'):
        if blk not in blocks:
            continue
        for k, lit, what in f['hooks'][blk]:
            data = c.arm9 if k is None else c.ov[k]['data']
            base = c.a9_ram if k is None else c.ov[k]['ram']
            o = lit - base
            if u32(data, o) != f['read']:
                raise SystemExit('%s literal is not retail' % what)
            struct.pack_into('<I', data, o, hook)
            c.mark(k)
            rows.append(dict(block=blk, ram=lit, old=struct.pack('<I', f['read']).hex(), new=struct.pack('<I', hook).hex(),
                             what='LIVE: ' + what, reg='arm9' if k is None else 'ov%d' % k))
    for name in ('lg_hook', 'lg_generate', 'lg_table'):
        off = syms[name] - cave
        for blk in ('REMATCH', 'FACILITYHACKMONS'):
            if blk in blocks:
                rows.append(dict(block=blk, ram=syms[name], old='', new=blob[off:off + 8].hex(), reg='itcm',
                                 what='LIVE: %s in the ITCM cave (copied from the ARM9 autoload block)' % name))
    moved = make_room(rom, c, u32(rom.d, 0x20) + u32(rom.d, 0x2C) + n + 0x400)
    _orig_wb(c)
    return bytes(rom.d), dict(moved=moved, facts=f, rows=rows, sizes=sizes, cave=cave, cave_size=n,
                              syms={k: v for k, v in syms.items() if k.startswith('lg_')})


def place(rom, size):
    """A 0x200-aligned free (0xFF) slot for size bytes, chosen as gen5_postgame.Rom.replace_fid chooses one
    (below the DSi area if it fits, else after the data); updates the header sizes the same way."""
    d = rom.d
    used = u32(d, 0x80)
    twl = d[0x12] & 2
    twl_start = u32(d, 0x1C0) if twl else 0
    ntr_end = max([used] + [e for s, e in (rom.fat(i) for i in range(rom.fat_sz // 8)) if not twl_start or e <= twl_start])
    gap_a = (ntr_end + 0x1FF) & ~0x1FF
    cands = []
    if twl and twl_start and gap_a + size <= twl_start:
        cands.append(('below_twl', gap_a))
    cands.append(('after_data', (rom.data_end() + 0x1FF) & ~0x1FF))
    for where, a in cands:
        b = a + size
        if b > (0x20000 << d[0x14]):
            continue
        if b > len(d):
            d += b'\xff' * (b - len(d))
        if any(x != 0xFF for x in d[a:b]):
            continue
        if where == 'below_twl' or not twl:
            struct.pack_into('<I', d, 0x80, max(used, b))
        else:
            struct.pack_into('<I', d, 0x210, max(u32(d, 0x210), b))
        return a
    raise SystemExit('no free space for %d bytes' % size)


def make_room(rom, c, need_end):
    """The LIVE cave makes the (BLZ-compressed) ARM9 larger: the ARM9 overlay table and the files that start before
    need_end (the first overlay files) move to free space; header and FAT entries are updated."""
    d = rom.d
    a9 = u32(d, 0x20)
    moved = []
    for k, x in ((0x30, 'ARM7'), (0x40, 'FNT'), (0x48, 'FAT'), (0x58, 'ARM7 overlay table'), (0x68, 'banner')):
        if a9 < u32(d, k) < need_end:
            raise SystemExit('%s right after the ARM9; not moved by this lane' % x)
    ovt, ovsz = u32(d, 0x50), u32(d, 0x54)
    if a9 < ovt < need_end:
        to = place(rom, ovsz)
        d[to:to + ovsz] = d[ovt:ovt + ovsz]
        d[ovt:ovt + ovsz] = b'\xff' * ovsz
        struct.pack_into('<I', d, 0x50, to)
        c.ovt_off = to
        for v in c.ov.values():
            v['entry'] += to - ovt
        moved.append(('ARM9 overlay table', ovt, to, ovsz))
    for i in range(rom.fat_sz // 8):
        s, e = rom.fat(i)
        if a9 < s < need_end and e > s:
            data = bytes(d[s:e])
            to = place(rom, e - s)
            d[to:to + (e - s)] = data
            d[s:e] = b'\xff' * (e - s)
            struct.pack_into('<II', d, rom.fat_off + 8 * i, to, to + (e - s))
            moved.append(('file %d' % i, s, to, e - s))
    struct.pack_into('<H', d, 0x15E, C6.crc16(d[0:0x15E]))
    return moved


_orig_wb = R8._orig_wb      # round 6 write_back (lane R8a's wrapper adds its display sites; not wanted twice)
_r8_build = B7.build


TABLES = os.path.join(HERE, 'build', 'tables')


def hack_table(src, key):
    import hashlib
    gj = H.HACKS[key][1]
    blob, names = GT.build_rom(gj, src, 5)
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
    try:
        d, info = H.build(src, blocks, key)
    finally:
        STATE['source'] = SOURCE
    if (source or SOURCE) == 'LIVE' and ('REMATCH' in blocks or 'FACILITYHACKMONS' in blocks):
        gj, tab, names = hack_table(src, key)
        lglink.TABLE[gj] = tab
        try:
            T = narc_parse(Rom(bytearray(src)).file(B7.TRD[B7.GAMES[bytes(src[0x0C:0x10]).decode()][2]][0]))[0]
            d, live = live_pass(d, blocks, len(T))
        finally:
            lglink.TABLE.pop(gj, None)
        live['table'], live['table_report'] = tab, names['rom_report']
        info['live'] = live
    return d, info


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('hack', choices=sorted(H.HACKS))
    ap.add_argument('rom')
    ap.add_argument('--out')
    ap.add_argument('--blocks')
    ap.add_argument('--source', choices=['LIVE', 'POOL'])
    a = ap.parse_args()
    blocks = [b.strip() for b in a.blocks.split(',') if b.strip()] if a.blocks is not None else H.blocks_for(a.hack)
    src = open(a.rom, 'rb').read()
    d, info = build(src, blocks, a.hack, a.source)
    if a.out:
        if os.path.abspath(a.out) == os.path.abspath(a.rom) or os.path.exists(a.out):
            raise SystemExit('refusing to overwrite')
        open(a.out, 'wb').write(d)
    print(info['game'], a.source or SOURCE, ','.join(blocks), B7.sha1(d))


if __name__ == '__main__':
    sys.exit(main())
