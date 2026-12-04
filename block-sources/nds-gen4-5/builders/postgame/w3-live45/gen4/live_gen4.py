#!/usr/bin/env python3
"""Lane W3-gen4-5: REMATCH / FACILITYHACKMONS sub-switch LIVE (default) / POOL for Diamond, Pearl, Platinum,
HeartGold and SoulSilver. UNTESTED DRAFT.

    SOURCE = "LIVE"   the team (REMATCH) or set (Battle Tower / Frontier) is generated in the game, at battle start,
                      by the shared on-the-fly generator (rematch/livegen, MultiBot rules) from the game's own MT random
                      numbers, and written over the trainer party / facility set the game has just read.
    SOURCE = "POOL"   the blocks behave exactly as built before (lane R8a over lane E2: baked teams and pool sets).

Edit SOURCE below (or pass --source). The BLOCKS list stays where it was, one line per block, in
../../e2-gen45/gen4/blocks_gen4.py (comment a line out to drop a block); LADDER and N_TEAMS sit right under it.

How LIVE is wired (every site is found by code shape and checked against the retail bytes):
- the game reads a trainer party (Trainer_LoadParty) and a facility set (BattleTower_GetPokemonBase, the Frontier's
  BattleFrontier_GetPokemonBase, D/P's Tower reader) through tail-call wrappers "ldr r3, =ReadWholeMember; bx r3";
  REMATCH points the trainer-party wrapper's literal at lg_hook, FACILITYHACKMONS points the set wrappers' literals
  at lg_hook. lg_hook calls the game's reader first (the baked POOL bytes are still read and stay as the fallback),
  then generates and overwrites them.
- lg_hook, the generator (rematch/livegen/build/ds-thumb/livegen.o, unchanged) and the game's table
  (rematch/livegen/tables/<game>.lgt) are linked after lane E2's helpers into lane E2's ITCM code cave, which is in
  every non-empty block mix, so the ARM9, the header and its CRC stay the same across mixes and the add-ons stack.
- REMATCH: the rematch trainers (one per tier x team, as before) keep their trainer data, levels (the ladder) and
  battle lines; lg_hook replaces species, item, moves (and the HGSS ability bit) of all six with a team generated
  for the leader's type (Champion, Red, Blue: mixed). Difficulty 255 (IVs 31). Nature and EVs: not in the Gen 4
  trainer format (as POOL).
- FACILITYHACKMONS: each set number the facility reads gets a generated set (mode 1: single sets, item clause).
  A 64-entry cache keeps a set for its number, so the game's re-reads (pick, duplicate check, build, Factory rentals
  and swaps) see the same set; the next new sets exclude the last three new sets' species and items, so one
  trainer's sets pass the game's duplicate checks. EV flags 0x3F with lane E2's 1530 split: 255 per stat.
"""
import argparse, json, os, struct, sys

SOURCE = "LIVE"      # "LIVE" (default) or "POOL"

HERE = os.path.dirname(os.path.abspath(__file__))
LANE = os.path.join(HERE, '..')
PG = os.path.join(LANE, '..')
sys.path.insert(0, os.path.join(PG, 'r8a-display', 'gen4'))
sys.path.insert(0, os.path.join(LANE, 'tools'))
import display_gen4 as R8      # noqa: E402  lane R8a (hooks lane E2's build); unchanged
import lglink                  # noqa: E402
B7, E2 = R8.B7, R8.E2
from g4lib import fnt_id, read_file, Narc   # noqa: E402

WORK = os.path.join(HERE, 'build')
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


def build(src, blocks, source=None):
    STATE['source'] = source or SOURCE
    STATE['a9_base_size'] = u32(src, 0x2C)
    LAST['moved'], LAST['used_end'] = [], None
    try:
        d, info = B7.build(src, blocks)
    finally:
        STATE['source'] = SOURCE
    if (source or SOURCE) == 'LIVE' and blocks:
        d = bytearray(d)
        struct.pack_into('<I', d, 0x80, LAST['used_end'])
        B7.fix_header_crc(d)
        info['live'] = dict(facts=STATE['facts'], moved=list(LAST['moved']), used_end=LAST['used_end'], sizes=LAST.get('sizes'),
                            edits=list(LAST['edits']), syms={k: v for k, v in LAST.get('syms', {}).items() if k.startswith('lg_')})
    return d, info


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('rom')
    ap.add_argument('--out')
    ap.add_argument('--blocks')
    ap.add_argument('--source', choices=['LIVE', 'POOL'])
    a = ap.parse_args()
    blocks = [b.strip() for b in a.blocks.split(',') if b.strip()] if a.blocks is not None else list(B7.BLOCKS)
    src = open(a.rom, 'rb').read()
    d, info = build(src, blocks, a.source)
    if a.out:
        if os.path.abspath(a.out) == os.path.abspath(a.rom):
            raise SystemExit('refusing to overwrite the input')
        open(a.out, 'wb').write(d)
    print(info['name'], a.source or SOURCE, ','.join(blocks), B7.sha1(d))


if __name__ == '__main__':
    sys.exit(main())
