#!/usr/bin/env python3
"""Lane R2-rom-g45 host harness (system python3: unicorn 2 + ctypes). Runs the patched ARM9 and the ITCM cave of an
all-blocks build on synthetic memory, CPU instructions only (no game, no emulator with a ROM, no hardware).
Stubbed: the game's archive reader (copies the trainer party the build holds), its MT (known seeds), and the
functions the post-create step calls (Pokemon_InitWith / Pokemon_SetValue / Pokemon_CalcLevelAndStats in Gen 4;
TrainerUtil_SetupPkm / PokeParty_SetParam / PokeParty_SetNature / PokeParty_RecalcStats in Gen 5), which only record
their arguments. Checks: the BL sites in the ARM9 go to the cave; for rematch trainers the personality / nature,
ability bit and the six EVs reach the game's functions as the generator (LIVE, host liblg.so, same seed) or the baked
team (POOL) says; other trainers pass through untouched.  usage: uc_pc.py <dump.json>"""
import base64, ctypes, json, os, struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *

HERE = os.path.dirname(os.path.abspath(__file__))
LG = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'rematch', 'livegen-q14'))
LIB = ctypes.CDLL(os.path.join(LG, 'build', 'check', 'liblg.so'))
LIB.lg_generate.restype = ctypes.c_int
STOP, SCR, MON = 0x01000000, 0x023F0000, 0x023F1000
ub = base64.b64decode


def bl_target(b, ram, site):
    o = site - ram
    h1, h2 = struct.unpack_from('<HH', b, o)
    off = ((h1 & 0x7FF) << 12) | ((h2 & 0x7FF) << 1)
    if off & 0x400000:
        off -= 0x800000
    return site + 4 + off


def gen_members(table, theme, seed):
    r = bytearray(36)
    r[0], r[1], r[2], r[3], r[4], r[5] = 0, theme, 0xFF, 6, 0, 0
    struct.pack_into('<I', r, 8, seed)
    out = ctypes.create_string_buffer(240)
    n = LIB.lg_generate(table, bytes(r), out, None, None)
    res = []
    for i in range(max(n, 0)):
        m = out.raw[40 * i:40 * i + 40]
        slot = m[20] if m[20] != 0xFF else 0
        ev = struct.unpack_from('<H', m, 26)[0]
        res.append((m[21], slot, min(ev, 255)))
    return res


class M:
    def __init__(s, J):
        s.J = J
        s.u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        s.u.mem_map(0x01FF8000, 0x8000)
        s.u.mem_map(0x02000000, 0x400000)
        s.u.mem_map(0x027E0000, 0x10000)
        s.u.mem_map(STOP, 0x1000)
        s.u.mem_write(J['itcm'][0], ub(J['itcm'][1]))
        s.u.mem_write(J['arm9'][0], ub(J['arm9'][1]))
        F = J['find']
        s.stubs = {J['read'] & ~1: 'read', J['mt'] & ~1: 'mt'}
        if J['fmt'] == 5:
            s.stubs.update({F['setup'] & ~1: 'setup', F['setparam'] & ~1: 'setparam', F['setnature'] & ~1: 'setnature', F['recalc'] & ~1: 'recalc'})
        else:
            s.stubs.update({F['init'] & ~1: 'init', F['setvalue'] & ~1: 'setvalue', F['calcstats'] & ~1: 'calc'})
        s.log, s.seeds, s.bad = [], [], []
        s.u.hook_add(UC_HOOK_CODE, s._code)
        s.u.hook_add(UC_HOOK_MEM_WRITE, s._w)
        S = J['syms']
        s.ok_w = [(0x027E0000, 0x10000), (SCR, 0x100), (S['pc_ram'], 0x40)] + ([(S['lg_ram'], 0x800)] if 'lg_ram' in S else [])

    def _w(s, uc, access, addr, size, value, data):
        if not any(a <= addr < a + n for a, n in s.ok_w):
            s.bad.append(addr)

    def _code(s, uc, addr, size, data):
        if addr == STOP:
            uc.emu_stop()
            return
        k = s.stubs.get(addr)
        if not k:
            return
        r = [uc.reg_read(x) for x in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)]
        sp = uc.reg_read(UC_ARM_REG_SP)
        if k == 'read':
            dst, arc, idx = r[:3]
            s.log.append(('read', arc, idx))
            blob = ub(s.J['trp'][str(idx)]) if (arc == s.J['trp_arc'] and str(idx) in s.J['trp']) else b'\x55' * 108
            uc.mem_write(dst, blob[:108])
        elif k == 'mt':
            uc.reg_write(UC_ARM_REG_R0, s.seeds.pop(0) if s.seeds else 0xDEADBEEF)
        elif k == 'init':
            st = struct.unpack('<4I', uc.mem_read(sp, 16))
            s.log.append(('init', r[0], r[1], r[2], r[3]) + st)
        elif k == 'setvalue':
            s.log.append(('setvalue', r[0], r[1], uc.mem_read(r[2], 1)[0]))
        elif k == 'calc':
            s.log.append(('calc', r[0]))
        elif k == 'setup':
            s.log.append(('setup',) + tuple(r))
        elif k == 'setparam':
            s.log.append(('setparam', r[0], r[1], r[2]))
        elif k == 'setnature':
            s.log.append(('setnature', r[0], r[1]))
        elif k == 'recalc':
            s.log.append(('recalc', r[0]))
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))

    def call(s, fn, args, stack=()):
        u = s.u
        for reg, v in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3), args):
            u.reg_write(reg, v)
        sp = 0x027EF000
        u.mem_write(sp, b''.join(struct.pack('<I', v) for v in stack) or b'\0')
        u.reg_write(UC_ARM_REG_SP, sp)
        u.reg_write(UC_ARM_REG_LR, STOP | 1)
        u.emu_start(fn | 1, STOP, count=60_000_000)


def main():
    J = json.load(open(sys.argv[1]))
    fmt, S, F = J['fmt'], J['syms'], J['find']
    A9ram, A9 = J['arm9'][0], ub(J['arm9'][1])
    table = open(J['table'], 'rb').read()
    fails = cases = 0
    for reg, site, old, new, what in J['edits']:
        cases += 1
        t = bl_target(A9, A9ram, site)
        want = S['pc_load'] if 'pc_load' in what else S['pc_setup' if fmt == 5 else 'pc_init']
        if t != want & ~1 or A9[site - A9ram:site - A9ram + 4].hex() != new:
            fails += 1
            print('SITE FAIL 0x%08X -> 0x%08X (want 0x%08X)' % (site, t, want))
    if len(J['edits']) != 5:
        fails += 1
        print('expected 5 post-create sites, got %d' % len(J['edits']))
    m = M(J)
    seed = 0x2468ACE1
    ranges = [tuple(x) for x in J['rng']]
    rem = {(a, b): th for a, b, th in J['rem']}
    for tid in sorted(int(t) for t in J['trp']):
        lead = [i for i, (a, b) in enumerate(ranges) if a <= tid <= b]
        seed = (seed * 1103515245 + 12345) & 0xFFFFFFFF
        m.seeds, m.log = [seed], []
        m.call(S['pc_load'], (tid, SCR))
        cases += 1
        if not lead:
            exp = None
        else:
            i = lead[0]
            a, b = ranges[i]
            team = (tid - a) % J['n_teams']
            exp = []
            for x in J['data'][i][team]:
                e = ub(x)
                exp.append(((e[0] & 0x1F) if e[0] & 0x80 else 0xFF, ((e[0] >> 5) & 3) if e[0] & 0x80 else 0xFF, e[1]))
            if J['source'] == 'LIVE':
                g = gen_members(table, rem[(a, b)], seed)
                for k, v in enumerate(g):
                    exp[k] = v
        reads = [x for x in m.log if x[0] == 'read']
        if len(reads) != 1 or reads[0][2] != tid:
            fails += 1
            print('tid %d: reader calls %s' % (tid, reads))
        for k in range(6):
            m.log = []
            pid = ((0x3A5C + 0x1111 * k + tid) & 0xFFFF) << 8 | (0x88 if k % 2 else 0x78)
            if fmt == 5:
                m.call(S['pc_setup'], (tid, MON, 0, 0x10))
                calls = list(m.log)
                ok = calls and calls[0] == ('setup', tid, MON, 0, 0x10)
                rest = calls[1:]
                if exp is None:
                    ok = ok and not rest
                else:
                    nat, slot, ev = exp[k]
                    want = [('setparam', MON, p, ev) for p in range(0x0D, 0x13)] if ev else []
                    if nat < 25:
                        want.append(('setnature', MON, nat))
                    elif ev:
                        want.append(('recalc', MON))
                    ok = ok and rest == want
            else:
                m.call(S['pc_init'], (MON, 25, 100, 31), (1, pid, 2, 0))
                calls = list(m.log)
                ok = bool(calls) and calls[0][0] == 'init' and calls[0][1:5] == (MON, 25, 100, 31) and calls[0][5] == 1 \
                    and calls[0][7:9] == (2, 0)
                got = calls[0][6] if ok else None
                if exp is None:
                    ok = ok and got == pid and len(calls) == 1
                else:
                    nat, slot, ev = exp[k]
                    lo = pid & 0xFF
                    if fmt != 3 and slot <= 2:
                        lo = (lo & ~1) | (1 if slot else 0)
                    ok = ok and (got & 0xFF) == lo and (nat > 24 or got % 25 == nat) and got >> 8 <= 0xFFFFFF \
                        and abs((got >> 8) - (pid >> 8)) < 25
                    want = [('setvalue', MON, p, ev) for p in range(13, 19)] + [('calc', MON)] if ev else []
                    ok = ok and calls[1:] == want
            cases += 1
            if not ok:
                fails += 1
                print('tid %d member %d FAIL exp %s calls %s' % (tid, k, exp and exp[k], m.log))
    if m.bad:
        fails += 1
        print('writes outside the stack / scratch / cave state:', sorted(set(hex(x) for x in m.bad))[:10])
    print('%s %s: %d cases, %d FAIL' % (J['game'], J['source'], cases, fails))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
