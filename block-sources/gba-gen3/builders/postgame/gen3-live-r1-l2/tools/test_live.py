#!/usr/bin/env python3
"""UNTESTED DRAFT (2026-12-02, lane W2-gen3). Host-side check of the Gen 3 LIVE hooks (BUILD GATE: no game code runs).

unicorn executes, in Thumb, only the LIVE block bytes taken from the built ROM (hook C code, trampolines' callers,
the livegen blob and the table at their linked addresses). Every game function the hooks call (Random, VarGet,
CreateMonWithNature, SetMonData, ...) and every orig_* trampoline is a Python stub: no other ROM byte is mapped.
CreateMonWithNature/ZeroMonData also write the 100-byte party slot in RAM, so a slot built over the generator's
output buffer would corrupt the next member and show up as a mismatch.

For every call it checks:
  1. the blob's 240-byte output (read at the blob's return) == livegen.c (host build) for the same request bytes;
  2. what the hook wrote into each party slot (species, level, IV, nature, item, moves, EVs, ability slot,
     friendship) == the generator's member;
  3. exclusions (species/items of the kept slots) and the request fields the hook was meant to send;
  4. slots past the built ones that the buffer reached are cleared (ZeroMonData).
Writes logs/test_live.txt and .json. Usage: python3 test_live.py [seeds_per_case]"""
import ctypes
import json
import os
import re
import struct
import subprocess
import sys

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE, UC_HOOK_BLOCK, UC_HOOK_MEM_WRITE, UcError
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(HERE, "build")
LG = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/livegen-q14"
NAME = {"fr": "firered", "lg": "leafgreen", "ruby": "ruby", "sapphire": "sapphire", "emerald": "emerald"}
FAM = {"fr": "frlg", "lg": "frlg", "ruby": "rs", "sapphire": "rs", "emerald": "em"}
MAGIC = 0x09F00000
STACK = []
F_SPECIES, F_ITEM, F_EXP, F_HPEV, F_FRIEND, F_ABIL, F_LEVEL = 11, 12, 25, 26, 32, 46, 56


def host_lib():
    so = os.path.join(B, "host", "liblg.so")
    os.makedirs(os.path.dirname(so), exist_ok=True)
    subprocess.run(["gcc", "-std=c99", "-O2", "-shared", "-fPIC", "-o", so, os.path.join(LG, "livegen.c")], check=True)
    lib = ctypes.CDLL(so)
    lib.lg_generate.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_void_p]
    return lib


LIB = host_lib()
AIFLAGS = {}


def host_gen(table, req):
    out = ctypes.create_string_buffer(240)
    n = LIB.lg_generate(table, bytes(req), out, None, None)
    return n, out.raw


def defs(d):
    r = {}
    for line in open(os.path.join(d, "game.h")):
        m = re.match(r"#define (\w+) (0x[0-9A-Fa-f]+|\d+)u?$", line.strip())
        if m:
            r[m.group(1)] = int(m.group(2), 0)
    return r


def syms(elf):
    r = {}
    for line in subprocess.run(["arm-none-eabi-nm", elf], capture_output=True, text=True).stdout.splitlines():
        p = line.split()
        if len(p) == 3:
            r[p[2]] = int(p[0], 16)
    return r


class Harness:
    def __init__(self, g, blk, rom, variant="LIVE"):
        self.g, self.blk = g, blk
        self.blk_dir = blk + "-LIVE" if variant == "LIVE" else blk
        d = os.path.join(B, g, self.blk_dir)
        self.D = defs(d)
        self.S = syms(os.path.join(d, "block.elf"))
        blob = open(os.path.join(d, "block.bin"), "rb").read()
        base = min(v for k, v in self.S.items() if k.startswith(("rm_", "fh_", "lg_")))
        base = base & ~0xFFF
        self.base = [v for k, v in self.S.items()]
        start = self.region_start(d)
        # the block bytes come from the built ROM (not from block.bin), and must equal block.bin
        off = start - 0x08000000
        self.rom_bytes = rom[off:off + len(blob)]
        assert self.rom_bytes == blob, "%s %s: ROM region != block.bin" % (g, blk)
        self.table = open(os.path.join(LG, "tables", NAME[g] + ".lgt"), "rb").read()
        if variant == "LIVE":
            lgb = open(os.path.join(LG, "build", "gba-thumb", "livegen.bin"), "rb").read()
            lo = self.S["lg_code"] - start
            assert blob[lo:lo + len(lgb)] == lgb, "generator blob differs"
            to = self.S["lg_table"] - start
            assert blob[to:to + len(self.table)] == self.table, "table differs"
        self.start, self.blob = start, blob
        self.enemy = self.D["A_gEnemyParty"]

    @staticmethod
    def region_start(d):
        for line in open(os.path.join(d, "link.ld")):
            m = re.search(r"\. = (0x[0-9A-Fa-f]+);", line)
            if m:
                return int(m.group(1), 16)
        raise RuntimeError("no base")

    def new_uc(self):
        uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        lo = self.start & ~0xFFF
        hi = (self.start + len(self.blob) + 0xFFF) & ~0xFFF
        uc.mem_map(lo, hi - lo)
        uc.mem_write(self.start, self.blob)
        uc.mem_map(0x02000000, 0x40000)
        uc.mem_map(0x03000000, 0x8000)
        uc.mem_map(MAGIC, 0x1000)
        # stub pages for the game functions (zero bytes; never executed past the hook)
        pages = set()
        for k, v in self.D.items():
            if k.startswith("A_") and 0x08000000 <= v < 0x0A000000:
                pages.add(v & ~0xFFF)
        pages.add(self.D["L255_TABLE"] & ~0xFFF)
        for p in sorted(pages):
            if not (lo <= p < hi):
                try:
                    uc.mem_map(p, 0x1000)
                except UcError:
                    pass
        return uc

    # ------------------------------------------------------------------ one call
    def call(self, fn, args, state, lr=MAGIC | 1):
        uc = self.new_uc()
        st = state
        st.setdefault("vars", {})
        st.setdefault("mons", {})
        st.setdefault("rng", 0x1234)
        st["log"] = []
        st["gen"] = []
        st["zeroed"] = []
        st["insns"] = 0
        st["l255"] = st.get("l255", True)
        uc.mem_write(self.D["L255_TABLE"] + 101 * 4, struct.pack("<I", 0x12345678 if st["l255"] else 0xFFFFFFFF))
        # party memory: filled slots get 0xA5 bytes, empty slots zero
        for i in range(6):
            uc.mem_write(self.enemy + 100 * i, (b"\xa5" if i in st["mons"] else b"\x00") * 100)
        for k, v in st.get("mem", {}).items():
            uc.mem_write(k, v)
        D, S = self.D, self.S
        stubs = {}

        def ret(u, val=None):
            if val is not None:
                u.reg_write(UC_ARM_REG_R0, val & 0xFFFFFFFF)
            u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))

        def rnd(u):
            st["rng"] = (st["rng"] * 0x41C64E6D + 0x6073) & 0xFFFFFFFF
            st["log"].append(("Random", st["rng"] >> 16))
            ret(u, st["rng"] >> 16)

        def slot(ptr):
            k = (ptr - self.enemy) // 100
            assert 0 <= k < 6 and (ptr - self.enemy) % 100 == 0, hex(ptr)
            return k

        def create(u):
            mon, sp, lvl, iv, nat = [u.reg_read(r) for r in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)] + \
                [struct.unpack("<I", u.mem_read(u.reg_read(UC_ARM_REG_SP), 4))[0]]
            k = slot(mon)
            st["mons"][k] = {"species": sp & 0xFFFF, "level": lvl & 0xFF, "iv": iv & 0xFF, "nature": nat & 0xFF, "item": 0,
                             "moves": [0, 0, 0, 0], "evs": [0] * 6, "ability": 0, "friendship": 70}
            u.mem_write(mon, b"\x5a" * 100)
            ret(u)

        def setdata(u):
            mon, f, p = [u.reg_read(r) for r in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2)]
            k = slot(mon)
            v = struct.unpack("<I", u.mem_read(p, 4))[0]
            m = st["mons"].setdefault(k, {})
            if f == F_ITEM:
                m["item"] = v & 0xFFFF
            elif F_HPEV <= f < F_HPEV + 6:
                m["evs"][f - F_HPEV] = v & 0xFF
            elif f == F_ABIL:
                m["ability"] = v & 0xFF
            elif f == F_FRIEND:
                m["friendship"] = v & 0xFF
            else:
                m.setdefault("other", []).append((f, v))
            ret(u)

        def getdata(u):
            mon, f = u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_R1)
            k = slot(mon)
            m = st["mons"].get(k)
            v = 0
            if m:
                v = {F_SPECIES: m.get("species", 0), F_ITEM: m.get("item", 0), F_LEVEL: m.get("level", 0)}.get(f, 0)
            ret(u, v)

        def movesl(u):
            mon, mv, i = [u.reg_read(r) for r in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2)]
            st["mons"][slot(mon)]["moves"][i & 3] = mv & 0xFFFF
            ret(u)

        def zero(u):
            mon = u.reg_read(UC_ARM_REG_R0)
            k = slot(mon)
            st["mons"].pop(k, None)
            st["zeroed"].append(k)
            u.mem_write(mon, b"\x00" * 100)
            ret(u)

        def zero_all(u):
            for k in range(6):
                st["mons"].pop(k, None)
                u.mem_write(self.enemy + 100 * k, b"\x00" * 100)
            ret(u)

        def varget(u):
            ret(u, st["vars"].get(u.reg_read(UC_ARM_REG_R0) & 0xFFFF, 0))

        def varset(u):
            st["vars"][u.reg_read(UC_ARM_REG_R0) & 0xFFFF] = u.reg_read(UC_ARM_REG_R1) & 0xFFFF
            ret(u, 1)

        def lvlexp(u):
            k = slot(u.reg_read(UC_ARM_REG_R0))
            ret(u, st["mons"].get(k, {}).get("level", 0))

        def calc(u):
            st["log"].append(("CalculateMonStats", u.reg_read(UC_ARM_REG_R0)))
            ret(u)

        def orig(name):
            def f(u):
                st["log"].append((name,))
                cb = st.get("orig_" + name)
                v = cb(st, u) if cb else None
                for k, m in st["mons"].items():
                    u.mem_write(self.enemy + 100 * k, b"\xa5" * 100)
                ret(u, v)
            return f

        for nm, h in (("Random", rnd), ("CreateMonWithNature", create), ("SetMonData", setdata), ("GetMonData", getdata),
                      ("SetMonMoveSlot", movesl), ("ZeroMonData", zero), ("ZeroEnemyPartyMons", zero_all), ("VarGet", varget),
                      ("VarSet", varset), ("GetLevelFromMonExp", lvlexp), ("CalculateMonStats", calc)):
            if "A_" + nm in D:
                stubs[D["A_" + nm]] = h
        for k, v in S.items():
            if k.startswith("orig_"):
                stubs[v] = orig(k[5:])
        for k, cb in st.get("xstubs", {}).items():      # lane Z3: more game functions as Python stubs
            stubs[D["A_" + k]] = (lambda cb: (lambda u: ret(u, cb(st, u))))(cb)

        def on_code(u, addr, size, _):
            if addr in stubs:
                stubs[addr](u)
            elif addr == S.get("lg_code"):
                req = bytes(u.mem_read(u.reg_read(UC_ARM_REG_R1), 36))
                st["gen"].append({"req": req, "buf": u.reg_read(UC_ARM_REG_R2), "ret_at": u.reg_read(UC_ARM_REG_LR) & ~1,
                                  "tab": u.reg_read(UC_ARM_REG_R0)})
                st["in_gen"] = True
            elif st.get("in_gen") and addr == st["gen"][-1]["ret_at"]:
                gg = st["gen"][-1]
                gg["n"] = u.reg_read(UC_ARM_REG_R0)
                gg["out"] = bytes(u.mem_read(gg["buf"], 40 * gg["req"][3]))
                st["in_gen"] = False
            elif addr == MAGIC:
                u.emu_stop()

        hooks = list(stubs) + [a for a in (S.get("lg_code"), MAGIC) if a]
        for a in hooks:
            uc.hook_add(UC_HOOK_CODE, on_code, begin=a, end=a)
        # the return point of the blob is not known before the call; hook the whole hook-code range (small)
        code_lo, code_hi = self.start, S.get("lg_code", self.start + len(self.blob)) - 1
        uc.hook_add(UC_HOOK_CODE, lambda u, a, s, _: on_code(u, a, s, _) if (st.get("in_gen") and a == st["gen"][-1]["ret_at"]) else None,
                    begin=code_lo, end=code_hi)
        if st.get("count"):
            lg_lo, lg_hi = S["lg_code"], S["lg_table"] - 1

            def on_block(u, addr, size, _):
                st["insns"] += size // 2   # Thumb: 2 bytes per instruction (bl counted twice: upper bound)
            uc.hook_add(UC_HOOK_BLOCK, on_block, begin=lg_lo, end=lg_hi)
        st["sp_low"] = 0x03007E40

        def on_w(u, access, addr, size, value, _):
            if addr < st["sp_low"]:
                st["sp_low"] = addr
        uc.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=0x03006000, end=0x03007E3F)
        uc.reg_write(UC_ARM_REG_SP, 0x03007E40)
        regs = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)
        for r, v in zip(regs, args):
            uc.reg_write(r, v)
        uc.reg_write(UC_ARM_REG_LR, lr)
        stop = lr & ~1
        if stop != MAGIC:
            try:
                uc.mem_map(stop & ~0xFFF, 0x1000)
            except UcError:
                pass
            uc.hook_add(UC_HOOK_CODE, lambda u, a, sz, _: u.emu_stop(), begin=stop, end=stop)
        uc.emu_start(fn | 1, stop, count=200_000_000)
        st["r0"] = uc.reg_read(UC_ARM_REG_R0)
        st["ram"] = {a: bytes(uc.mem_read(a, n)) for a, n in st.get("dump", [])}
        STACK.append(0x03007E40 - st["sp_low"])
        return st


# ------------------------------------------------------------------ checks
def check_gen(h, st, fails, label, want=None):
    """Every generator call: blob output == host C; slots written == members."""
    for gi, gg in enumerate(st["gen"]):
        assert gg["tab"] == h.S["lg_table"]
        n, out = host_gen(h.table, gg["req"])
        size = gg["req"][3]
        if n != (gg["n"] if gg["n"] < 0x80000000 else gg["n"] - (1 << 32)):
            fails.append("%s: generator returned %d, C %d" % (label, gg["n"], n))
            continue
        if gg["out"][:40 * n] != out[:40 * n]:
            fails.append("%s: blob output differs from livegen.c" % label)
        if want:
            w = want[gi]
            for k, v in w.items():
                if gg["req"][k] != v:
                    fails.append("%s: request byte %d = %d, want %d" % (label, k, gg["req"][k], v))
    return True


def members(out, n):
    r = []
    for i in range(n):
        m = out[40 * i:40 * i + 40]
        mv = list(struct.unpack_from("<4H", m, 6))
        r.append({"species": struct.unpack_from("<H", m, 0)[0], "item": struct.unpack_from("<H", m, 14)[0], "moves": mv,
                  "evs": [m[26]] * 6, "nature": m[21], "ability": 1 if m[20] == 1 else 0, "iv": m[25],
                  "friendship": 0 if 218 in mv else 255})
    return r


def check_slots(st, first, gen_index, level, fails, label, h):
    gg = st["gen"][gen_index]
    n, out = host_gen(h.table, gg["req"])
    for i, w in enumerate(members(out, n)):
        m = st["mons"].get(first + i)
        if not m:
            fails.append("%s: slot %d empty" % (label, first + i))
            continue
        for k, v in w.items():
            if m.get(k) != v:
                fails.append("%s: slot %d %s = %s, want %s" % (label, first + i, k, m.get(k), v))
        if m.get("level") != level:
            fails.append("%s: slot %d level %s, want %s" % (label, first + i, m.get("level"), level))
    return n


def excl(req):
    ns, ni = req[6], req[7]
    return list(struct.unpack_from("<%dH" % ns, req, 12)), list(struct.unpack_from("<%dH" % ni, req, 24))


# ------------------------------------------------------------------ lane Z3: Emerald Battle Dome and Battle Factory
K_ID = 0x9E3779B9
SB2 = 0x02025000


def z3_fmon(m, items):
    """The cache entry (struct FacilityMon) the hook must write for one generator member."""
    it = struct.unpack_from("<H", m, 14)[0]
    idx = 0
    if it:
        for k in range(1, len(items)):
            if items[k] == it:
                idx = k
                break
    ev = (0x3F if m[26] else 0) | 0x80 | (0x40 if m[20] == 1 else 0)
    return bytes(m[0:2]) + bytes(m[6:14]) + bytes([idx, ev, m[21] if m[21] < 25 else 0, 0, 0, 0])


class Z3:
    def __init__(self, h):
        self.h, D = h, h.D
        self.D = D
        self.lc = D["LC_BASE"]
        self.mons = D["LC_MONS"]
        n = D["FH_NITEMS"]
        o = h.S["fh_items"] - h.start
        self.items = list(struct.unpack_from("<%dH" % n, h.blob, o))
        self.dump = [(SB2, 0x1000), (self.lc, 48 + 160 * 16 + 120), (D["A_gFacilityTrainerMons"], 4)]

    def expect(self, seed, id_, n=1):
        req = bytearray(36)
        req[0], req[1], req[2], req[3], req[4] = 1, 0xFF, 0xFF, n, 2
        struct.pack_into("<I", req, 8, (seed ^ (id_ * K_ID)) & 0xFFFFFFFF)
        got, out = host_gen(self.h.table, req)
        assert got == n, got
        return [z3_fmon(out[40 * i:40 * i + 40], self.items) for i in range(n)], bytes(req)

    def ram(self, sb=None, cache=None, extra=None):
        D = self.D
        m = {D["A_gSaveBlock2Ptr"]: struct.pack("<I", SB2), SB2: bytes(sb if sb is not None else bytearray(0x1000))}
        if cache is not None:
            m[self.lc] = bytes(cache)
        m.update(extra or {})
        return m

    def run(self, fn, args, ram, vars_, rng, x=None, lr=MAGIC | 1, count=False):
        st = {"vars": vars_, "rng": rng, "mem": ram, "dump": self.dump, "count": count}
        st.update(x or {})
        st = self.h.call(self.h.S[fn], args, st, lr=lr)
        return st, bytearray(st["ram"][SB2]), bytearray(st["ram"][self.lc])

    def entry(self, cache, id_):
        return bytes(cache[48 + 16 * id_:48 + 16 * id_ + 16])

    def valid(self, cache, id_):
        return (cache[16 + (id_ >> 3)] >> (id_ & 7)) & 1

    def sbv(self, sb, name, n=1):
        o = self.D[name]
        return int.from_bytes(sb[o:o + n], "little")

    def dseed(self, sb):
        D = self.D
        return sb[D["SB_DSEED0"]] | sb[D["SB_DSEED0"] + 1] << 8 | sb[D["SB_DSEED2"]] << 16 | sb[D["SB_DSEED3"]] << 24

    def fseed(self, sb):
        D = self.D
        return sb[D["SB_FSEED0"]] | sb[D["SB_FSEED1"]] << 8 | sb[D["SB_FSEED2"]] << 16


def z3_seed_from_log(st, mask):
    rs = [x[1] for x in st["log"] if x[0] == "Random"]
    for i in range(0, len(rs) - 1, 2):
        v = ((rs[i] << 16) | rs[i + 1]) & mask
        if v:
            return v
    return None


def z3_cases(h, seeds, fails, counts):
    z = Z3(h)
    D = h.D
    cases = 0
    truth = {"SB_DOMETR": 0xD24, "SB_DOMETR_SIZE": 4, "SB_DOMEMONS": 0xD64, "SB_DOMELVL": 0xD0A, "SB_DSEED0": 0xDC4, "SB_DSEED2": 0xEFA,
             "SB_DSEED3": 0xEFB, "SB_FCOUNT": 0xD09, "SB_LVLMODE": 0xCA9, "SB_FSEED0": 0xE11, "SB_FSEED1": 0xE2B, "SB_FSEED2": 0xE69,
             "RENTAL_OFS": 0xE70}
    wrong = {k: (hex(D.get(k, -1)), hex(v)) for k, v in truth.items() if D.get(k) != v}
    if wrong:
        fails.append("emerald Z3: saved-frontier offsets differ from the game's (pret global.h offset comments, agbcc layout): %s" % wrong)
    cases += 1
    D.update(truth)
    V = {0x40CE: 0, 0x40CF: 1}        # singles, Dome
    VF = {0x40CE: 0, 0x40CF: 4}       # singles, Factory
    sp8004 = D["A_gSpecialVar_0x8004"]
    lvl_ofs = D["SB_LVLMODE"]
    for s in range(seeds):
        rng = 0x5EED + s * 2654435761
        lab = "emerald Z3 dome seed %d" % s
        mode = s % 2                   # singles / doubles
        V = {0x40CE: mode, 0x40CF: 1}
        # ---- 1. the tourney draw: dispatcher INIT_TRAINERS arms the draw; every pick is a fresh cache slot
        sb = bytearray(0x1000)
        sb[lvl_ofs] = (s % 2)          # lvlMode 50 / open
        sb[D["SB_DOMELVL"]] = 1 + (s % 2)
        seen = {}

        def orig_disp(st, u):
            seen["draw"] = u.mem_read(z.lc + 12, 1)[0]
        st, sb, cache = z.run("fh_CallBattleDomeFunction", [], z.ram(sb, None, {sp8004: struct.pack("<H", 22)}), V, rng,
                              {"orig_CallBattleDomeFunction": orig_disp})
        if seen.get("draw") != 2 or cache[12] != 0:
            fails.append("%s: draw flag %s during INIT_TRAINERS, %d after" % (lab, seen.get("draw"), cache[12]))
        if st["gen"]:
            fails.append("%s: dispatcher generated before the draw" % lab)
        # picks (as InitDomeTrainers would call GetRandomFrontierMonFromSet), carried RAM between calls
        cache[12] = 2
        picks = []
        npick = 45 + (s % 9)
        dseed = None
        for k in range(npick):
            st, sb, cache = z.run("fh_GetRandomFrontierMonFromSet", [17 + k], z.ram(sb, cache), V, rng + 7 * k, count=(s == 0 and k == 0))
            if k == 0:
                dseed = z3_seed_from_log(st, 0xFFFFFFFF)
                if z.dseed(sb) != dseed:
                    fails.append("%s: tourney seed %08X saved, want Random()<<16|Random() %s" % (lab, z.dseed(sb), dseed))
                if st["count"]:
                    counts.append(("emerald", "FH", "Z3 one cache set (Dome pick)", st["insns"]))
            elif z.dseed(sb) != dseed:
                fails.append("%s: seed changed at pick %d" % (lab, k))
            want_id = k % 93
            if st["r0"] != want_id:
                fails.append("%s: pick %d returned id %d, want %d" % (lab, k, st["r0"], want_id))
            picks.append(st["r0"])
            exp, req = z.expect(dseed, want_id)
            if k < 93:
                if len(st["gen"]) != 1 or st["gen"][0]["req"] != req:
                    fails.append("%s: pick %d request differs" % (lab, k))
                check_gen(h, st, fails, lab + " pick %d" % k)
            if z.entry(cache, want_id) != exp[0] or not z.valid(cache, want_id):
                fails.append("%s: cache entry %d differs from livegen.c" % (lab, want_id))
            if struct.unpack("<I", st["ram"][D["A_gFacilityTrainerMons"]])[0] != z.mons:
                fails.append("%s: gFacilityTrainerMons not the cache after a pick" % lab)
            cases += 1
        # ---- 2. the saved tourney: 15 trainers x 3 ids (from the picks), Tucker in slot 1 when s is odd
        tr = list(range(16))
        for i, t_ in enumerate([1023] + [100 + i for i in range(15)]):
            struct.pack_into("<HH", sb, D["SB_DOMETR"] + D.get("SB_DOMETR_SIZE", 2) * i, t_, 0xA5A5)
        ids = [picks[(3 * i + j) % len(picks)] for i in range(16) for j in range(3)]
        brain = s % 2 == 1
        if brain:
            struct.pack_into("<H", sb, D["SB_DOMETR"] + D.get("SB_DOMETR_SIZE", 2), 1022)
        sb[D["SB_DOMEMONS"]:D["SB_DOMEMONS"] + 96] = struct.pack("<48H", *ids)
        regular = ids[6:] if brain else ids[3:]
        before = {i: z.entry(cache, i) for i in set(regular)}
        if brain:      # Tucker's group, through a getter (as the draw's GetFrontierBrainMonSpecies would)
            st, sb, cache = z.run("fh_GetFrontierBrainMonSpecies", [1], z.ram(sb, cache), V, rng)
            bexp, breq = z.expect(dseed, 93, 3)
            if [z.entry(cache, 93 + i) for i in range(3)] != bexp:
                fails.append("%s: Tucker's cache group differs from livegen.c" % lab)
            if st["r0"] != struct.unpack_from("<H", bexp[1])[0]:
                fails.append("%s: GetFrontierBrainMonSpecies(1) = %d" % (lab, st["r0"]))
            check_gen(h, st, fails, lab + " tucker")
            before.update({93 + i: bexp[i] for i in range(3)})
            cases += 1
        cache[12] = 0                  # the dispatcher ends the draw
        # ---- 3. reset: the cache RAM is gone (zero, or stale bytes); any Dome function rebuilds it from the save
        for wipe, name in ((bytearray(len(cache)), "power-on zeros"), (bytearray(b"\xa5" * len(cache)), "garbage")):
            for fn_id in (7, 5, 1):     # tourney tree, opponent party, get data
                st, sb2, c2 = z.run("fh_CallBattleDomeFunction", [], z.ram(sb, wipe, {sp8004: struct.pack("<H", fn_id)}), V, rng + 99,
                                    {"orig_CallBattleDomeFunction": lambda st, u: None}, count=(s == 0 and fn_id == 7 and name == "power-on zeros"))
                if z.dseed(sb2) != dseed:
                    fails.append("%s: seed changed by a rebuild (%s)" % (lab, name))
                bad = [i for i, e in before.items() if z.entry(c2, i) != e or not z.valid(c2, i)]
                if bad:
                    fails.append("%s: after a reset (%s, fn %d) ids %s differ from what was shown" % (lab, name, fn_id, bad[:5]))
                want_calls = len(set(regular)) + (1 if brain else 0)
                if len(st["gen"]) != want_calls:
                    fails.append("%s: rebuild made %d generator calls, want %d" % (lab, len(st["gen"]), want_calls))
                check_gen(h, st, fails, lab + " rebuild")
                if st["count"]:
                    counts.append(("emerald", "FH", "Z3 Dome rebuild after a reset (all saved sets)", st["insns"]))
                cases += 1
        # a valid cache is not regenerated
        st, _, _ = z.run("fh_CallBattleDomeFunction", [], z.ram(sb, cache, {sp8004: struct.pack("<H", 7)}), V, rng,
                         {"orig_CallBattleDomeFunction": lambda st, u: None})
        if st["gen"]:
            fails.append("%s: valid cache regenerated" % lab)
        # ---- 4. SetFacilityPtrsGetLevel (Dome): ensure + pointer to the cache
        st, _, _ = z.run("fh_SetFacilityPtrsGetLevel", [], z.ram(sb, cache, {D["A_gFacilityTrainerMons"]: struct.pack("<I", 0x085D97BC)}), V, rng,
                         {"orig_SetFacilityPtrsGetLevel": lambda st, u: 50})
        if struct.unpack("<I", st["ram"][D["A_gFacilityTrainerMons"]])[0] != z.mons or st["r0"] != 50:
            fails.append("%s: SetFacilityPtrsGetLevel did not point at the cache" % lab)
        cases += 1
        # ---- 5. Tucker's battle party and getters
        if brain:
            bits = [0b011, 0b101, 0b110, 0b111][s % 4]
            lv = (50, 100, 255)[s % 3]
            st, _, _ = z.run("fh_CreateFrontierBrainPokemon", [], z.ram(sb, cache), V, rng,
                             {"xstubs": {"GetDomeTrainerSelectedMons": lambda st, u, b=bits: b, "TrainerIdToDomeTournamentId": lambda st, u: 1,
                                         "SetFacilityPtrsGetLevel": lambda st, u, lv=lv: lv}})
            if st["gen"] or ("CreateFrontierBrainPokemon",) in st["log"]:
                fails.append("%s: Tucker's party generated anew or retail builder called" % lab)
            k = 0
            for i in range(3):
                if not bits >> i & 1:
                    continue
                e = before[93 + i]
                sp_, mv = struct.unpack_from("<H", e)[0], list(struct.unpack_from("<4H", e, 2))
                m = st["mons"].get(k, {})
                want = {"species": sp_, "moves": mv, "item": z.items[e[10]], "nature": e[12], "iv": 31, "level": lv,
                        "evs": [255 if e[11] >> b & 1 else 0 for b in range(6)], "ability": 1 if e[11] & 0x40 else 0,
                        "friendship": 0 if 218 in mv else 255}
                for kk, v in want.items():
                    if m.get(kk) != v:
                        fails.append("%s: Tucker slot %d %s = %s, want %s" % (lab, k, kk, m.get(kk), v))
                k += 1
            for fn, args, f in (("fh_GetFrontierBrainMonMove", [2, 3], lambda e: struct.unpack_from("<H", e, 2 + 2 * 3)[0]),
                                ("fh_GetFrontierBrainMonNature", [0], lambda e: e[12]),
                                ("fh_GetFrontierBrainMonEvs", [1, 4], lambda e: 255 if e[11] >> 4 & 1 else 0)):
                st, _, _ = z.run(fn, args, z.ram(sb, cache), V, rng)
                if st["r0"] != f(before[93 + args[0]]) or st["gen"]:
                    fails.append("%s: %s%s = %d" % (lab, fn, args, st["r0"]))
                cases += 1
        # ---- 6. a tourney saved before this patch (retail ids, no seed): adopted once (ids 3i+j, live sets)
        if s < seeds // 4 + 1:
            old = bytearray(sb)
            for b in (D["SB_DSEED0"], D["SB_DSEED0"] + 1, D["SB_DSEED2"], D["SB_DSEED3"]):
                old[b] = 0
            old[D["SB_DOMEMONS"]:D["SB_DOMEMONS"] + 96] = struct.pack("<48H", *[(300 + 7 * i) % 882 for i in range(48)])
            st, sb3, c3 = z.run("fh_CallBattleDomeFunction", [], z.ram(old, bytearray(len(cache)), {sp8004: struct.pack("<H", 7)}), V, rng + 5,
                                {"orig_CallBattleDomeFunction": lambda st, u: None})
            ns = z.dseed(sb3)
            mo = struct.unpack_from("<48H", sb3, D["SB_DOMEMONS"])
            for i in range(16):
                t = struct.unpack_from("<H", sb3, D["SB_DOMETR"] + D.get("SB_DOMETR_SIZE", 2) * i)[0] & 0x3FF
                for j in range(3):
                    if t in (1022, 1023):
                        if mo[3 * i + j] != ((300 + 7 * (3 * i + j)) % 882):
                            fails.append("%s adopt: player/brain entry changed" % lab)
                        continue
                    if mo[3 * i + j] != 3 * i + j or z.entry(c3, 3 * i + j) != z.expect(ns, 3 * i + j)[0][0]:
                        fails.append("%s adopt: trainer %d mon %d" % (lab, i, j))
            if not ns or ns != z3_seed_from_log(st, 0xFFFFFFFF):
                fails.append("%s adopt: seed %08X" % (lab, ns))
            allowed = {D["SB_DSEED0"], D["SB_DSEED0"] + 1, D["SB_DSEED2"], D["SB_DSEED3"]}
            for i in range(16):
                t = struct.unpack_from("<H", old, D["SB_DOMETR"] + D.get("SB_DOMETR_SIZE", 2) * i)[0] & 0x3FF
                if t not in (1022, 1023):
                    for j in range(3):
                        allowed |= {D["SB_DOMEMONS"] + 6 * i + 2 * j, D["SB_DOMEMONS"] + 6 * i + 2 * j + 1}
            stray = [hex(i) for i in range(len(old)) if old[i] != sb3[i] and i not in allowed]
            if stray:
                fails.append("%s adopt: saved bytes outside the regular trainers' set ids and the seed changed: %s" % (lab, stray[:8]))
            cases += 1
        # ---- 7. negatives: no draw -> retail GetRandomFrontierMonFromSet; other facility -> retail getters/pointer
        st, _, c4 = z.run("fh_GetRandomFrontierMonFromSet", [5], z.ram(sb, cache), V, rng, {"orig_GetRandomFrontierMonFromSet": lambda st, u: 321})
        if st["r0"] != 321 or st["gen"]:
            fails.append("%s: GetRandomFrontierMonFromSet outside a draw not retail" % lab)
        for fac in (0, 2, 3, 5, 6):
            st, _, _ = z.run("fh_GetFrontierBrainMonSpecies", [0], z.ram(sb, cache), {0x40CE: 0, 0x40CF: fac}, rng,
                             {"orig_GetFrontierBrainMonSpecies": lambda st, u: 251})
            if st["r0"] != 251 or st["gen"]:
                fails.append("%s: brain getter facility %d not retail" % (lab, fac))
            st, _, _ = z.run("fh_SetFacilityPtrsGetLevel", [], z.ram(sb, cache, {D["A_gFacilityTrainerMons"]: struct.pack("<I", 0x085D97BC)}),
                             {0x40CE: 0, 0x40CF: fac}, rng, {"orig_SetFacilityPtrsGetLevel": lambda st, u: 50})
            if struct.unpack("<I", st["ram"][D["A_gFacilityTrainerMons"]])[0] != 0x085D97BC or st["gen"]:
                fails.append("%s: SetFacilityPtrsGetLevel facility %d touched the pointer" % (lab, fac))
            cases += 2
        for vv in ({0x40CE: 2, 0x40CF: 1}, {0x40CE: 3, 0x40CF: 1}):
            st, _, _ = z.run("fh_SetFacilityPtrsGetLevel", [], z.ram(sb, cache, {D["A_gFacilityTrainerMons"]: struct.pack("<I", 0x085D97BC)}),
                             vv, rng, {"orig_SetFacilityPtrsGetLevel": lambda st, u: 50})
            if struct.unpack("<I", st["ram"][D["A_gFacilityTrainerMons"]])[0] != 0x085D97BC:
                fails.append("%s: multis touched the pointer" % lab)
            cases += 1

        # ================= Factory
        labf = "emerald Z3 factory seed %d" % s
        VF = {0x40CE: mode, 0x40CF: 4}
        sbf = bytearray(0x1000)
        sbf[lvl_ofs] = s % 2
        # stale Dome data in the cache must survive the Factory (separate id ranges and seeds)
        cf = bytearray(cache)
        seen = {}

        def orig_f(st, u):
            seen["called"] = 1
        st, sbf, cf = z.run("fh_CallBattleFactoryFunction", [], z.ram(sbf, cf, {sp8004: struct.pack("<H", 13)}), VF, rng + 3,
                            {"orig_CallBattleFactoryFunction": orig_f})
        fseed = z3_seed_from_log(st, 0xFFFFFF)
        if not seen or z.fseed(sbf) != fseed or z.sbv(sbf, "SB_FCOUNT") != 0 or st["gen"]:
            fails.append("%s: GENERATE_RENTAL_MONS: seed %06X (want %s), counter %d" % (labf, z.fseed(sbf), fseed, z.sbv(sbf, "SB_FCOUNT")))
        if z.dseed(sbf) != 0:
            fails.append("%s: Factory touched the Dome seed" % labf)
        npick = 6 + 3 * 7 + 3 + (s % 40)       # rentals, 7 opponents, Noland, rejections (wraps past 64 when s >= 28)
        got_ids = []
        for k in range(npick):
            st, sbf, cf = z.run("fh_GetFactoryMonId", [s % 2, s % 8, k % 2], z.ram(sbf, cf), VF, rng + 11 * k)
            want = 96 + (k & 63)
            if st["r0"] != want or z.sbv(sbf, "SB_FCOUNT") != ((k + 1) & 0xFF):
                fails.append("%s: pick %d id %d counter %d" % (labf, k, st["r0"], z.sbv(sbf, "SB_FCOUNT")))
            exp, req = z.expect(fseed, want)
            if k < 64:
                if len(st["gen"]) != 1 or st["gen"][0]["req"] != req:
                    fails.append("%s: pick %d request" % (labf, k))
                check_gen(h, st, fails, labf)
            elif st["gen"]:
                fails.append("%s: wrapped pick %d regenerated a valid slot" % (labf, k))
            if z.entry(cf, want) != exp[0]:
                fails.append("%s: cache entry %d differs from livegen.c" % (labf, want))
            got_ids.append(st["r0"])
            cases += 1
        # the Dome's entries are still there
        if any(z.entry(cf, i) != e for i, e in before.items()):
            fails.append("%s: Factory picks changed the Dome's cache entries" % labf)
        # saved rentals: 3 player + 3 opponent ids
        rent = [got_ids[(5 * k + s) % len(got_ids)] for k in range(6)]
        for k in range(6):
            struct.pack_into("<H", sbf, D["RENTAL_OFS"] + 12 * k, rent[k])
        keep = {r: z.entry(cf, r) for r in rent}
        for fn, x in (("fh_DoBattleFactorySelectScreen", {"orig_DoBattleFactorySelectScreen": lambda st, u: None}),
                      ("fh_DoBattleFactorySwapScreen", {"orig_DoBattleFactorySwapScreen": lambda st, u: None}),
                      ("fh_CallBattleFactoryFunction", {"orig_CallBattleFactoryFunction": lambda st, u: None}),
                      ("fh_SetFacilityPtrsGetLevel", {"orig_SetFacilityPtrsGetLevel": lambda st, u: 100})):
            st, sb5, c5 = z.run(fn, [], z.ram(sbf, bytearray(len(cf)), {sp8004: struct.pack("<H", 10)}), VF, rng + 1, x)
            bad = [r for r, e in keep.items() if z.entry(c5, r) != e or not z.valid(c5, r)]
            if bad or z.fseed(sb5) != fseed or len(st["gen"]) != len(set(rent)):
                fails.append("%s: %s after a reset: ids %s differ, %d calls" % (labf, fn, bad, len(st["gen"])))
            check_gen(h, st, fails, labf + " rebuild")
            if fn == "fh_SetFacilityPtrsGetLevel" and struct.unpack("<I", st["ram"][D["A_gFacilityTrainerMons"]])[0] != z.mons:
                fails.append("%s: SetFacilityPtrsGetLevel (Factory) pointer" % labf)
            cases += 1
        # rentals saved before this patch: adopted (ids 96..101, counter 6)
        if s < seeds // 4 + 1:
            old = bytearray(sbf)
            for k in range(6):
                struct.pack_into("<H", old, D["RENTAL_OFS"] + 12 * k, 100 + 50 * k)
            st, sb6, c6 = z.run("fh_DoBattleFactorySelectScreen", [], z.ram(old, bytearray(len(cf))), VF, rng + 2,
                                {"orig_DoBattleFactorySelectScreen": lambda st, u: None})
            ns = z.fseed(sb6)
            ok = ns == z3_seed_from_log(st, 0xFFFFFF) and z.sbv(sb6, "SB_FCOUNT") == 6
            for k in range(6):
                r = struct.unpack_from("<H", sb6, D["RENTAL_OFS"] + 12 * k)[0]
                ok = ok and r == 96 + k and z.entry(c6, r) == z.expect(ns, r)[0][0]
            if not ok:
                fails.append("%s: adoption of old rentals" % labf)
            cases += 1
        # Slateport Battle Tent (lvlMode 2): retail
        tsb = bytearray(sbf)
        tsb[lvl_ofs] = 2
        st, sb7, _ = z.run("fh_GetFactoryMonId", [2, 0, 0], z.ram(tsb, cf), VF, rng, {"orig_GetFactoryMonId": lambda st, u: 77})
        if st["r0"] != 77 or st["gen"] or sb7 != tsb:
            fails.append("%s: tent GetFactoryMonId not retail" % labf)
        st, sb7, _ = z.run("fh_CallBattleFactoryFunction", [], z.ram(tsb, None, {sp8004: struct.pack("<H", 13)}), VF, rng,
                           {"orig_CallBattleFactoryFunction": lambda st, u: None})
        if st["gen"] or sb7 != tsb:
            fails.append("%s: tent dispatcher touched the save or generated" % labf)
        st, _, _ = z.run("fh_SetFacilityPtrsGetLevel", [], z.ram(tsb, cf, {D["A_gFacilityTrainerMons"]: struct.pack("<I", 0x08611370)}), VF, rng,
                         {"orig_SetFacilityPtrsGetLevel": lambda st, u: 30})
        if struct.unpack("<I", st["ram"][D["A_gFacilityTrainerMons"]])[0] != 0x08611370:
            fails.append("%s: tent pointer changed" % labf)
        cases += 3
    # every item the generator can give is in the item table
    t = h.table
    offs = struct.unpack_from("<8H", t, 16)
    o, nt = offs[5], t[6]
    ids = set(struct.unpack_from("<%dH" % (t[o] + t[o + 1] + 2 * nt), t, o + 4)) - {0}
    missing = sorted(ids - set(z.items))
    if missing:
        fails.append("emerald Z3: generator items not in fh_items: %s" % missing)
    cases += 1
    return cases


# ------------------------------------------------------------------ lane K4: AI flags land where the battle AI reads them
PRET = "/home/gyarados/AI/pret"
PRET_REPO = {"frlg": "pokefirered", "em": "pokeemerald", "rs": "pokeruby"}
CSIZE = {"u8": 1, "s8": 1, "u16": 2, "s16": 2, "u32": 4, "s32": 4}


def pret_struct(text, name):
    """Field offsets of a C struct from pret's header text (scalars, fixed arrays, pointers; natural alignment)."""
    m = re.search(r"struct %s\b[^{;]*\{(.*?)\};" % name, text, re.S)
    body = re.sub(r"//[^\n]*|/\*.*?\*/", "", m.group(1), flags=re.S)
    off, out = 0, {}
    for decl in body.split(";"):
        decl = decl.strip()
        if not decl:
            continue
        mm = re.match(r"(?:struct\s+)?(\w+)\s*(\*?)\s*(\w+)\s*(?:\[(\w+)\])?$", decl)
        typ, ptr, fld, arr = mm.groups()
        size = 4 if ptr else CSIZE[typ]
        n = 4 if arr == "MAX_MON_MOVES" else (int(arr, 0) if arr else 1)
        off = (off + size - 1) // size * size
        out[fld] = off
        off += size * n
    return out


def pret_ai_layout(fam):
    """(ai pointer offset in BattleResources or None, aiFlags offset in AI_ThinkingStruct, fixed struct address or None),
    read from pret, plus the checks that the battle AI reads AI_THINKING_STRUCT->aiFlags through that path."""
    repo = os.path.join(PRET, PRET_REPO[fam])
    bh = open(os.path.join(repo, "include", "battle.h")).read()
    ai = pret_struct(bh, "AI_ThinkingStruct")
    src = open(os.path.join(repo, "src", "battle_ai_script_commands.c")).read()
    reads = "while (AI_THINKING_STRUCT->aiFlags != 0)" in src and "AI_THINKING_STRUCT->aiFlags & 1" in src
    if fam == "rs":
        ew = open(os.path.join(repo, "include", "ewram.h")).read()
        m = re.search(r"#define AI_THINKING_STRUCT\s+\(\(struct AI_ThinkingStruct \*\)\(gSharedMem \+ (0x[0-9A-Fa-f]+)\)\)", ew)
        return None, ai["aiFlags"], int(m.group(1), 16), reads and m is not None
    br = pret_struct(bh, "BattleResources")
    via = re.search(r"#define AI_THINKING_STRUCT\s+\(?(?:\(struct AI_ThinkingStruct \*\))?\(gBattleResources->ai\)\)?", src)
    ptr_var = "extern struct BattleResources *gBattleResources;" in bh
    return br["ai"], ai["aiFlags"], None, reads and via is not None and ptr_var


def aiflags_cases(h, g, fam, data, fails, label_extra=""):
    """rm_BattleAI_SetupAIData (the REMATCH hook around the game's BattleAI_SetupAIData) on synthetic memory laid out
    as pret declares it: the OR'ed flags must land in AI_ThinkingStruct.aiFlags (the field the AI loop reads), and
    nothing else in the structs, the pointer variable or the word the old (double-dereference) form used may change."""
    ai_off, fl_off, fixed, src_ok = pret_ai_layout(fam)
    n = 0
    if not src_ok:
        fails.append("%s AIFLAGS: pret source check failed (AI_THINKING_STRUCT path / aiFlags loop)" % g)
    gh = open(os.path.join(B, g, h.blk_dir, "game.h")).read()
    m = re.search(r"#define AI_FLAGS_PTR (.*)", gh)
    expr = m.group(1)
    v0, rmf = h.D["RM_VAR0"], h.D["RM_AI_FLAGS"]
    opp = h.D["A_gTrainerBattleOpponent"]
    if fam == "rs":
        ai_at = fixed + 0x02000000
        mem0 = {ai_at: bytes(range(0x40, 0x40 + 0x1C))}
        dumps = [(ai_at, 0x1C)]
        stale = None
    else:
        var = int(re.search(r"0x([0-9A-Fa-f]{8})u", expr).group(1), 16)
        res, ai_at, stale = 0x0203E000, 0x0203E100, 0x0203E200
        resb = bytearray(range(0x80, 0xA0))
        struct.pack_into("<I", resb, ai_off, ai_at)
        varw = bytearray(range(0x10, 0x28))
        struct.pack_into("<I", varw, 0, res)
        struct.pack_into("<I", varw, 0x14, stale)          # the word the old form dereferenced
        mem0 = {var: bytes(varw), res: bytes(resb), ai_at: bytes(range(0x40, 0x40 + 0x1C)), stale: bytes(range(0xC0, 0xE0))}
        dumps = [(var, 0x18), (res, 0x20), (ai_at, 0x1C), (stale, 0x20)]
        if expr.count("*(volatile u32 *)") != 3:
            fails.append("%s AIFLAGS: AI_FLAGS_PTR is not the triple dereference: %s" % (g, expr))
    game_flags = 0x00000007

    def orig(st, u):        # the game's BattleAI_SetupAIData: writes the trainer's own flags into aiFlags
        u.mem_write(ai_at + fl_off, struct.pack("<I", game_flags))
    for li, L in enumerate(data["leaders"]):
        ids = [L["trainer_ref"]["value"]] if not (fam == "frlg" and L["role"] == "champion") else [438, 439, 440]
        for tid in ids:
            for act, want_or in (((li + 1) << 12, rmf), (0, 0)):
                mem = dict(mem0)
                mem[opp] = struct.pack("<H", tid)
                st = h.call(h.S["rm_BattleAI_SetupAIData"], [0xF], {"vars": {v0 + 2: act}, "mem": mem, "dump": dumps,
                                                                    "orig_BattleAI_SetupAIData": orig})
                lab = "%s%s AIFLAGS %s tid %d %s" % (g, label_extra, L["key"], tid, "active" if act else "inactive")
                for a, ln in dumps:
                    want = bytearray(mem0[a][:ln])
                    if a == ai_at:
                        struct.pack_into("<I", want, fl_off, game_flags | want_or)
                    if st["ram"][a] != bytes(want):
                        fails.append("%s: memory at 0x%08X is %s, want %s" % (lab, a, st["ram"][a].hex(), bytes(want).hex()))
                n += 1
    return n, dict(ai_ptr_offset=ai_off, aiflags_offset=fl_off, fixed=fixed, expr=expr)


def main():
    global ROMDIR
    seeds = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    ROMDIR = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "out-live", "all")
    sys.path.insert(0, HERE)
    import q7  # noqa
    rep, fails, counts = {}, [], []
    roms = {}
    import glob
    only = os.environ.get("TL_GAMES", "").split()
    for g in [x for x in NAME if not only or x in only]:
        p = glob.glob(os.path.join(ROMDIR, g, "*+q7.gba"))
        p = [x for x in p if "published" not in x]
        roms[g] = open(sorted(p)[0], "rb").read()
    for g in roms:
        fam = FAM[g]
        cases = 0
        # ---------------- REMATCH
        h = Harness(g, "REMATCH", roms[g])
        data = json.load(open(os.path.join(q7.REMATCH_DIR, q7.JSON_NAME[g] + ".json")))
        v0 = h.D["RM_VAR0"]
        for li, L in enumerate(data["leaders"]):
            theme = L["theme_types"][0]["id"] if isinstance(L["theme_types"], list) else 0xFF
            ids = [L["trainer_ref"]["value"]] if not (fam == "frlg" and L["role"] == "champion") else [438, 439, 440]
            for s in range(seeds):
                cnt = s % 8   # won rematches (3-bit counter)
                vars_ = {v0: 0, v0 + 1: 0, v0 + 2: (li + 1) << 12}
                slot_var, sh = li // 5, (li % 5) * 3
                vars_[v0 + slot_var] |= (min(cnt, 7) << sh)
                l255 = (s % 3) != 0
                st = {"vars": vars_, "rng": 0x9E3779B9 * (s + 1) + li, "l255": l255, "count": s == 0,
                      "orig_CreateNPCTrainerParty": lambda st, u: [st["mons"].update({k: {"species": 1, "level": 20, "item": 0}}) for k in range(3)] and 3}
                tid = ids[s % len(ids)]
                st = h.call(h.S["rm_CreateNPCTrainerParty"], [h.enemy, tid, 1], st)
                lab = "%s REMATCH %s seed %d" % (g, L["key"], s)
                c = min(cnt, 6)
                lvl = q7.REMATCH_LADDER[c] if c < 6 else q7.REMATCH_AFTER
                if lvl > 100 and not l255:
                    lvl = 100
                if len(st["gen"]) != 1:
                    fails.append("%s: %d generator calls" % (lab, len(st["gen"])))
                    continue
                check_gen(h, st, fails, lab, [{0: 0, 1: theme, 2: 0xFF, 3: 6, 4: 0, 6: 0, 7: 0}])
                n = check_slots(st, 0, 0, lvl, fails, lab, h)
                if st["r0"] != n:
                    fails.append("%s: returned %d" % (lab, st["r0"]))
                rs = [x[1] for x in st["log"] if x[0] == "Random"]
                seed = struct.unpack_from("<I", st["gen"][0]["req"], 8)[0]
                if len(rs) < 2 or seed != ((rs[0] << 16) | rs[1]):
                    fails.append("%s: seed is not Random()<<16|Random()" % lab)
                if st["count"]:
                    counts.append((g, "REMATCH", L["key"], st["insns"]))
                cases += 1
            # a trainer that is not the active leader's: party untouched
            st = h.call(h.S["rm_CreateNPCTrainerParty"], [h.enemy, 1, 1], {"vars": {v0 + 2: (li + 1) << 12},
                        "orig_CreateNPCTrainerParty": lambda st, u: [st["mons"].update({0: {"species": 7, "level": 5}})] and 1})
            if st["gen"] or st["mons"].get(0, {}).get("species") != 7:
                fails.append("%s REMATCH %s: other trainer changed" % (g, L["key"]))
        # ---------------- lane K4: AI flags (LIVE build, then the POOL REMATCH build from the POOL all-blocks IPS)
        nl, lay = aiflags_cases(h, g, fam, data, fails)
        Gc = q7.caps.GAMES[g]
        base = q7.caps.rd(Gc["bases"]["unnerf"])
        stem = os.path.basename(Gc["bases"]["unnerf"])[:-4]
        prom = q7.romio.ips_apply(base, q7.caps.rd(os.path.join(ROMDIR, "..", "all-pool", g, stem + "+q7-pool.from-newest.ips")))
        np_, _ = aiflags_cases(Harness(g, "REMATCH", prom, "POOL"), g, fam, data, fails, " POOL")
        AIFLAGS[g] = dict(lay, calls_live=nl, calls_pool=np_)
        cases += nl + np_
        # ---------------- FACILITYHACKMONS
        h = Harness(g, "FACILITYHACKMONS", roms[g])
        if fam == "rs":
            for s in range(seeds * 4):
                lv = (50, 100, 255)[s % 3]
                st = {"rng": 77 + s * 7919, "count": s == 0,
                      "orig_FillBattleTowerTrainerParty": lambda st, u, lv=lv: [st["mons"].update({k: {"species": 25 + k, "level": lv, "item": 0}}) for k in range(3)] and None}
                st = h.call(h.S["fh_FillBattleTowerTrainerParty"], [], st)
                lab = "%s FH tower seed %d" % (g, s)
                check_gen(h, st, fails, lab, [{0: 1, 1: 0xFF, 3: 3, 4: 2, 6: 0, 7: 0}])
                n = check_slots(st, 0, 0, lv, fails, lab, h)
                if sorted(set(st["zeroed"])) != [4, 5]:
                    fails.append("%s: cleared slots %s (want 4, 5)" % (lab, st["zeroed"]))
                if st["count"]:
                    counts.append((g, "FH", "tower", st["insns"]))
                cases += 1
        elif fam == "frlg":
            stp = 0x0203F000
            for s in range(seeds * 4):
                ct = s % 4
                two = (s // 4) % 2 == 0
                lv = (30, 100, 255)[s % 3]
                state_mem = bytearray(0x400)
                state_mem[0] = 0
                state_mem[4 + 8 + 2] = ct
                mem = {stp: bytes(state_mem), h.D["A_sTrainerTowerState"]: struct.pack("<I", stp)}
                nslots = 2 if two else 1

                def ob(st, u, lv=lv, nslots=nslots):
                    for k in range(nslots):
                        st["mons"][k] = {"species": 100 + k, "level": lv, "item": 0}
                st = {"rng": 1 + s * 104729, "mem": mem, "orig_BuildEnemyParty": ob, "count": s == 0}
                st = h.call(h.S["fh_BuildEnemyParty"], [], st)
                lab = "%s FH trainer tower ct %d slots %d seed %d" % (g, ct, nslots, s)
                if ct == 1:
                    want = [{0: 0, 1: 0xFF, 3: 1, 6: 0}] + ([{0: 0, 1: 0xFF, 3: 1, 6: 1}] if two else [])
                    first = [0, 1][:len(want)]
                elif ct == 2:
                    want, first = [{0: 0, 1: 0xFF, 3: 1, 6: 0}], [0]
                else:
                    want, first = [{0: 0, 1: 0xFF, 3: nslots, 6: 0}], [0]
                if len(st["gen"]) != len(want):
                    fails.append("%s: %d generator calls, want %d" % (lab, len(st["gen"]), len(want)))
                    continue
                check_gen(h, st, fails, lab, want)
                for gi, f in enumerate(first):
                    check_slots(st, f, gi, lv, fails, lab, h)
                if ct == 1 and two:
                    exs, _ = excl(st["gen"][1]["req"])
                    if exs != [st["mons"][0]["species"]]:
                        fails.append("%s: second trainer excludes %s" % (lab, exs))
                    if st["mons"][0]["species"] == st["mons"][1]["species"]:
                        fails.append("%s: same species twice" % lab)
                if ct == 2 and two and st["mons"].get(1, {}).get("species") != 101:
                    fails.append("%s: knockout second slot changed" % lab)
                if st["count"]:
                    counts.append((g, "FH", "trainer tower", st["insns"]))
                cases += 1
        else:
            for s in range(seeds * 4):
                kind = s % 6
                fac = [0, 2, 3, 5, 6, 0][kind]
                mode = 1 if kind == 5 else 0
                lv = (50, 100, 255)[s % 3]
                vars_ = {0x40CE: mode, 0x40CF: fac}
                first, n = [(0, 3), (0, 3), (0, 3), (0, 3), (3, 1), (0, 4)][kind]

                def ob(st, u, first=first, n=n, lv=lv):
                    for k in range(first, first + n):
                        st["mons"][k] = {"species": 200 + k, "level": lv, "item": 10 + k}
                pre = {}
                if first == 3:
                    pre = {0: {"species": 150, "level": lv, "item": 44}}
                st = {"rng": 5 + s * 15485863, "vars": vars_, "mons": dict(pre), "orig_FillTrainerParty": ob, "count": s == 0}
                st = h.call(h.S["fh_FillTrainerParty"], [17, first, n], st)
                lab = "%s FH frontier trainer facility %d mode %d first %d n %d seed %d" % (g, fac, mode, first, n, s)
                check_gen(h, st, fails, lab, [{0: 1, 1: 0xFF, 3: n, 4: 2, 6: 1 if first == 3 else 0, 7: 1 if first == 3 else 0}])
                check_slots(st, first, 0, lv, fails, lab, h)
                if first == 3:
                    exs, exi = excl(st["gen"][0]["req"])
                    if exs != [150] or exi != [44]:
                        fails.append("%s: exclusions %s %s" % (lab, exs, exi))
                    if st["mons"][0]["species"] != 150:
                        fails.append("%s: kept slot changed" % lab)
                if st["count"]:
                    counts.append((g, "FH", "frontier trainer", st["insns"]))
                cases += 1
            # retail paths: multis, Dome, Factory, non-frontier trainer ids, other LR
            for vars_, tid, why in (({0x40CE: 2, 0x40CF: 0}, 17, "multis"), ({0x40CE: 3, 0x40CF: 0}, 17, "link multis"),
                                    ({0x40CE: 0, 0x40CF: 1}, 17, "dome"), ({0x40CE: 0, 0x40CF: 4}, 17, "factory"),
                                    ({0x40CE: 0, 0x40CF: 0}, 300, "record-mixing trainer"), ({0x40CE: 0, 0x40CF: 0}, 0x3FE, "brain id")):
                st = h.call(h.S["fh_FillTrainerParty"], [tid, 0, 3], {"vars": vars_, "orig_FillTrainerParty":
                            lambda st, u: [st["mons"].update({k: {"species": 9, "level": 50}}) for k in range(3)] and None})
                if st["gen"]:
                    fails.append("%s FH FillTrainerParty %s: generator called" % (g, why))
                cases += 1
            # Frontier Brains
            for s in range(seeds):
                fac = [0, 2, 3, 5, 6][s % 5]
                nb = 3 if s % 2 else 2
                lv = (50, 255)[s % 2]

                def ob(st, u, nb=nb, lv=lv):
                    for k in range(nb):
                        st["mons"][k] = {"species": 300 + k, "level": lv, "item": 0}
                st = h.call(h.S["fh_CreateFrontierBrainPokemon"], [], {"rng": 3 + s * 7, "vars": {0x40CE: 0, 0x40CF: fac}, "orig_CreateFrontierBrainPokemon": ob})
                lab = "%s FH brain facility %d n %d seed %d" % (g, fac, nb, s)
                check_gen(h, st, fails, lab, [{0: 1, 1: 0xFF, 3: nb, 4: 2, 6: 0}])
                check_slots(st, 0, 0, lv, fails, lab, h)
                cases += 1
            for fac in (4,):
                st = h.call(h.S["fh_CreateFrontierBrainPokemon"], [], {"vars": {0x40CE: 0, 0x40CF: fac}, "orig_CreateFrontierBrainPokemon":
                            lambda st, u: [st["mons"].update({0: {"species": 9, "level": 50}})] and None})
                if st["gen"]:
                    fails.append("%s FH brain facility %d: generator called" % (g, fac))
                cases += 1
            # Pike / Pyramid wild (CalculateMonStats called from the two wild routines)
            for s in range(seeds * 2):
                ra = h.D["RET_PIKE_WILD"] if s % 2 == 0 else h.D["RET_PYRAMID_WILD"]
                fac = 5 if s % 2 == 0 else 6
                lv = (45, 100, 255)[s % 3]
                st = {"rng": 11 + s * 31, "vars": {0x40CE: 0, 0x40CF: fac}, "mons": {0: {"species": 20, "level": lv, "item": 0}}}
                st = h.call(h.S["fh_CalculateMonStats"], [h.enemy], st, lr=ra | 1)
                lab = "%s FH wild %s seed %d" % (g, "pike" if fac == 5 else "pyramid", s)
                check_gen(h, st, fails, lab, [{0: 1, 1: 0xFF, 3: 1, 4: 0, 6: 0}])
                check_slots(st, 0, 0, lv, fails, lab, h)
                if ("CalculateMonStats",) in st["log"] or any(x[0] == "orig_CalculateMonStats" for x in st["log"] if len(x) == 1):
                    pass
                if sorted(set(st["zeroed"])) != [5]:
                    fails.append("%s: cleared %s" % (lab, st["zeroed"]))
                cases += 1
            for ra, why in ((0x08000123, "other caller"),):
                st = h.call(h.S["fh_CalculateMonStats"], [h.enemy], {"vars": {0x40CE: 0, 0x40CF: 5}, "mons": {0: {"species": 20, "level": 50}}}, lr=ra | 1)
                if st["gen"] or ("CalculateMonStats",) not in [x[:1] for x in st["log"]]:
                    fails.append("%s FH CalculateMonStats %s: generator called or orig not called" % (g, why))
                cases += 1
            if "fh_CallBattleDomeFunction" in h.S:
                cases += z3_cases(h, seeds, fails, counts)
        rep[g] = cases
    lines = ["%s: %d calls checked" % (g, n) for g, n in rep.items()]
    for g, a in AIFLAGS.items():
        lines.append("aiflags %s: REMATCH hook OR's RM_AI_FLAGS into %s; pret layout: %s aiFlags at +0x%02X; checked on %d LIVE + %d POOL calls "
                     "(active leader: flags = game's | RM_AI_FLAGS; inactive / other state: only the game's)" % (
                         g, a["expr"], ("fixed struct 0x%08X," % (0x02000000 + a["fixed"])) if a["fixed"] is not None else
                         "gBattleResources -> BattleResources.ai (+0x%02X) ->" % a["ai_ptr_offset"], a["aiflags_offset"], a["calls_live"], a["calls_pool"]))
    for g, b, k, n in counts:
        lines.append("speed %s %s %s: about %d Thumb instructions in the generator (block hook, upper bound); "
                     "at ~2-4 cycles each from ROM (3/1 wait states, 16-bit bus) about %.2f-%.2f s at 16.78 MHz" % (g, b, k, n, n * 2 / 16.78e6, n * 4 / 16.78e6))
    lines.append("stack: deepest use below the caller's sp over all calls = %d bytes (hook + generator + stubs' frames)" % max(STACK))
    lines += ["FAIL " + f for f in fails[:200]]
    lines.append("TEST_LIVE %s: %d calls, %d failures" % ("PASS" if not fails else "FAIL", sum(rep.values()), len(fails)))
    os.makedirs(os.path.join(HERE, "logs"), exist_ok=True)
    open(os.path.join(HERE, "logs", "test_live.txt"), "w").write("\n".join(lines) + "\n")
    json.dump({"calls": rep, "fails": fails, "speed": counts}, open(os.path.join(HERE, "logs", "test_live.json"), "w"), indent=1)
    print("\n".join(lines[-12:]))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
