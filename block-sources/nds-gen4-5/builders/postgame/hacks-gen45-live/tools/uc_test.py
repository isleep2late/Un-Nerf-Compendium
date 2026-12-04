#!/usr/bin/env python3
"""Lane K4 copy of lane W3-gen4-5's uc_test.py: the table is the hack's own (path from the dump), plus a check that
the ITCM image holds that table byte for byte and differs from the retail table.
Lane W3-gen4-5 host harness (system python3: unicorn 2 + ctypes). Runs the patched wrappers of a LIVE build, the
ITCM cave (lg_hook + the linked generator + table) on synthetic memory, CPU instructions only: no game, no
emulator with a ROM, no hardware. The game's reader and MT function are stubbed: the reader copies the archive
member the build really holds (dumped by dump_live.py), MT returns a known seed. The written party / set is compared
with a Python model of lg_hook driven by the host build of livegen.c (liblg.so) for the same seed.
usage: uc_test.py <dump.json> [cases]"""
import base64, ctypes, json, os, struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_ARM, UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *

HERE = os.path.dirname(os.path.abspath(__file__))
LG = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'rematch', 'livegen'))
LIB = ctypes.CDLL(os.path.join(LG, 'build', 'check', 'liblg.so'))
LIB.lg_generate.restype = ctypes.c_int
STOP = 0x01000000
SCR = 0x023F0000


def ub(x):
    return base64.b64decode(x)


def lg(table, req):
    out = ctypes.create_string_buffer(240)
    n = LIB.lg_generate(table, bytes(req), out, None, None)
    return n, out.raw


class Model:
    """Python mirror of lg_glue_ds.c."""
    def __init__(self, fmt, rem, table, set_arcs, trp):
        self.fmt, self.rem, self.table, self.set_arcs, self.trp = fmt, rem, table, set_arcs, trp
        self.cache = [[0, 0, b'\0' * 16] for _ in range(64)]   # key, age, set
        self.tick, self.last, self.nlast = 0, [0, 0, 0], 0

    def req(self, mode, theme, size, flags, seed, exsp=(), exit_=()):
        r = bytearray(36)
        r[0], r[1], r[2], r[3], r[4], r[5] = mode, theme, 0xFF, size, flags, 0
        r[6], r[7] = len(exsp), len(exit_)
        struct.pack_into('<I', r, 8, seed)
        for i, v in enumerate(exsp):
            struct.pack_into('<H', r, 12 + 2 * i, v)
        for i, v in enumerate(exit_):
            struct.pack_into('<H', r, 24 + 2 * i, v)
        return r

    def rematch(self, party, tid, seeds):
        theme = None
        for a, b, th in self.rem:
            if a <= tid <= b:
                theme = th
                break
        if theme is None:
            return party
        n, out = lg(self.table, self.req(0, theme, 6, 0, seeds.pop(0)))
        p = bytearray(party)
        st = 16 if self.fmt == 1 else 18
        for i in range(max(n, 0)):
            m = out[40 * i:40 * i + 40]
            e = st * i
            slot = m[20] if m[20] != 0xFF else 0
            if self.fmt == 5:
                p[e] = 255
                p[e + 1] = (min(slot, 2) + 1) << 4
                p[e + 4:e + 6] = m[0:2]
                struct.pack_into('<H', p, e + 6, m[38])
                p[e + 8:e + 10] = m[14:16]
                p[e + 10:e + 18] = m[6:14]
            else:
                if self.fmt == 3:
                    p[e] = 255
                    p[e + 1] = (min(slot, 1) + 1) << 4
                else:
                    struct.pack_into('<H', p, e, 255)
                struct.pack_into('<H', p, e + 4, (struct.unpack_from('<H', m, 0)[0] | (m[38] << 10)) & 0xFFFF)
                p[e + 6:e + 8] = m[14:16]
                p[e + 8:e + 16] = m[6:14]
        return bytes(p)

    def facility(self, setb, key, seeds):
        self.tick = (self.tick + 1) & 0xFFFF
        age = self.tick or 1
        for c in self.cache:
            if c[1] and c[0] == key:
                c[1] = age
                return c[2]
        exsp = [struct.unpack_from('<H', self.cache[self.last[i]][2], 0)[0] for i in range(self.nlast)]
        exit_ = [struct.unpack_from('<H', self.cache[self.last[i]][2], 12)[0] for i in range(self.nlast)]
        n, out = lg(self.table, self.req(1, 0xFF, 1, 2, seeds.pop(0), exsp, exit_))
        if n < 1:
            return setb
        m = out[:40]
        s = bytearray(setb)
        s[2:10] = m[6:14]
        s[0:2] = m[0:2]
        s[10] = 0x3F
        s[11] = 0 if m[21] == 0xFF else m[21]
        s[12:14] = m[14:16]
        struct.pack_into('<H', s, 14, m[38])
        best = 0
        for i in range(1, 64):
            if self.cache[i][1] < self.cache[best][1]:
                best = i
        self.cache[best] = [key, age, bytes(s)]
        if self.nlast < 3:
            self.nlast += 1
        self.last = [best, self.last[0], self.last[1]]
        return bytes(s)


class Machine:
    def __init__(self, J):
        self.J = J
        f = J['facts']
        self.u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        self.u.mem_map(0x01FF8000, 0x8000)
        self.u.mem_map(0x02000000, 0x400000)
        self.u.mem_map(0x027E0000, 0x10000)
        self.u.mem_map(STOP, 0x1000)
        dest, img = J['itcm'][0], ub(J['itcm'][1])
        self.u.mem_write(dest, img)
        for k, (ram, b) in J['regs'].items():
            self.u.mem_write(ram, ub(b))
        self.read = f['read'] & ~1
        self.mt = f['mt'] & ~1
        self.seeds = []
        self.reads = []
        self.writes_bad = []
        self.u.hook_add(UC_HOOK_CODE, self._code)
        # writes allowed: ITCM cave state, the destination buffer, the stack
        self.u.hook_add(UC_HOOK_MEM_WRITE, self._w)
        self.dst = (0, 0)
        self.icount = 0

    def _w(self, uc, access, addr, size, value, data):
        ok = (0x027E0000 <= addr < 0x027F0000) or (self.dst[0] <= addr < self.dst[0] + self.dst[1]) or \
             (self.J['live']['syms']['lg_ram'] <= addr < self.J['live']['syms']['lg_ram'] + 0x800)
        if not ok:
            self.writes_bad.append(addr)

    def _ret(self, uc):
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))   # bit 0 picks Thumb/ARM

    def _code(self, uc, addr, size, data):
        self.icount += 1
        if addr == STOP:
            uc.emu_stop()
        elif addr == self.read:
            dst, arc, idx = (uc.reg_read(r) for r in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2))
            self.reads.append((arc, idx))
            blob = self.member(arc, idx)
            uc.mem_write(dst, blob)
            self._ret(uc)
        elif addr == self.mt:
            uc.reg_write(UC_ARM_REG_R0, self.seeds.pop(0))
            self._ret(uc)

    def member(self, arc, idx):
        f = self.J['facts']
        if arc == f['trp']:
            return ub(self.J['trp'][str(idx)]) if str(idx) in self.J['trp'] else b'\x55' * 108
        s = self.J['sets'].get(str(arc))
        if s is not None:
            return ub(s[str(idx)])
        return b'\xAA' * 16

    def call(self, fn, args, dst, n):
        self.dst = (dst, n)
        u = self.u
        u.mem_write(dst, b'\xEE' * n)
        for r, v in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3), args):
            u.reg_write(r, v)
        u.reg_write(UC_ARM_REG_SP, 0x027EF000)
        u.reg_write(UC_ARM_REG_LR, STOP | 1)
        u.emu_start(fn | 1, STOP, count=50_000_000)
        return bytes(u.mem_read(dst, n))


def main():
    J = json.load(open(sys.argv[1]))
    f = J['facts']
    table = open(J['table'], 'rb').read()
    retail = open(os.path.join(LG, 'tables', J['facts']['gj'] + '.lgt'), 'rb').read()
    img = ub(J['itcm'][1])
    to = J['live']['syms']['lg_table'] - J['itcm'][0]
    if img[to:to + len(table)] != table or table == retail:
        print('TABLE FAIL: the cave does not hold the hack table (or it equals the retail table)')
        return 1
    tr = J['table_report']
    print('%s [%s]: hack table %s (%d bytes; retail %d): %d types (last %s), chart %s, %d moves, %d replaced' % (
        J['game'], J['key'], os.path.basename(J['table']), len(table), len(retail), len(tr['types']), tr['types'][-1], tr['chart'],
        tr['moves'], len(tr['moves_renamed'])))
    rem = [tuple(r[:3]) for r in f['rem']]
    set_arcs = f['set_arcs']
    model = Model(f['fmt'], rem, table, set_arcs, f['trp'])
    M = Machine(J)
    fails, cases = 0, 0
    seed = 0x13572468
    # REMATCH: every leader's first, second and last trainer, through the patched Trainer_LoadParty wrapper
    rfn = f['fns']['REMATCH'][0]
    for a, b, th in rem:
        for tid in (a, a + 1, b):
            seed = (seed * 1103515245 + 12345) & 0xFFFFFFFF
            M.seeds, ms = [seed], [seed]
            got = M.call(rfn, (tid, SCR) if f.get('trp_args', 'id_dst') == 'id_dst' else (SCR, tid), SCR, 108)
            want = model.rematch(ub(J['trp'][str(tid)])[:108].ljust(108, b'\xEE'), tid, ms)
            cases += 1
            if got != want or M.seeds:
                fails += 1
                print('REMATCH FAIL tid %d theme %s\n got  %s\n want %s' % (tid, th, got.hex(), want.hex()))
    # a non-rematch trainer passes through unchanged
    M.seeds = [1]
    got = M.call(rfn, (1, SCR), SCR, 108)
    cases += 1
    if got != M.member(f['trp'], 1)[:108].ljust(108, b'\xEE') or M.seeds != [1]:
        fails += 1
        print('REMATCH pass-through FAIL')
    # FACILITYHACKMONS: a read sequence with repeats through every hooked wrapper
    seq = [5, 9, 5, 12, 9, 40, 3, 3, 12, 41, 42, 43, 5]
    rem_ins = M.icount
    for reg, fn, kind, arc0 in f['set_fns']:
      for arc in (f['set_arcs'] if kind == 'swap5' else [arc0]):
        for idx in seq:
            seed = (seed * 1103515245 + 12345) & 0xFFFFFFFF
            M.seeds, ms = [seed], [seed]
            if kind == 'fixed':
                args = (SCR, idx)
            elif kind == 'swap4':        # Gen 4 Frontier: (dst, idx, narcID)
                args = (SCR, idx, arc)
            else:                        # Gen 5 swap: (arcId, dst, file)
                args = (arc, SCR, idx)
            got = M.call(fn, args, SCR, 16)
            want = model.facility(M.member(arc, idx), (arc << 16) | idx, ms)
            used = 1 - len(M.seeds)
            cases += 1
            if got != want or len(ms) != len(M.seeds):
                fails += 1
                print('FACILITY FAIL %s 0x%08X idx %d\n got  %s\n want %s (MT used %d)' % (reg, fn, idx, got.hex(), want.hex(), used))
      if kind in ('swap4', 'swap5'):
        for other in (1, 257):
            M.seeds = [7]
            args = (SCR, 3, other) if kind == 'swap4' else (other, SCR, 3)
            got = M.call(fn, args, SCR, 16)
            cases += 1
            if got != b'\xAA' * 16 or M.seeds != [7]:
                fails += 1
                print('FACILITY pass-through (other archive) FAIL')
    if M.writes_bad:
        fails += 1
        print('writes outside the cave state / destination / stack:', sorted(set(hex(x) for x in M.writes_bad))[:10])
    nrem = 3 * len(rem)
    print('%s: %d cases, %d FAIL; about %d instructions per REMATCH team (unicorn count, %d teams)' % (J['game'], cases, fails, rem_ins // max(nrem, 1), nrem))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
