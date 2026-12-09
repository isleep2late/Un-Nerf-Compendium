#!/usr/bin/env python3
import argparse
import json
import os
import shutil
import struct
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HGSS = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'gen4_hgss'))
sys.path.insert(0, HERE)
sys.path.insert(0, HGSS)
from g4lib import *
import games4 as G
from dpscr import Asm, entries, append
from takeall4 import sig_find, bl_list
import hgss_unnerf as H

SCR = 'a/0/1/2'
MSG = 'a/0/2/7'
RESULT = 0x800C
V4 = 0x8004
V5 = 0x8005
POKEGET = 1187
EGG = 494
ELM = dict(scr=843, bank=543, flag_got=0x6A, starters=[152, 155, 158], flags=[0x18C, 0x18D, 0x18E])
OAK = dict(scr=740, init_entry=11, cmp=[(8, 4), (8, 5), (9, 3), (9, 5), (10, 3), (10, 4)])
STEVEN = dict(scr=837, bank=537, entry=5, species=[252, 255, 258], flags=[0x230, 0x231, 0x232], items=[17, 18, 19], var=0x4130)
KYLE = dict(scr=864, bank=562, entry=2, flag=0x71, trade=0)

SELF_TEXT = 'Want to trade with yourself?\nYour Pokémon comes right back!{KEEP}'
ELM_ASK = 'Professor Elm said you may take\nanother Pokémon. Which one?{KEEP}'
ELM_NAMES = ['CHIKORITA', 'CYNDAQUIL', 'TOTODILE', 'QUIT']
ELM_GOT = '{STRVAR_1 3, 0, 0} received the\n{STRVAR_1 0, 1, 0} from Professor Elm!'
FULL = 'You can’t carry any more Pokémon\nwith you right now.'
STEVEN_MORE = 'Come back if you would like\nanother one.'


class HAsm(Asm):
    def msg(self, i):
        return self.h(45).by(i)

    def close(self):
        return self.h(50).h(53).h(97).end()


def find(b, pat, what):
    k = b.find(pat)
    if k < 0 or b.find(pat, k + 1) >= 0:
        raise SystemExit('%s not found exactly once' % what)
    return k


def rel_target(b, at):
    return at + 4 + struct.unpack_from('<i', b, at)[0]


def set_rel(b, at, dst):
    struct.pack_into('<i', b, at, dst - (at + 4))


def menu(a, items, flags, cancel_item, var):
    a.h(746).h(750).by(1).by(1).by(0).by(1).h(var)
    for k, (it, f) in enumerate(zip(items, flags)):
        a.if_flag_goto(f, True, 'skip%d' % k)
        a.h(751, it, 255, k)
        a.label('skip%d' % k)
    a.h(751, cancel_item, 255, 3).h(752).h(747)


def elm(rom):
    c = ELM
    ask, n0, n1, n2, quit_, got, full = rom.add_lines(MSG, c['bank'], [ELM_ASK] + ELM_NAMES + [ELM_GOT, FULL])
    b = bytearray(rom.member(SCR, c['scr']))
    p = find(b, struct.pack('<HHHB', 0x20, c['flag_got'], 0x1C, 1), 'Elm starter flag check') + 7
    orig = rel_target(b, p)
    a = HAsm()
    a.label('elm').h(206, 0x4001)
    for s, f in zip(c['starters'], c['flags']):
        a.if_eq_call(0x4001, s, 'mark%d' % s)
    for f in c['flags']:
        a.if_flag_goto(f, False, 'offer')
    a.goto(orig)
    for s, f in zip(c['starters'], c['flags']):
        a.label('mark%d' % s).setflag(f).ret()
    a.label('offer').msg(ask)
    menu(a, [n0, n1, n2], c['flags'], quit_, V4)
    a.h(0x11, V4, 2).goto_if(2, 'quit')
    a.h(332, RESULT).if_eq_goto(RESULT, 6, 'full')
    for k, (s, f) in enumerate(zip(c['starters'], c['flags'])):
        a.if_eq_goto(V4, k, 'give%d' % k)
    a.goto('quit')
    for k, (s, f) in enumerate(zip(c['starters'], c['flags'])):
        a.label('give%d' % k).setflag(f).h(41, V4, s).goto('give')
    a.label('give').h(190).by(0).h(202).by(1).h(V4, 0).by(0).msg(got).h(78, POKEGET).h(79)
    a.h(137, V4, 5, 0, 0, 0, RESULT).close()
    a.label('full').msg(full).close()
    a.label('quit').h(53).h(97).end()
    nb, base = append(b, a)
    set_rel(nb, p, base + a.labels['elm'])
    rom.set_member(SCR, c['scr'], nb)
    return {'lines': [ask, n0, n1, n2, quit_, got, full], 'flags': [hex(f) for f in c['flags']], 'code_at': hex(base)}


def oak(rom):
    c = OAK
    b = bytearray(rom.member(SCR, c['scr']))
    e = entries(b)
    init = e[c['init_entry'] - 1]
    if b[init:init + 6] != struct.pack('<HHH', 0x11, 0x4131, 3):
        raise SystemExit('Oak lab map script not as expected')
    struct.pack_into('<H', b, init, 2)
    done = []
    for ent, val in c['cmp']:
        s = e[ent - 1]
        pat = struct.pack('<HHHHB', 0x11, 0x4131, val, 0x1C, 1)
        k = b.find(pat, s, s + 0x60)
        if k < 0:
            raise SystemExit('Oak ball script %d has no check of %d' % (ent, val))
        struct.pack_into('<H', b, k + 4, 0x7FFF)
        done.append(hex(k))
    rom.set_member(SCR, c['scr'], b)
    return {'map_script_end': hex(init), 'checks_off': done}


def steven(rom):
    c = STEVEN
    more, = rom.add_lines(MSG, c['bank'], [STEVEN_MORE])
    b = bytearray(rom.member(SCR, c['scr']))
    items = b''.join(struct.pack('<HHHH', 751, it, 255, k) for k, it in enumerate(c['items']))
    m = find(b, items, 'Steven menu')
    give = struct.pack('<HHHHHHH', 137, V4, 5, 0, 0, 0, RESULT)
    g = find(b, give, 'Steven GiveMon')
    leave = find(b, struct.pack('<HB', 45, 22) + struct.pack('<HHH', 53, 386, RESULT), 'Steven leave')
    a = HAsm()
    a.label('menu')
    for k, (it, f) in enumerate(zip(c['items'], c['flags'])):
        a.if_flag_goto(f, True, 'skip%d' % k).h(751, it, 255, k).label('skip%d' % k)
    a.ret()
    a.label('give').h(*struct.unpack('<7H', give))
    for s, f in zip(c['species'], c['flags']):
        a.h(0x11, V4, s).h(0x1D).by(1).rel('mark%d' % s)
    a.ret()
    for s, f in zip(c['species'], c['flags']):
        a.label('mark%d' % s).setflag(f).ret()
    a.label('leave')
    for f in c['flags']:
        a.if_flag_goto(f, False, 'more')
    a.msg(22).h(53).h(386, RESULT).goto(leave + 9)
    a.label('more').msg(more).h(50).h(53).h(41, c['var'], 3).h(97).end()
    nb, base = append(b, a)
    struct.pack_into('<H', nb, m, 26)
    set_rel(nb, m + 2, base + a.labels['menu'])
    struct.pack_into('<HHH', nb, m + 6, 0x16, 0, 0)
    set_rel(nb, m + 8, m + 24)
    struct.pack_into('<H', nb, g, 26)
    set_rel(nb, g + 2, base + a.labels['give'])
    struct.pack_into('<HHHH', nb, g + 6, 0x16, 0, 0, 0)
    set_rel(nb, g + 8, g + 14)
    struct.pack_into('<H', nb, leave, 0x16)
    set_rel(nb, leave + 2, base + a.labels['leave'])
    rom.set_member(SCR, c['scr'], nb)
    return {'line': more, 'flags': [hex(f) for f in c['flags']], 'code_at': hex(base)}


def kyle(rom):
    c = KYLE
    ask, = rom.add_lines(MSG, c['bank'], [SELF_TEXT])
    b = bytearray(rom.member(SCR, c['scr']))
    p = find(b, struct.pack('<HHHB', 0x20, c['flag'], 0x1C, 1), 'Kyle trade flag check') + 7
    done = rel_target(b, p)
    a = HAsm()
    a.label('ask').msg(ask).h(746).h(748, RESULT).h(747).h(0x11, RESULT, 0).goto_if(5, done)
    a.h(53).h(174, 6, 1, 0, 0).h(175).h(566).h(351, RESULT).h(150).h(174, 6, 1, 1, 0).h(175)
    a.if_eq_goto(RESULT, 255, 'end')
    a.h(42, V4, RESULT).h(354, V4, V5)
    a.if_eq_goto(V5, 0, 'end').if_eq_goto(V5, EGG, 'end')
    a.h(470).by(c['trade']).h(39, V4, 0x80).h(473, V4).h(474).h(97).end()
    a.label('end').h(97).end()
    nb, base = append(b, a)
    set_rel(nb, p, base + a.labels['ask'])
    rom.set_member(SCR, c['scr'], nb)
    return {'line': ask, 'code_at': hex(base)}


def resolve(d, a, ram):
    g = dict(sig=G.SIGS['HGSS'], evo_idx=G.EVO_IDX_HGSS)
    st = sig_find(a, g['sig']['start'])
    ev = sig_find(a, g['sig']['evo'])
    if len(st) != 1 or len(ev) != 1:
        raise SystemExit('trade task start found %d times, trade evolution task %d times' % (len(st), len(ev)))
    start = ram + st[0]
    orig = u32(a, st[0] + 0x40) & ~1
    S = {'t4_orig': orig}
    tb = bl_list(a, ram, orig, 0x60)
    S['t4_fs'], S['t4_env'], S['t4_fill'] = tb[0], tb[1], tb[2]
    eb = bl_list(a, ram, ram + ev[0], 0x1B0)
    for k, i in g['evo_idx'].items():
        S[k] = eb[i]
    if eb[0] != S['t4_fs'] or eb[1] != S['t4_env'] or eb[g['evo_idx']['t4_options']] != eb[10]:
        raise SystemExit('trade evolution task calls are not as expected')
    hit = []
    for oid in range(u32(d, 0x54) // 32):
        e = H.overlay_entry(d, oid)
        r0, rs = u32(d, e + 4), u32(d, e + 8)
        if r0 <= S['t4_fill'] < r0 + rs:
            o = H.load(d, 'ov%d' % oid)['data']
            fill = bytes(o[S['t4_fill'] - r0:S['t4_fill'] - r0 + 0x40])
            fb = bl_list(fill, S['t4_fill'], S['t4_fill'], 0x40)
            if len(fb) > 1 and fb[1] == S['t4_partymon']:
                hit.append((oid, fb[0]))
    if len(hit) != 1:
        raise SystemExit('trade fill found in %d overlays' % len(hit))
    S['ov_fill'], S['t4_party'] = hit[0]
    return start, S


def native(d, work):
    m = H.load(d, 'arm9')
    a, ram = m['data'], m['ram']
    k = bytes(a).find(H.MP_MAGIC)
    mp = k - 0x1C
    start, S = resolve(d, a, ram)
    arena, lit = find_arena(a, mp, ram)
    defs = dict((k2, v) for k2, v in S.items() if k2.startswith('t4_'))
    defs['T4_FS_SAVE'] = 0xC
    blob, syms, dis = compile_cave(os.path.join(HERE, 'src', 'self4.c'), arena, defs, b'', work)
    so = start - ram
    hits = [i for i in range(so, so + 0x48, 4) if u32(a, i) == S['t4_orig'] | 1]
    if len(hits) != 1:
        raise SystemExit('task literal found %d times' % len(hits))
    return dict(cave=arena, arena_literal=ram + lit, blob=blob.hex(), task_literal=ram + hits[0],
                task_old='%08x' % (S['t4_orig'] | 1), task_new='%08x' % (syms['t4_task'] | 1),
                syms=dict((k2, hex(v)) for k2, v in S.items()))


def recipe(src, rom):
    out = {'scripts': [], 'messages': []}
    for path, (orig, files) in sorted(rom.narcs.items()):
        old = narc_parse(orig)
        for i, (o, n) in enumerate(zip(old, files)):
            if o == n:
                continue
            if path == SCR:
                if len(n) < len(o):
                    raise SystemExit('script %d shrank' % i)
                ow = []
                j = 0
                while j < len(o):
                    if o[j] != n[j]:
                        k = j
                        while k < len(o) and (o[k] != n[k] or (k + 1 < len(o) and o[k + 1] != n[k + 1])):
                            k += 1
                        ow.append([j, n[j:k].hex()])
                        j = k
                    else:
                        j += 1
                out['scripts'].append([i, sha1(o), ow, n[len(o):].hex()])
            else:
                so, lo = msg_decode(o)
                sn, ln = msg_decode(n)
                if so != sn or ln[:len(lo)] != lo:
                    raise SystemExit('message bank %d is not an append' % i)
                out['messages'].append([i, sha1(o), [''.join('%04x' % c for c in l) for l in ln[len(lo):]]])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('rom')
    ap.add_argument('out')
    a = ap.parse_args()
    d = bytearray(open(a.rom, 'rb').read())
    code = header(d)['code']
    if code not in ('IPKE', 'IPGE'):
        raise SystemExit('not HeartGold or SoulSilver USA')
    rom = Rom(bytes(d))
    rep = {'game': code, 'input_sha1': sha1(d)}
    rep['elm'] = elm(rom)
    rep['oak'] = oak(rom)
    rep['steven'] = steven(rom)
    rep['kyle'] = kyle(rom)
    rep.update(recipe(d, rom))
    work = tempfile.mkdtemp()
    try:
        rep['native'] = native(d, work)
    finally:
        shutil.rmtree(work)
    json.dump(rep, open(a.out, 'w'), indent=1)


if __name__ == '__main__':
    main()
