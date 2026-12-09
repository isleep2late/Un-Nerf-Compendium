#!/usr/bin/env python3
import argparse
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from g4lib import *
import games4 as G
import dpscr

SELF_TEXT = 'Want to trade with yourself?\nYour Pokémon comes right back!'
GOT_TEXT = '{STRVAR_1 3, 0, 0} received the {STRVAR_1 0, 1, 0}!'
FULL_TEXT = 'You can’t carry any more Pokémon\nwith you right now.'
TAKEN_TEXT = 'You already have that one.'
FOSSIL_ROWS = ((bytes.fromhex('0000190000000c00') + b'\x0a\x08', bytes.fromhex('190019000c000c00') + b'\x0a\x08'),
               (bytes.fromhex('190000000c000000') + b'\x08\x08', bytes.fromhex('190019000c000c00') + b'\x08\x08'))


def once(s, old, new, what):
    if s.count(old) != 1:
        raise SystemExit('%s: expected one match, found %d' % (what, s.count(old)))
    return s.replace(old, new)


class PtAsm:
    def __init__(self, tree, work):
        self.tree = tree
        self.build = os.path.join(tree, 'build')
        self.work = work
        exe = shutil.which('arm-none-eabi-gcc')
        self.gcc = os.environ.get('PT_GCC', exe)
        self.objcopy = os.environ.get('PT_OBJCOPY', shutil.which('arm-none-eabi-objcopy'))

    def source(self, name):
        return open(os.path.join(self.tree, 'res/field/scripts/%s.s' % name), encoding='utf-8').read()

    def assemble(self, name, text):
        d = tempfile.mkdtemp(dir=self.work)
        src = os.path.join(d, name + '.s')
        open(src, 'w', encoding='utf-8').write(text)
        subprocess.run(['bash', os.path.join(self.tree, 'tools/scripts/make_script_bin.sh'), '-i', os.path.join(self.tree, 'include'),
                        '-i', os.path.join(self.tree, 'asm'), '-i', self.build, '-i', os.path.join(self.tree, 'res/field/scripts'),
                        '--enumproc', os.path.join(self.build, 'tools/enumproc/enumproc'), '--assembler', self.gcc, '--objcopy', self.objcopy,
                        '--out-dir', d, src], check=True, cwd=d)
        b = open(os.path.join(d, name), 'rb').read()
        shutil.rmtree(d)
        return b

    def edit(self, rom, member, name, fn):
        cur = rom.member(G.PT_SCR, member)
        text = self.source(name)
        if self.assemble(name, text) != cur:
            raise SystemExit('%s (member %d) in this ROM is not the one the decompilation builds' % (name, member))
        rom.set_member(G.PT_SCR, member, self.assemble(name, fn(text)))


def pt_starters(rom, asm, cfg):
    got, full, taken = rom.add_lines(G.PT_MSG, cfg['r201_bank'], [GOT_TEXT, FULL_TEXT, TAKEN_TEXT])
    flags = cfg['starter_flags']

    def fn(s):
        s = once(s, 'Route201_Briefcase:\n    LockAll\n',
                 'Route201_Briefcase:\n    GetPlayerStarterSpecies VAR_0x8000\n    GoToIfNe VAR_0x8000, 0, UncStarters_Briefcase\n    LockAll\n', 'briefcase')
        s = once(s, 'Route201_OnTransition:\n', 'Route201_OnTransition:\n    Call UncStarters_Reveal\n', 'on transition')
        body = ['UncStarters_Briefcase:', '    LockAll']
        for sp, fl in zip(cfg['starters'], flags):
            body.append('    CallIfEq VAR_0x8000, %d, UncStarters_Mark%d' % (sp, sp))
        body += ['    GetPartyCount VAR_RESULT', '    GoToIfEq VAR_RESULT, 6, UncStarters_PartyFull',
                 '    FadeScreenOut', '    WaitFadeScreen', '    StartChooseStarterScene', '    SaveChosenStarter', '    ReturnToField',
                 '    FadeScreenIn', '    WaitFadeScreen', '    GetPlayerStarterSpecies VAR_0x8001', '    SetVar VAR_PLAYER_STARTER, VAR_0x8000']
        for sp in cfg['starters']:
            body.append('    GoToIfEq VAR_0x8001, %d, UncStarters_Try%d' % (sp, sp))
        body += ['    GoTo UncStarters_End', '']
        for sp, fl in zip(cfg['starters'], flags):
            body += ['UncStarters_Mark%d:' % sp, '    SetFlag %s' % fl, '    Return', '',
                     'UncStarters_Try%d:' % sp, '    GoToIfSet %s, UncStarters_Taken' % fl, '    SetFlag %s' % fl,
                     '    GoTo UncStarters_Give', '']
        body += ['UncStarters_Give:', '    GivePokemon VAR_0x8001, 5, ITEM_NONE, VAR_RESULT', '    PlayFanfare SEQ_FANFA4',
                 '    BufferPlayerName 0', '    BufferSpeciesNameFromVar 1, VAR_0x8001, 0, 0', '    Message %d' % got, '    WaitFanfare',
                 '    WaitButton', '    CloseMessage']
        for fl in flags:
            body.append('    GoToIfUnset %s, UncStarters_End' % fl)
        body += ['    SetFlag FLAG_HIDE_ROUTE_201_BRIEFCASE', '    RemoveObject LOCALID_BRIEFCASE', '    GoTo UncStarters_End', '',
                 'UncStarters_Taken:', '    Message %d' % taken, '    WaitButton', '    CloseMessage', '    GoTo UncStarters_End', '',
                 'UncStarters_PartyFull:', '    Message %d' % full, '    WaitButton', '    CloseMessage', '    GoTo UncStarters_End', '',
                 'UncStarters_End:', '    ReleaseAll', '    End', '',
                 'UncStarters_Reveal:', '    GetPlayerStarterSpecies VAR_MAP_LOCAL_0', '    GoToIfEq VAR_MAP_LOCAL_0, 0, UncStarters_RevealEnd']
        for fl in flags:
            body.append('    GoToIfUnset %s, UncStarters_RevealShow' % fl)
        body += ['    Return', '', 'UncStarters_RevealShow:', '    ClearFlag FLAG_HIDE_ROUTE_201_BRIEFCASE', '    Return', '',
                 'UncStarters_RevealEnd:', '    Return', '']
        return s.rstrip('\n') + '\n\n' + '\n'.join(body)
    asm.edit(rom, cfg['r201_scr'], 'scripts_route_201', fn)
    return {'bank': cfg['r201_bank'], 'lines': [got, full, taken], 'flags': flags}


def pt_self_trade(rom, asm, cfg):
    t = cfg['trade']
    ask, = rom.add_lines(G.PT_MSG, t['bank'], [SELF_TEXT])

    def fn(s):
        lab = t['done_label']
        s = once(s, '%s:\n    Message' % lab, '%s:\n    Message %d\n    ShowYesNoMenu VAR_RESULT\n    GoToIfEq VAR_RESULT, MENU_YES, UncSelf_Trade\n    Message' % (lab, ask), 'done branch')
        body = ['UncSelf_Trade:', '    CloseMessage', '    FadeScreenOut', '    WaitFadeScreen', '    SelectPokemonToTrade', '    FadeScreenIn',
                '    WaitFadeScreen', '    GoToIfEq VAR_RESULT, 0xFF, UncSelf_End', '    SetVar VAR_0x8004, VAR_RESULT',
                '    GetPartyMonSpecies VAR_0x8004, VAR_0x8005', '    GoToIfEq VAR_0x8005, 0, UncSelf_End', '    GoToIfEq VAR_0x8005, 494, UncSelf_End',
                '    InitNPCTrade %s' % t['id'], '    AddVar VAR_0x8004, 0x80', '    StartNPCTrade VAR_0x8004', '    FinishNPCTrade',
                '    ReleaseAll', '    End', '', 'UncSelf_End:', '    ReleaseAll', '    End', '']
        return s.rstrip('\n') + '\n\n' + '\n'.join(body)
    asm.edit(rom, t['scr'], t['name'], fn)
    return {'bank': t['bank'], 'line': ask, 'trade': t['id']}


def fossils(rom, ov):
    o = overlay_entry(rom.d, ov)
    if o['flag'] & 0x01000000:
        raise SystemExit('overlay %d is compressed' % ov)
    b = rom.d[o['off']:o['end']]
    out = []
    for old, new in FOSSIL_ROWS:
        k = bytes(b).find(old)
        if k < 0 or bytes(b).find(old, k + 1) >= 0:
            raise SystemExit('fossil row not found once in overlay %d' % ov)
        rom.d[o['off'] + k:o['off'] + k + len(new)] = new
        out.append(hex(o['ram'] + k))
    return out


def sig_find(a, sig):
    pat = [None if sig[2 * i:2 * i + 2] == '..' else int(sig[2 * i:2 * i + 2], 16) for i in range(len(sig) // 2)]
    head = bytes(pat[:6])
    out = []
    k = a.find(head)
    while k >= 0:
        if k % 2 == 0 and all(p is None or a[k + i] == p for i, p in enumerate(pat)):
            out.append(k)
        k = a.find(head, k + 1)
    return out


def bl_list(code, base, start, n):
    out = []
    for q in range(start - base, start - base + n - 2, 2):
        t = bl_target(code, q, base)
        if t is not None and code[q + 3] & 0xF8 == 0xF8:
            out.append(t)
    return out


def resolve(rom, g, a):
    ram = rom.h['arm9_ram']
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
    fill = code_at(rom.d, a, ram, S['t4_fill'], 0x40)
    fb = bl_list(fill, S['t4_fill'], S['t4_fill'], 0x40)
    S['t4_party'] = fb[0]
    if fb[1] != S['t4_partymon']:
        raise SystemExit('trade fill does not call the party getter first')
    return start, S


def native(rom, g, work):
    d = rom.d
    ram = rom.h['arm9_ram']
    a, mp = arm9_plain(d)
    start, S = resolve(rom, g, a)
    arena, lit = find_arena(a, mp, ram)
    defs = dict(S)
    defs['T4_FS_SAVE'] = g['fs_save']
    if g['poketch']:
        defs['T4_POKETCH'] = 1
    blob, syms, dis = compile_cave(os.path.join(HERE, 'src', 'self4.c'), arena, defs, b'', work)
    so = start - ram
    hits = [i for i in range(so, so + 0x48, 4) if u32(a, i) == S['t4_orig'] | 1]
    if len(hits) != 1:
        raise SystemExit('task literal found %d times' % len(hits))
    struct.pack_into('<I', a, hits[0], syms['t4_task'] | 1)
    info = install_cave(d, a, mp, blob, arena, lit)
    info.update(cave=hex(arena), task=hex(syms['t4_task']), literal=hex(ram + hits[0]), bytes=len(blob), code=blob.hex(),
                syms=dict((k, hex(v)) for k, v in S.items()))
    return info


def code_at(d, a, ram, addr, n):
    if ram <= addr < ram + len(a):
        return bytes(a[addr - ram:addr - ram + n])
    h = header(d)
    for i in range(h['ovt9_size'] // 32):
        o = overlay_entry(d, i)
        if o['ram'] <= addr < o['ram'] + o['size'] and not o['flag'] & 0x01000000:
            return bytes(d[o['off'] + addr - o['ram']:o['off'] + addr - o['ram'] + n])
    raise SystemExit('address %08X not in arm9 or an uncompressed overlay' % addr)


def build(src, out, report, tree=None, no_choices=False, no_self=False):
    data = open(src, 'rb').read()
    rom = Rom(data)
    g = G.GAMES.get(rom.code)
    if g is None:
        raise SystemExit('unsupported game %s' % rom.code)
    rep = {'game': g['name'], 'input_sha1': sha1(data)}
    work = tempfile.mkdtemp()
    try:
        if g['kind'] == 'pt':
            asm = PtAsm(tree or G.PT_TREE, work)
            if not no_choices:
                rep['starters'] = pt_starters(rom, asm, g)
            if not no_self:
                rep['self_trade'] = pt_self_trade(rom, asm, g)
        else:
            if not no_choices:
                rep['starters'] = dpscr.starters(rom, g, [GOT_TEXT, FULL_TEXT, TAKEN_TEXT])
            if not no_self:
                rep['self_trade'] = dpscr.self_trade(rom, g, SELF_TEXT)
        rom.commit_narcs()
        rep['files'] = rom.log
        if not no_choices:
            rep['fossils'] = fossils(rom, g['mining_ov'])
        if not no_self:
            rep['native'] = native(rom, g, work)
    finally:
        shutil.rmtree(work)
    fix_header_crc(rom.d)
    open(out, 'wb').write(rom.d)
    rep['output_sha1'] = sha1(rom.d)
    json.dump(rep, open(report, 'w'), indent=1)
    print(g['name'], rep['output_sha1'])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('rom')
    ap.add_argument('out')
    ap.add_argument('report')
    ap.add_argument('--pt-tree')
    ap.add_argument('--no-choices', action='store_true')
    ap.add_argument('--no-self-trade', action='store_true')
    a = ap.parse_args()
    build(a.rom, a.out, a.report, a.pt_tree, a.no_choices, a.no_self_trade)


if __name__ == '__main__':
    main()
