#!/usr/bin/env python3
# UNTESTED DRAFT (lane Z1-gen6-7-live): host-side execution of the LIVE build in unicorn (ARM), synthetic memory.
# The whole patched code.bin (text | rodata | data | old .bss as zeros | gap | region) is mapped at its addresses.
# Executed for real: the new crt0 start, the REMATCH call-site hook, the FACILITYHACKMONS read hooks, the
# Z1 runtime, the livegen 3DS blob, and the game's own RNG function (Gen 6 GlobalRand -> MT19937 next ->
# uidivmod; Gen 7 Rand64 -> SFMT Next64) on a synthetic RNG state. Compared with: livegen.c (host build,
# ctypes) for the seed the game's RNG returned, an independent Python MT19937 / SFMT state model for that seed,
# and independent Python writers of the trpoke records / facility set records.
import ctypes
import json
import os
import random
import struct
import sys

from unicorn import UC_ARCH_ARM, UC_HOOK_CODE, UC_HOOK_INTR, UC_MODE_ARM, Uc
from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
                               UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9,
                               UC_ARM_REG_R10, UC_ARM_REG_R11, UC_ARM_REG_R12, UC_ARM_REG_SP)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import livez1 as Z  # noqa: E402

LIB = ctypes.CDLL(os.path.join(HERE, "build", "liblivegen.so"))
LIB.lg_generate.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_void_p]
LIB.lg_generate.restype = ctypes.c_int
REGS = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6,
        UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11, UC_ARM_REG_R12]
STK, SCR = 0x0F000000, 0x10000000
MAGIC = 0x0E000000
EVF = [0x0A, 0x18, 0x25, 0x09]


def host_gen(table, mode, theme, size, flags, seed):
    req = bytearray(36)
    req[0], req[1], req[2], req[3], req[4] = mode, theme, 0xFF, size, flags
    struct.pack_into("<I", req, 8, seed)
    out = ctypes.create_string_buffer(240)
    n = LIB.lg_generate(table, bytes(req), out, None, None)
    return n, out.raw


def conv6(m, level):
    slot = m[20]
    b0 = ((slot + 1) & 0xF) << 4 if slot != 0xFF else 0
    return struct.pack("<BBHHHH4H", 0xFF, b0, level, struct.unpack_from("<H", m, 0)[0], 0, struct.unpack_from("<H", m, 14)[0],
                       *struct.unpack_from("<4H", m, 6))


def conv7(m, level):
    slot, nat = m[20], m[21]
    b0 = ((slot + 1) & 0xF) << 4 if slot != 0xFF else 0
    ev = min(252, struct.unpack_from("<H", m, 26)[0])
    return struct.pack("<BB6BIHHHHHH4H", b0, 0 if nat == 0xFF else nat, *([ev] * 6), 0x3FFFFFFF, 0, level,
                       struct.unpack_from("<H", m, 0)[0], 0, struct.unpack_from("<H", m, 14)[0], 0, *struct.unpack_from("<4H", m, 6))


def conv_set(m):
    role = m[22]
    return struct.pack("<H4HBBHH", struct.unpack_from("<H", m, 0)[0], *struct.unpack_from("<4H", m, 6),
                       EVF[role] if role <= 3 else 0x3F, 0 if m[21] == 0xFF else m[21], struct.unpack_from("<H", m, 14)[0], m[38])


class MT:
    def __init__(self, seed):
        self.s = [0] * 624
        self.s[0] = seed
        for i in range(1, 624):
            self.s[i] = (0x6C078965 * (self.s[i - 1] ^ (self.s[i - 1] >> 30)) + i) & 0xFFFFFFFF
        self.i = 624

    def next(self):
        if self.i >= 624:
            for k in range(624):
                y = (self.s[k] & 0x80000000) | (self.s[(k + 1) % 624] & 0x7FFFFFFF)
                self.s[k] = self.s[(k + 397) % 624] ^ (y >> 1) ^ (0x9908B0DF if y & 1 else 0)
            self.i = 0
        y = self.s[self.i]
        self.i += 1
        y ^= y >> 11
        y ^= (y << 7) & 0x9D2C5680
        y ^= (y << 15) & 0xEFC60000
        return y ^ (y >> 18)


class Rig:
    def __init__(self, key, game, fam, code, info, S):
        self.key, self.game, self.fam, self.S = key, game, fam, S
        self.code = code
        self.info = info
        u = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        size = (len(code) + 0xFFFF) & ~0xFFFF
        u.mem_map(Z.BASE, size)
        u.mem_write(Z.BASE, code)
        u.mem_map(STK - 0x100000, 0x100000)
        u.mem_map(SCR, 0x100000)
        u.mem_map(MAGIC, 0x1000)
        self.u = u
        self.rng = int(S["rng"], 16)
        self.rng_calls = 0
        self.svcs = []
        self.after_rng = []
        rt = int(info["runtime"], 16)
        syms = Z.runtime(fam)[1]
        self.hooks = {rt + syms["rm_after_rng"]: "rm", rt + syms["fg_after_rng"]: "fg"}
        u.hook_add(UC_HOOK_CODE, self._code)
        u.hook_add(UC_HOOK_INTR, self._intr)
        self.table = open(os.path.join(Z.LG, "tables", Z.TABLE_GAME[game] + ".lgt"), "rb").read()
        self._setup_rng()

    def _code(self, u, addr, size, _):
        if addr == self.rng:
            self.rng_calls += 1
        h = self.hooks.get(addr)
        if h:
            self.after_rng.append(u.reg_read(UC_ARM_REG_R0))

    def _intr(self, u, intno, _):
        pc = u.reg_read(UC_ARM_REG_PC)
        w = struct.unpack("<I", u.mem_read(pc - 4, 4))[0]
        n = w & 0xFFFFFF
        self.svcs.append((n, [u.reg_read(r) for r in REGS[:6]]))
        if n == 0x27:
            u.reg_write(UC_ARM_REG_R1, 0x00123456)
        u.reg_write(UC_ARM_REG_R0, 0)

    def lit(self, a):
        w = struct.unpack("<I", self.u.mem_read(a, 4))[0]
        return a + 8 + ((w & 0xFFF) if (w >> 23) & 1 else -(w & 0xFFF))

    def _setup_rng(self):
        u, r = self.u, self.rng
        if self.fam == "A":
            flag = struct.unpack("<I", u.mem_read(self.lit(r + 8), 4))[0]       # ldr r5, =flag struct
            b = [a for a in range(r, r + 0x80, 4) if Z.dec_branch(struct.unpack("<I", u.mem_read(a, 4))[0], a)[0] == "b"][0]
            mt = struct.unpack("<I", u.mem_read(self.lit(b - 4), 4))[0]       # ldr r0, =global MT; b MT_Next
            u.mem_write(flag + 3, b"\x01")                                       # already seeded
            self.mt_addr = mt
            self.reseed(0x1234)
        else:
            g = struct.unpack("<I", u.mem_read(self.lit(r + 4), 4))[0]          # ldr r4, =GflUse global
            self.sfmt = SCR + 0x10000
            u.mem_write(g + 4, struct.pack("<I", self.sfmt))
            self.reseed(0x1234)

    def reseed(self, seed):
        u = self.u
        if self.fam == "A":
            self.model = MT(seed)
            u.mem_write(self.mt_addr, struct.pack("<624I", *self.model.s) + struct.pack("<III", 624, 0, 0x9908B0DF))
        else:
            rnd = random.Random(seed)
            words = [rnd.getrandbits(32) for _ in range(624)]
            u.mem_write(self.sfmt, struct.pack("<624I", *words) + struct.pack("<I", 0))
            self.model_words, self.model_idx = words, 0

    def expect_seed(self):
        if self.fam == "A":
            return self.model.next() % 0xFFFFFFFF
        v = self.model_words[self.model_idx]
        self.model_idx += 2
        return v

    def call(self, pc, regs, stop, stack_args=b"", count=30_000_000):
        u = self.u
        sp = STK - 0x1000 - len(stack_args)
        sp &= ~7
        u.mem_write(sp, stack_args)
        for i, v in enumerate(regs):
            u.reg_write(REGS[i], v)
        u.reg_write(UC_ARM_REG_SP, sp)
        u.reg_write(UC_ARM_REG_LR, MAGIC)
        u.emu_start(pc, stop, count=count)
        return sp


def run_rev(key, game, fam, code, info, rematch_rep, facility, seeds=6, log=print):
    S = info["S"]
    rig = Rig(key, game, fam, code, info, S)
    u = rig.u
    tot = bad = 0

    def fail(msg):
        nonlocal bad
        bad += 1
        if bad <= 8:
            log("  FAIL %s %s" % (key, msg))

    # 1. crt0: the new entry makes the region RX and then makes the 8 original calls, in order
    orig = Z.load_ref(key) if os.path.exists(os.path.join(Z.GEN67, "code-clean", key + ".code.bin")) or \
        os.path.exists(os.path.join(Z.GEN67, "code-q2", key + ".code.bin")) else None
    calls = []
    for j in range(1, 9):
        k2, t = Z.dec_branch(struct.unpack_from("<I", orig, 4 * j)[0], Z.BASE + 4 * j)
        calls.append(t & ~1)
    seen = []
    pc = Z.BASE
    u.reg_write(UC_ARM_REG_SP, STK - 0x1000)
    for step in range(9):
        u.emu_start(pc, calls[step] if step < 8 else calls[7], count=200)
        cur = u.reg_read(UC_ARM_REG_PC) & ~1
        seen.append(cur)
        if step == 7:
            break
        pc = u.reg_read(UC_ARM_REG_LR)
    tot += 1
    s70 = [a for n, a in rig.svcs if n == 0x70]
    s27 = [a for n, a in rig.svcs if n == 0x27]
    R, size = int(info["region"], 16), int(info["region_size"], 16)
    if seen[:8] != calls or len(s27) != 1 or s27[0][1] != 0xFFFF8001 or len(s70) != 1 or \
            s70[0] != [0x00123456, R, R, size, 6, 5]:
        fail("crt0 seen %s svcs %s" % ([hex(x) for x in seen], rig.svcs))
    # 2. REMATCH
    if rematch_rep is not None:
        site = int(info["rematch"]["site"], 16)
        builder = int(info["rematch"]["builder"], 16)
        tidreg = int(info["rematch"]["tid_register"][1:])
        base, per, themes = info["rematch"]["base"], info["rematch"]["per"], info["rematch"]["themes"]
        rs = 18 if fam == "A" else 32
        lvo = 2 if fam == "A" else 14
        cnto = info["rematch"]["count_byte"] or 0
        buf, trd = SCR, SCR + 0x1000
        for li, th in enumerate(themes):
            for k in range(seeds):
                rig.reseed(0x5000 + li * 131 + k)
                tid = base + li * per + (k * 7) % per
                level = [100, 150, 200, 250, 255, 100][k % 6]
                cnt = 6 if (fam == "B" or k % 3) else 3 + (k % 3)
                baked = bytearray()
                for i in range(6):
                    r = bytearray(rs)
                    struct.pack_into("<H", r, lvo, level)
                    r[-1] = 0x5A
                    baked += r
                u.mem_write(buf, bytes(baked))
                tr = bytearray(32)
                if cnto:
                    tr[cnto] = cnt
                u.mem_write(trd, bytes(tr))
                regs = [0x1000 + i for i in range(13)]
                regs[1], regs[2], regs[tidreg] = trd, buf, tid
                rig.rng_calls, rig.after_rng = 0, []
                rig.call(site, regs, builder)
                tot += 1
                exp_seed = rig.expect_seed()
                ok = u.reg_read(UC_ARM_REG_PC) == builder and u.reg_read(UC_ARM_REG_LR) == site + 4
                ok = ok and all(u.reg_read(REGS[i]) == regs[i] for i in range(12))
                ok = ok and rig.rng_calls == 1 and rig.after_rng == [exp_seed]
                n, out = host_gen(rig.table, 0, th, cnt if cnto else 6, 0, exp_seed)
                n = min(n, cnt if cnto else 6)
                exp = b"".join((conv6 if fam == "A" else conv7)(out[40 * i:40 * i + 40], level) for i in range(n)) + bytes(baked[rs * n:])
                got = bytes(u.mem_read(buf, rs * 6))
                if not (ok and n >= 1 and got == exp):
                    fail("rematch leader %d k %d tid %d n %d seed %08X rng %d %s" % (li, k, tid, n, exp_seed, rig.rng_calls, rig.after_rng))
        for tid in (0, 1, base - 1, base + per * len(themes), 0xFFFF):
            u.mem_write(buf, b"\x5A" * 0x100)
            regs = [0x2000 + i for i in range(13)]
            regs[1], regs[2], regs[tidreg] = trd, buf, tid
            rig.rng_calls = 0
            rig.call(site, regs, builder)
            tot += 1
            if u.reg_read(UC_ARM_REG_PC) != builder or bytes(u.mem_read(buf, 0x100)) != b"\x5A" * 0x100 or rig.rng_calls or \
                    not all(u.reg_read(REGS[i]) == regs[i] for i in range(12)):
                fail("rematch pass-through tid %d" % tid)
    # 3. FACILITYHACKMONS
    if facility:
        F = info["facility"]
        fentry = int(F["entry"], 16)
        sets = [int(x, 16) for x in F["sets_archives"]]
        buf = SCR + 0x2000
        cache = int(info["cache"], 16)
        u.mem_write(cache, bytes(4 + 64 * 20))
        rig.reseed(0x777)
        known = {}

        def read_entry(arch, idx):
            u.mem_write(buf, b"\xEE" * 16)
            if fam == "A":
                rig.call(fentry, [0x3000, arch, idx, buf, 0x3004, 0x3005, 0x3006, 0x3007, 0x3008, 0x3009, 0x300A, 0x300B, 0x300C], MAGIC)
            else:
                rig.call(fentry, [0x3000, 0x3001, arch, idx, 0x3004, 0x3005, 0x3006, 0x3007, 0x3008, 0x3009, 0x300A, 0x300B, 0x300C], MAGIC,
                         stack_args=struct.pack("<I", buf))
            return bytes(u.mem_read(buf, 16))

        def check(arch, idx, got, fresh):
            nonlocal tot
            tot += 1
            ok = u.reg_read(UC_ARM_REG_PC) == MAGIC and all(u.reg_read(REGS[i]) == 0x3000 + i for i in range(4, 12))
            if fresh:
                exp_seed = rig.expect_seed()
                n, out = host_gen(rig.table, 1, 0xFF, 1, 2, exp_seed)
                exp = conv_set(out[:40]) if n >= 1 else None
                ok = ok and rig.rng_calls == 1 and rig.after_rng == [exp_seed] and got == exp
                known[(arch, idx)] = got
            else:
                ok = ok and rig.rng_calls == 0 and got == known[(arch, idx)]
            if not ok:
                fail("facility arch %X idx %d fresh %s rng %d" % (arch, idx, fresh, rig.rng_calls))

        keys = [(sets[i % 2], (i * 37) % 700) for i in range(48)]
        for arch, idx in keys:            # first read of each set: generated (one RNG draw)
            rig.rng_calls, rig.after_rng = 0, []
            check(arch, idx, read_entry(arch, idx), True)
        for arch, idx in keys[::3]:       # re-read: same set from the cache, no RNG draw
            rig.rng_calls, rig.after_rng = 0, []
            check(arch, idx, read_entry(arch, idx), False)
        if fam == "A":
            for n_ in ("inline", "inline"):
                pass
            for site in [int(x, 16) for x in F["inline"]]:
                for arch, idx in keys[1::5]:
                    if arch != int(F["inline_arch"], 16):
                        continue
                    u.mem_write(buf, b"\xEE" * 16)
                    rig.rng_calls, rig.after_rng = 0, []
                    rig.call(site, [0x3000, idx, buf] + [0x3000 + i for i in range(3, 13)], site + 4)
                    tot += 1
                    if u.reg_read(UC_ARM_REG_PC) != site + 4 or u.reg_read(UC_ARM_REG_R0) != 16 or rig.rng_calls or \
                            bytes(u.mem_read(buf, 16)) != known[(arch, idx)]:
                        fail("facility inline %X idx %d" % (site, idx))
        # FIFO eviction: 70 more distinct sets, then the first one is generated again (new draw)
        for i in range(70):
            rig.rng_calls, rig.after_rng = 0, []
            check(sets[0], 2000 + i, read_entry(sets[0], 2000 + i), True)
        a0, i0 = keys[0]
        rig.rng_calls, rig.after_rng = 0, []
        check(a0, i0, read_entry(a0, i0), True)
        # another archive: falls through to the original function with its first instruction executed
        other = 0x26 if fam == "A" else 0x6A
        regs = [0x3000, other, 5, buf] + [0x3000 + i for i in range(4, 13)] if fam == "A" else \
            [0x3000, 0x3001, other, 5] + [0x3000 + i for i in range(4, 13)]
        sp0 = rig.call(fentry, regs, fentry + 4, stack_args=struct.pack("<I", buf) if fam == "B" else b"")
        tot += 1
        pushed = (3 if fam == "A" else 7) * 4
        sp1 = u.reg_read(UC_ARM_REG_SP)
        stk = struct.unpack("<%dI" % (pushed // 4), u.mem_read(sp1, pushed))
        exp_stk = (0x3004, 0x3005, MAGIC) if fam == "A" else (0x3004, 0x3005, 0x3006, 0x3007, 0x3008, 0x3009, MAGIC)
        if u.reg_read(UC_ARM_REG_PC) != fentry + 4 or sp1 != sp0 - pushed or stk != exp_stk or \
                any(u.reg_read(REGS[i]) != regs[i] for i in range(4)):
            fail("facility pass-through")
    return tot, bad


if __name__ == "__main__":
    print("use z1/check_builds.py")
