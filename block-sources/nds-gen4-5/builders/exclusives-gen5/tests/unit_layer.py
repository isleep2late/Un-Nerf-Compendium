#!/usr/bin/env python3
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from unicorn import Uc, UcError, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE
from unicorn import arm_const as A
import exclusives5 as X
from nds import Rom

STOP = 0x02300000
SLOT, PARAM, PKM, STACK = 0x02200000, 0x02200100, 0x02200200, 0x02380000


def arm9(rom):
    off, entry, ram, size = struct.unpack_from("<IIII", rom.data, 0x20)
    b = bytes(rom.data[off:off + size])
    for p in range(0x800, 0x8000, 4):
        if struct.unpack_from("<I", b, p)[0] == 0xDEC00621:
            end = struct.unpack_from("<I", b, p - 4)[0]
            break
    if end:
        cut = end - ram
        b = X.blz.decompress(b[:cut]) + b[cut:]
    return ram, b


def calls_in(buf, base, start, stop):
    out = []
    for p in range(start - base, stop - base, 2):
        h1, h2 = struct.unpack_from("<HH", buf, p)
        if h1 >> 11 == 0x1E and h2 >> 11 in (0x1F, 0x1D):
            off = ((h1 & 0x7FF) << 12) | ((h2 & 0x7FF) << 1)
            off -= 0x800000 if off & 0x400000 else 0
            d = base + p + 4 + off
            out.append(d & ~3 if h2 >> 11 == 0x1D else d)
    return out


class Emu:
    def __init__(self, rom, g):
        self.mu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        self.mu.mem_map(0x02000000, 0x400000)
        ram, a9 = arm9(rom)
        self.mu.mem_write(ram, a9)
        self.ov, self.base = X.ov_read(rom, g["field_ov"])
        self.mu.mem_write(self.base, bytes(self.ov))
        self.log = []
        self.ret = {}
        self.mu.hook_add(UC_HOOK_CODE, self.hook)

    def hook(self, uc, addr, size, _):
        if addr not in self.ret:
            return
        r = [uc.reg_read(getattr(A, "UC_ARM_REG_R%d" % i)) for i in range(4)]
        sp = uc.reg_read(A.UC_ARM_REG_SP)
        name, fn = self.ret[addr]
        self.log.append((name, r, struct.unpack("<I", uc.mem_read(sp, 4))[0]))
        v = fn(uc, r)
        if v is not None:
            uc.reg_write(A.UC_ARM_REG_R0, v[0])
            if len(v) > 1:
                uc.reg_write(A.UC_ARM_REG_R1, v[1])
        uc.reg_write(A.UC_ARM_REG_PC, uc.reg_read(A.UC_ARM_REG_LR))

    def run(self, fn, *args, stack=()):
        for i, v in enumerate(args):
            self.mu.reg_write(getattr(A, "UC_ARM_REG_R%d" % i), v)
        self.mu.reg_write(A.UC_ARM_REG_SP, STACK)
        for i, v in enumerate(stack):
            self.mu.mem_write(STACK + 4 * i, struct.pack("<I", v))
        self.mu.reg_write(A.UC_ARM_REG_LR, STOP | 1)
        self.mu.emu_start(fn | 1, STOP, count=20000)


def test(game, path):
    g = X.GAMES[game]
    rom = Rom(path)
    e = Emu(rom, g)
    kf = g["keepform"] - 0x18
    p = kf - e.base
    while struct.unpack_from("<H", e.ov, p)[0] != 0xB5F8:
        p -= 2
    fn = e.base + p
    roles = calls_in(e.ov, e.base, fn, kf + 0x20)
    assert len(roles) == 5, [hex(x) for x in roles]
    fcount = {}
    e.ret = {roles[0]: ("memset", lambda uc, r: uc.mem_write(r[0], bytes([r[1] & 0xFF]) * r[2])),
             roles[1]: ("rng", lambda uc, r: (7,)),
             roles[2]: ("divmod", lambda uc, r: (r[0] // r[1], r[0] % r[1])),
             roles[3]: ("formcount", lambda uc, r: (fcount[r[0]],)),
             roles[4]: ("random", lambda uc, r: (0,)),
             g["create"]: ("create", lambda uc, r: None),
             g["setparam"]: ("setparam", lambda uc, r: None)}
    cave = g["debug"] + 4
    bad = 0
    for sp, form, fc, want_form, want_mark in ((214, 0x10, 1, 0, True), (550, 0x11, 2, 1, True), (550, 0x01, 2, 1, False),
                                               (341, 0x01, 1, 0, False), (504, 0, 1, 0, False), (585, 3, 4, 3, False),
                                               (550, 0x10, 2, 0, True), (585, 0x13, 4, 3, True), (201, 0x1B, 28, 0x0B, True)):
        fcount[sp] = fc
        e.mu.mem_write(SLOT, struct.pack("<HBB", sp | (form << 11), 10, 12))
        e.log.clear()
        e.run(fn, SLOT, PARAM)
        lvl = e.mu.mem_read(PARAM + 4, 1)[0]
        e.log.clear()
        e.run(cave, PKM, 0x1234, PARAM)
        cr = [l for l in e.log if l[0] == "create"]
        sets = [(l[1][1], l[1][2]) for l in e.log if l[0] == "setparam"]
        got = struct.unpack("<HBB", e.mu.mem_read(cr[0][1][2], 4))
        ok = (len(cr) == 1 and cr[0][1][0] == PKM and cr[0][1][1] == 0x1234 and got[0] == sp and e.mu.mem_read(PARAM + 5, 1)[0] == want_form
              and sets == ([(0x77, g["other"])] if want_mark else []) and 10 <= lvl <= 12)
        bad += not ok
        print(game, "wild", sp, hex(form), "form", e.mu.mem_read(PARAM + 5, 1)[0], "level", lvl, "setparam", sets, "OK" if ok else "FAIL")
    a9off = struct.unpack_from("<I", rom.data, 0x20)[0]
    mcave = 0x02004000 + X.MCAVE_OFF
    e.mu.mem_write(mcave, bytes(rom.data[a9off + X.MCAVE_OFF:a9off + X.MCAVE_END]))
    origin = {}
    e.ret = {g["getparam"]: ("getparam", lambda uc, r: (origin["v"],)),
             g["met"]: ("met", lambda uc, r: None),
             g["setparam"]: ("setparam", lambda uc, r: None)}
    for org, kind, want in ((g["other"], 0, True), (g["own"], 0, False), (g["own"], 7, False), (0, 0, False), (g["other"], 6, True)):
        origin["v"] = org
        e.log.clear()
        e.run(mcave, PKM, kind, 0x55, 0x66, stack=(0x1A2,))
        names = [l[0] for l in e.log]
        met = [l for l in e.log if l[0] == "met"][0]
        gp = [l for l in e.log if l[0] == "getparam"][0]
        sets = [(l[1][0], l[1][1], l[1][2]) for l in e.log if l[0] == "setparam"]
        ok = (met[1] == [PKM, kind, 0x55, 0x66] and met[2] == 0x1A2 and gp[1][:3] == [PKM, 0x77, 0]
              and names[:2] == ["getparam", "met"] and sets == ([(PKM, 0x77, g["other"])] if want else []))
        bad += not ok
        print(game, "capture origin", org, "kind", kind, names, sets, "OK" if ok else "FAIL")
    for n, site in g["captures"]:
        raw, b = X.ov_read(rom, n)
        ok = bytes(raw[site - b:site - b + 4]) == X.bl(site, mcave)
        bad += not ok
        print(game, "capture call ov%d" % n, hex(site), "OK" if ok else "FAIL")
    ok = bytes(e.ov[g["callsite"] - e.base:g["callsite"] - e.base + 4]) == X.bl(g["callsite"], cave)
    bad += not ok
    print(game, "wild call", hex(g["callsite"]), "OK" if ok else "FAIL")
    return bad


if __name__ == "__main__":
    bad = 0
    for a in sys.argv[1:]:
        game, path = a.split("=", 1)
        bad += test(game, path)
    print("bad", bad)
    sys.exit(1 if bad else 0)
