#!/usr/bin/env python3
"""UNTESTED DRAFT (2026-12-02, lane P2). Host-side unicorn harness for Heart & Soul's Battle Dome and Battle Factory
LIVE (lane Z3's z3_cases, carried to the hack). No game run: the plain Heart & Soul ROM with the P2 FACILITYHACKMONS
LIVE add-on applied is mapped; the block's wrappers are entered through the hack's own patched function entries; every
game function they call (VarGet, Random32, CreateFacilityMon, ZeroEnemyPartyMons, GetDomeTrainerSelectedMons,
TrainerIdToDomeTournamentId, the orig_* trampolines) is a Python stub; the livegen blob and the hack's table run as
Thumb code from the ROM. RAM (save block, cache) is carried between calls to simulate draws, saves and resets.
Checks: every generator call's output = livegen.c (host lgreq) for the same request; the request is facility mode,
mixed, item clause, the right size and seed = challenge seed ^ (first id * 0x9E3779B9); every cache entry = the
host-converted TrainerMon; Dome draw/renumbering/reseeding, Tucker's getters and party, rebuild after a reset (zeros
and garbage), adoption of old saves, Factory rentals/picks/wrap/reset/adoption, and the negative paths (tent, other
facilities, multis, InitRandomTourneyTreeResults returning early).
usage: <python with unicorn> uc_p2.py --seeds N OUT.json"""
import argparse
import json
import os
import random
import struct
import sys

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_HOOK_MEM_READ, UcError
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP,
                               UC_ARM_REG_LR, UC_ARM_REG_PC)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import uc_live as U  # noqa: E402
import pkg_live as PK  # noqa: E402

GBA, RET = 0x08000000, 0x0F000000
KEY = "heart-and-soul"
SB2_AT = 0x02010000
GOLD = 0x9E3779B9
STUBS = ["VarGet", "Random32", "CreateFacilityMon", "ZeroEnemyPartyMons", "GetDomeTrainerSelectedMons",
         "TrainerIdToDomeTournamentId"]


class Emu:
    def __init__(self, rom, D, S):
        self.D, self.S = D, S
        u = self.u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        u.mem_map(GBA, 0x2000000)
        u.mem_write(GBA, rom)
        u.mem_map(0x02000000, 0x40000)
        u.mem_map(0x03000000, 0x8000)
        u.mem_map(RET, 0x1000)
        u.mem_write(D["A_gSaveBlock2Ptr"], struct.pack("<I", SB2_AT))
        self.vars, self.rng, self.lg, self.calls, self.made = {}, [], [], [], []
        self.stubs = {}
        for n in STUBS:
            self.stubs[D["A_" + n] & ~1] = n
        for n, a in S.items():
            if n.startswith("orig_"):
                self.stubs[a] = n
        for a in self.stubs:
            u.hook_add(UC_HOOK_CODE, self.stub, begin=a, end=a)
        u.hook_add(UC_HOOK_CODE, self.lgcall, begin=S["lg_code"], end=S["lg_code"])
        self.low = 0x03007E00
        u.hook_add(UC_HOOK_MEM_WRITE, self.stackw, begin=0x03000000, end=0x03007E00)
        lgsz = U.LC.lg_size(KEY)
        self.lg_lo, self.lg_hi = S["lg_code"], S["lg_code"] + lgsz
        buf = D["LC_BASE"] + 48 + 44 * D["LC_N"]
        u.hook_add(UC_HOOK_MEM_READ, self.bufread, begin=buf, end=buf + 120)
        self.handlers = {}
        self.selected_bits = 7
        self.level = 50
        self.icount = None

    def r(self, reg):
        return self.u.reg_read(reg)

    def stackw(self, uc, access, addr, size, value, ud):
        self.low = min(self.low, addr)

    def bufread(self, uc, access, addr, size, value, ud):
        pc = self.r(UC_ARM_REG_PC)
        if self.lg and "snap" not in self.lg[-1] and not self.lg_lo <= pc < self.lg_hi:
            L = self.lg[-1]
            L["snap"] = bytes(uc.mem_read(L["out"], 40 * L["req"][3]))

    def lgcall(self, uc, addr, size, ud):
        self.lg.append({"req": bytes(uc.mem_read(self.r(UC_ARM_REG_R1), 36)), "out": self.r(UC_ARM_REG_R2)})

    def stub(self, uc, addr, size, ud):
        n = self.stubs[addr]
        if self.lg and "snap" not in self.lg[-1]:
            L = self.lg[-1]
            L["snap"] = bytes(uc.mem_read(L["out"], 40 * L["req"][3]))
        a = [self.r(x) for x in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)]
        ret = 0
        if n == "VarGet":
            ret = self.vars.get(a[0] & 0xFFFF, 0)
        elif n == "Random32":
            ret = random.getrandbits(32)
            self.rng.append(ret)
        elif n == "CreateFacilityMon":
            sp = self.r(UC_ARM_REG_SP)
            st = struct.unpack("<II", uc.mem_read(sp, 8))
            self.made.append({"fmon": a[0], "level": a[1] & 0xFFFF, "iv": a[2] & 0xFF, "otid": a[3], "flags": st[0],
                              "dst": st[1], "rec": bytes(uc.mem_read(a[0], 36))})
        elif n == "ZeroEnemyPartyMons":
            self.calls.append(n)
        elif n == "GetDomeTrainerSelectedMons":
            ret = self.selected_bits
            self.calls.append((n, a[0] & 0xFFFF))
        elif n == "TrainerIdToDomeTournamentId":
            ret = 9 if (a[0] & 0xFFFF) == self.D["TRAINER_FRONTIER_BRAIN"] else 0
            self.calls.append((n, a[0] & 0xFFFF))
        else:
            self.calls.append(n)
            h = self.handlers.get(n)
            if h:
                ret = h(self, a) or 0
        self.u.reg_write(UC_ARM_REG_R0, ret & 0xFFFFFFFF)
        self.u.reg_write(UC_ARM_REG_PC, self.r(UC_ARM_REG_LR) | 1)

    def call(self, fn, args=()):
        u = self.u
        u.reg_write(UC_ARM_REG_SP, 0x03007E00)
        for reg, v in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3), args):
            u.reg_write(reg, v & 0xFFFFFFFF)
        u.reg_write(UC_ARM_REG_LR, RET | 1)
        u.emu_start(fn | 1, RET, count=200_000_000)
        return self.r(UC_ARM_REG_R0)

    def rd(self, a, n):
        return bytes(self.u.mem_read(a, n))

    def wr(self, a, b):
        self.u.mem_write(a, bytes(b))

    def r16(self, a):
        return struct.unpack("<H", self.rd(a, 2))[0]

    def r32(self, a):
        return struct.unpack("<I", self.rd(a, 4))[0]

    def w16(self, a, v):
        self.wr(a, struct.pack("<H", v & 0xFFFF))

    def w32(self, a, v):
        self.wr(a, struct.pack("<I", v & 0xFFFFFFFF))


def run(seeds, out):
    plain, un, live, linfo, _, _ = PK.BUILD["x3"](KEY, {"REMATCH": "LIVE", "FACILITYHACKMONS": "LIVE"})
    rom = bytearray(plain)
    for s in live["FACILITYHACKMONS"]:
        rom[s["off"]:s["off"] + len(s["post"])] = s["post"]
    rom = bytes(rom)
    bdir = os.path.join(os.path.dirname(HERE), "x3", "build", KEY, "FACILITYHACKMONS")
    D = U.defs_of(os.path.join(bdir, "game.h"))
    S = U.nm(os.path.join(bdir, "block.elf"))
    table = U.LC.table_path(KEY)
    tmpl = rom[S["p2_tmpl"] - GBA:S["p2_tmpl"] - GBA + 36]
    LCB, N, BR, F0 = D["LC_BASE"], D["LC_N"], D["BRAIN_ID"], D["FAC_ID0"]
    E0, EV0 = LCB + 48, LCB + 48 + 36 * N
    SB = SB2_AT
    FM = S["fh_mons"]
    A = {k: D["A_" + k] for k in ("SetFacilityPtrsGetLevel",)}
    ENTRY = {"dome": 0x0806E9B0, "factory": 0x08072BE8, "facmonid": 0x0807219C, "sp": 0x0815A3A8, "mv": 0x0815A3E0,
             "nat": 0x0815A424, "evs": 0x0815A460, "brainmons": 0x0815AEB4, "select": 0x08077D64, "swap": 0x08077D80,
             "ptrs": A["SetFacilityPtrsGetLevel"]}
    FTM = D["A_gFacilityTrainerMons"]
    TB, TP = D["TRAINER_FRONTIER_BRAIN"], D["TRAINER_PLAYER"]
    res = {"cases": 0, "generator_calls": 0, "failures": [], "stack_bytes_max": 0, "instructions": {}}
    fails = res["failures"]

    def fail(case, msg):
        fails.append("%s: %s" % (case, msg))

    def host_entries(seed, id_, n):
        req = bytearray(36)
        req[0], req[1], req[2], req[3], req[4] = 1, 0xFF, 0xFF, n, 2
        struct.pack_into("<I", req, 8, (seed ^ (id_ * GOLD)) & 0xFFFFFFFF)
        h = U.host(table, [bytes(req)])[0]
        outs = []
        for i in range(n):
            if i >= h[0]:
                outs.append((rom[D["A_gBattleFrontierMons"] - GBA + 36 * (id_ + i):][:36], None))
                continue
            m = h[1 + 40 * i:41 + 40 * i]
            e = bytearray(tmpl)
            struct.pack_into("<I", e, 4, EV0 + 8 * (id_ + i))
            struct.pack_into("<I", e, 8, (m[25] & 31) * 0x2108421)
            e[12:20] = m[6:14]
            e[20:22] = m[0:2]
            e[22:24] = m[14:16]
            sp, slot = struct.unpack_from("<H", m, 0)[0], m[20]
            ab = 0
            if slot < 3 and sp < D["SI_COUNT"]:
                ab = struct.unpack_from("<H", rom, D["A_gSpeciesInfo"] - GBA + D["SI_STRIDE"] * sp + D["SI_ABIL"] + 2 * slot)[0]
            struct.pack_into("<H", e, 24, ab)
            e[28] = 0 if 218 in struct.unpack_from("<4H", m, 6) else 255
            e[29] = (e[29] & ~31) | (m[21] if m[21] < 25 else 0)
            outs.append((bytes(e), bytes([m[26]] * 6 + [0, 0])))
        return bytes(req), h, outs

    def check_gen(case, e, seed_of):
        """every generator call: request, output = livegen.c, cache entries = host conversion"""
        for L in e.lg:
            req = L["req"]
            n = req[3]
            if (req[0], req[1], req[2], req[4], req[6]) != (1, 0xFF, 0xFF, 2, 0):
                fail(case, "request %s" % req[:8].hex())
            x = struct.unpack_from("<I", req, 8)[0]
            ok_id = None
            for id_, sd in seed_of():
                if (sd ^ (id_ * GOLD)) & 0xFFFFFFFF == x:
                    ok_id = (id_, sd)
                    break
            if ok_id is None:
                fail(case, "request seed %08X is not challenge seed ^ id*0x9E3779B9 for any id" % x)
                continue
            r2, h, outs = host_entries(ok_id[1], ok_id[0], n)
            if "snap" in L and h[1:1 + 40 * h[0]] != L["snap"][:40 * h[0]]:
                fail(case, "blob output != livegen.c (id %d)" % ok_id[0])
            res["raw_output_compared"] = res.get("raw_output_compared", 0) + ("snap" in L)
            res["generator_calls"] += 1
            L["id"] = ok_id[0]
        return True

    def entry(e, id_):
        return e.rd(E0 + 36 * id_, 36), e.rd(EV0 + 8 * id_, 8)

    def check_entries(case, e, seed, ids, n):
        for id_ in ids:
            _, _, outs = host_entries(seed, id_, n)
            for k, (rec, ev) in enumerate(outs):
                got, gev = entry(e, id_ + k)
                if got != rec:
                    fail(case, "cache entry %d != host TrainerMon" % (id_ + k))
                if ev is not None and gev != ev:
                    fail(case, "cache EVs %d" % (id_ + k))

    def sb_dseed(e):
        return e.r16(SB + D["SB_DSEED0"]) | e.rd(SB + D["SB_DSEED2"], 1)[0] << 16 | e.rd(SB + D["SB_DSEED3"], 1)[0] << 24

    def sb_fseed(e):
        return e.rd(SB + D["SB_FSEED0"], 1)[0] | e.rd(SB + D["SB_FSEED1"], 1)[0] << 8 | e.rd(SB + D["SB_FSEED2"], 1)[0] << 16

    def tr(e, i):
        return e.r16(SB + D["SB_DOMETR"] + D["DT_STRIDE"] * i) & 0x3FF

    def mo(e, k):
        return e.r16(SB + D["SB_DOMEMONS"] + 2 * k)

    def setfac(e, fac, mode=0, lvl=0):
        e.vars[0x40CF] = fac
        e.vars[D["VAR_FRONTIER_BATTLE_MODE"]] = mode
        b = e.rd(SB + D["SB_LVLMODE"], 1)[0]
        e.wr(SB + D["SB_LVLMODE"], [(b & ~3) | lvl])

    def draw_fill(brain_slot=None, player_slot=0):
        """orig_CallBattleDomeFunction for the draw: the hack's own picks from the routed table (pool ids)"""
        def h(e, a):
            fn = e.r16(D["A_gSpecialVar_0x8004"])
            e.seen_ptr = e.r32(FTM)
            e.seen_draw = e.rd(LCB + 12, 1)[0]
            if fn not in (D["DOME_FN_TRAINERS"], D["DOME_FN_RESULTS"]):
                return 0
            e.wr(SB + D["SB_DOMELVL"], [1])
            for i in range(16):
                t = TP if i == player_slot else TB if i == brain_slot else 100 + i
                e.w16(SB + D["SB_DOMETR"] + D["DT_STRIDE"] * i, t | (random.getrandbits(6) << 10))
                for j in range(3):
                    e.w16(SB + D["SB_DOMEMONS"] + 2 * (3 * i + j),
                          (random.randrange(1, 800) if t not in (TP, TB) else 1 + j) if t != TB else 0)
            return 0
        return h

    def dome_seeds(e):
        s = sb_dseed(e)
        return [(i, s) for i in list(range(0, 48, 3)) + [BR]]

    def fac_seeds(e):
        s = sb_fseed(e)
        return [(i, s) for i in range(F0, N)]

    def new_emu(sd):
        random.seed(hash(("p2", sd)) & 0xFFFFFFFF)
        e = Emu(rom, D, S)
        e.handlers["orig_SetFacilityPtrsGetLevel"] = lambda em, a: (em.w32(FTM, FM), em.level)[1]
        return e

    def finish(e):
        res["cases"] += 1
        res["stack_bytes_max"] = max(res["stack_bytes_max"], 0x03007E00 - e.low)

    for sd in range(seeds):
        # ---------------------------------------------------------------- Dome draw (function 22) with Tucker
        case = "dome draw seed %d" % sd
        e = new_emu(sd)
        setfac(e, D["FAC_DOME"])
        bslot = sd % 2
        e.handlers["orig_CallBattleDomeFunction"] = draw_fill(brain_slot=bslot, player_slot=5 + sd % 10)
        e.w16(D["A_gSpecialVar_0x8004"], D["DOME_FN_TRAINERS"])
        try:
            e.call(ENTRY["dome"])
        except UcError as x:
            fail(case, repr(x))
            continue
        if e.seen_ptr != FM or e.seen_draw != 1:
            fail(case, "during the draw gFacilityTrainerMons=%08X draw=%d (want the routed table, armed)" % (e.seen_ptr, e.seen_draw))
        if e.r32(FTM) != E0:
            fail(case, "after the draw gFacilityTrainerMons is not the cache")
        if e.rd(LCB + 12, 1)[0]:
            fail(case, "draw flag left armed")
        ds = sb_dseed(e)
        if not ds or ds != e.rng[0]:
            fail(case, "Dome seed %08X is not the first Random32 (%s)" % (ds, e.rng[:1]))
        for i in range(16):
            t = tr(e, i)
            for j in range(3):
                want = 3 * i + j if t not in (TP, TB) else (1 + j if t == TP else 0)
                if mo(e, 3 * i + j) != want:
                    fail(case, "domeMonIds[%d][%d]=%d want %d" % (i, j, mo(e, 3 * i + j), want))
        check_gen(case, e, lambda: dome_seeds(e))
        regular = [3 * i for i in range(16) if tr(e, i) not in (TP, TB)]
        if sorted(L.get("id") for L in e.lg) != sorted(regular + [BR]):
            fail(case, "generator calls %s, want one 3-member call per regular trainer plus Tucker" % sorted(L.get("id") for L in e.lg))
        check_entries(case, e, ds, regular + [BR], 3)
        finish(e)
        used_ids = [x + k for x in regular + [BR] for k in range(3)]

        def used(em, ids=used_ids):
            return [entry(em, i) for i in ids]
        used_snap = used(e)
        # Tucker getters
        case = "Tucker getters seed %d" % sd
        n0 = len(e.lg)
        for i in range(3):
            rec, ev = entry(e, BR + i)
            if e.call(ENTRY["sp"], (i,)) != struct.unpack_from("<H", rec, 20)[0]:
                fail(case, "species %d" % i)
            for k in range(4):
                if e.call(ENTRY["mv"], (i, k)) != struct.unpack_from("<H", rec, 12 + 2 * k)[0]:
                    fail(case, "move %d/%d" % (i, k))
            if e.call(ENTRY["nat"], (i,)) != rec[29] & 31:
                fail(case, "nature %d" % i)
            for k in range(6):
                if e.call(ENTRY["evs"], (i, k)) != ev[k]:
                    fail(case, "ev %d/%d" % (i, k))
        if len(e.lg) != n0 or any(c.startswith("orig_GetFrontierBrain") for c in e.calls if isinstance(c, str)):
            fail(case, "getters regenerated or fell through to the hack")
        finish(e)
        # Tucker's battle party, every selection
        case = "Tucker party seed %d" % sd
        for bits in range(1, 8):
            e.made, e.calls, e.selected_bits = [], [], bits
            e.level = 50 + 205 * (bits & 1)
            e.call(ENTRY["brainmons"])
            want = [i for i in range(3) if bits >> i & 1]
            if "ZeroEnemyPartyMons" not in e.calls or ("TrainerIdToDomeTournamentId", TB) not in e.calls:
                fail(case, "bits %d: calls %s" % (bits, e.calls))
            if [m["fmon"] for m in e.made] != [E0 + 36 * (BR + i) for i in want]:
                fail(case, "bits %d: sets %s" % (bits, [hex(m["fmon"]) for m in e.made]))
            for k, m in enumerate(e.made):
                if (m["level"], m["iv"], m["otid"], m["flags"], m["dst"]) != (e.level, 31, D["BRAIN_OTID"], 0,
                                                                                 D["A_gEnemyParty"] + D["PKSIZE"] * k):
                    fail(case, "bits %d slot %d: %s" % (bits, k, {x: m[x] for x in ("level", "iv", "otid", "flags", "dst")}))
            if "orig_CreateFrontierBrainPokemon" in e.calls:
                fail(case, "fell through to the hack's Tucker")
        finish(e)
        # reset: zeros and garbage, rebuilt through dispatcher / pointer setter / getter
        for how in ("zeros", "garbage"):
            for via in ("dispatcher", "ptrs", "getter"):
                case = "dome reset %s via %s seed %d" % (how, via, sd)
                e.wr(LCB, bytes(D["LC_SIZE"]) if how == "zeros" else bytes(random.getrandbits(8) for _ in range(D["LC_SIZE"])))
                e.lg, e.rng, e.calls = [], [], []
                e.handlers["orig_CallBattleDomeFunction"] = draw_fill()
                e.w16(D["A_gSpecialVar_0x8004"], 7)
                if via == "dispatcher":
                    e.call(ENTRY["dome"])
                elif via == "ptrs":
                    e.call(ENTRY["ptrs"])
                    if e.r32(FTM) != E0:
                        fail(case, "pointer setter did not give the cache")
                else:
                    e.call(ENTRY["sp"], (0,))
                if sb_dseed(e) != ds or e.rng:
                    fail(case, "seed changed or new random numbers")
                check_gen(case, e, lambda: dome_seeds(e))
                if len(e.lg) != len(regular) + 1:
                    fail(case, "%d generator calls, want %d" % (len(e.lg), len(regular) + 1))
                check_entries(case, e, ds, regular + [BR], 3)
                if used(e) != used_snap:
                    fail(case, "rebuilt Dome entries differ from the drawn ones")
                finish(e)
        case = "dome valid cache not regenerated seed %d" % sd
        e.lg = []
        e.call(ENTRY["dome"])
        e.call(ENTRY["ptrs"])
        if e.lg:
            fail(case, "%d generator calls on a valid cache" % len(e.lg))
        finish(e)
        # old save (pool ids, seed 0): adopted once
        case = "dome adoption seed %d" % sd
        e2 = new_emu(sd + 1000)
        setfac(e2, D["FAC_DOME"])
        e2.wr(SB + D["SB_DOMELVL"], [1])
        for i in range(16):
            t = TP if i == 3 else 100 + i
            e2.w16(SB + D["SB_DOMETR"] + D["DT_STRIDE"] * i, t)
            for j in range(3):
                e2.w16(SB + D["SB_DOMEMONS"] + 2 * (3 * i + j), 300 + 3 * i + j if t != TP else 7)
        e2.w16(D["A_gSpecialVar_0x8004"], 7)
        e2.call(ENTRY["dome"])
        if not sb_dseed(e2) or any(mo(e2, 3 * i + j) != (3 * i + j if i != 3 else 7) for i in range(16) for j in range(3)):
            fail(case, "old tourney not renumbered / reseeded")
        check_gen(case, e2, lambda: dome_seeds(e2))
        check_entries(case, e2, sb_dseed(e2), [3 * i for i in range(16) if i != 3], 3)
        finish(e2)
        # InitRandomTourneyTreeResults (function 21): draws -> new seed and ids; returns early -> nothing changes
        case = "dome results tree seed %d" % sd
        e3 = new_emu(sd + 2000)
        setfac(e3, D["FAC_DOME"])
        e3.handlers["orig_CallBattleDomeFunction"] = draw_fill(brain_slot=None, player_slot=99)
        e3.w16(D["A_gSpecialVar_0x8004"], D["DOME_FN_RESULTS"])
        e3.call(ENTRY["dome"])
        s3 = sb_dseed(e3)
        if not s3 or any(mo(e3, k) != k for k in range(48)):
            fail(case, "results tree not renumbered")
        check_gen(case, e3, lambda: dome_seeds(e3))
        check_entries(case, e3, s3, list(range(0, 48, 3)), 3)
        finish(e3)
        case = "dome results tree returns early seed %d" % sd
        before = e3.rd(SB, 0x1000)
        e3.lg, e3.rng = [], []
        e3.handlers["orig_CallBattleDomeFunction"] = lambda em, a: 0
        e3.call(ENTRY["dome"])
        if e3.rd(SB, 0x1000) != before or e3.lg:
            fail(case, "save bytes changed or sets regenerated when the draw returned early")
        finish(e3)
        # negatives: another facility, multis
        case = "dome negatives seed %d" % sd
        e4 = new_emu(sd + 3000)
        setfac(e4, 0)
        e4.calls = []
        e4.call(ENTRY["sp"], (1,))
        e4.call(ENTRY["brainmons"])
        e4.call(ENTRY["ptrs"])
        if "orig_GetFrontierBrainMonSpecies" not in e4.calls or "orig_CreateFrontierBrainPokemon" not in e4.calls:
            fail(case, "Tower: getters/party did not reach the hack")
        if e4.r32(FTM) != FM:
            fail(case, "Tower: pointer setter changed the routed table")
        setfac(e4, D["FAC_DOME"], mode=2)
        e4.call(ENTRY["ptrs"])
        if e4.r32(FTM) != D["A_gBattleFrontierMons"]:
            fail(case, "multis: the hack's own table was not given back")
        if e4.lg:
            fail(case, "generator called on a negative path")
        finish(e4)

        # ---------------------------------------------------------------- Factory
        case = "factory challenge seed %d" % sd
        f = new_emu(sd + 4000)
        setfac(f, D["FAC_FACTORY"], lvl=1)
        f.w16(D["A_gSpecialVar_0x8004"], D["FACTORY_FN_GENERATE"])
        f.call(ENTRY["factory"])
        fs = sb_fseed(f)
        if not fs or fs != f.rng[0] & 0xFFFFFF or f.rd(SB + D["SB_FCOUNT"], 1)[0] != 0:
            fail(case, "GENERATE_RENTAL_MONS: seed %06X counter %d" % (fs, f.rd(SB + D["SB_FCOUNT"], 1)[0]))
        ids = []
        for k in range(70):
            ids.append(f.call(ENTRY["facmonid"], (1, k % 8, k & 1)))
        if ids != [F0 + (k & 63) for k in range(70)]:
            fail(case, "ids %s" % ids[:8])
        if f.r32(FTM) != E0 or "orig_GetFactoryMonId" in f.calls:
            fail(case, "pointer / fell through")
        check_gen(case, f, lambda: fac_seeds(f))
        if len(f.lg) != 64:
            fail(case, "%d generator calls, want 64 (no regeneration past the wrap)" % len(f.lg))
        check_entries(case, f, fs, list(range(F0, N)), 1)
        for k in range(6):
            f.w16(SB + D["RENTAL_OFS"] + D["RENTAL_SIZE"] * k, ids[10 + 3 * k])
        dome_keep = f.rd(E0, 36 * F0)
        finish(f)
        for how in ("zeros", "garbage"):
            for via in ("select", "swap", "factory", "ptrs"):
                case = "factory reset %s via %s seed %d" % (how, via, sd)
                f.wr(LCB, bytes(D["LC_SIZE"]) if how == "zeros" else bytes(random.getrandbits(8) for _ in range(D["LC_SIZE"])))
                f.lg, f.rng, f.calls = [], [], []
                f.w16(D["A_gSpecialVar_0x8004"], 5)
                f.call(ENTRY[via])
                if sb_fseed(f) != fs or f.rng:
                    fail(case, "seed changed")
                check_gen(case, f, lambda: fac_seeds(f))
                rid = sorted({ids[10 + 3 * k] for k in range(6)})
                if sorted(L.get("id") for L in f.lg) != rid:
                    fail(case, "rebuilt %s, want the six rentals %s" % (sorted(L.get("id") for L in f.lg), rid))
                check_entries(case, f, fs, rid, 1)
                if via in ("select", "swap") and ("orig_DoBattleFactory%sScreen" % ("Select" if via == "select" else "Swap")) not in f.calls:
                    fail(case, "screen not entered")
                finish(f)
        case = "factory adoption seed %d" % sd
        g = new_emu(sd + 5000)
        setfac(g, D["FAC_FACTORY"])
        for k in range(6):
            g.w16(SB + D["RENTAL_OFS"] + D["RENTAL_SIZE"] * k, 400 + k)
        g.w16(D["A_gSpecialVar_0x8004"], 5)
        g.call(ENTRY["factory"])
        if not sb_fseed(g) or [g.r16(SB + D["RENTAL_OFS"] + D["RENTAL_SIZE"] * k) for k in range(6)] != list(range(F0, F0 + 6)) \
                or g.rd(SB + D["SB_FCOUNT"], 1)[0] != 6:
            fail(case, "old rentals not adopted")
        check_gen(case, g, lambda: fac_seeds(g))
        check_entries(case, g, sb_fseed(g), list(range(F0, F0 + 6)), 1)
        finish(g)
        case = "factory: Dome entries survive seed %d" % sd
        e.lg = []
        e.handlers["orig_CallBattleDomeFunction"] = lambda em, a: 0
        setfac(e, D["FAC_FACTORY"])
        e.w16(D["A_gSpecialVar_0x8004"], D["FACTORY_FN_GENERATE"])
        e.call(ENTRY["factory"])
        for _ in range(5):
            e.call(ENTRY["facmonid"], (0, 0, 0))
        setfac(e, D["FAC_DOME"])
        n1 = len(e.lg)
        e.w16(D["A_gSpecialVar_0x8004"], 7)
        e.call(ENTRY["dome"])
        if len(e.lg) != n1 or used(e) != used_snap:
            fail(case, "Factory picks disturbed the Dome entries")
        finish(e)
        del dome_keep
        case = "factory tent seed %d" % sd
        t = new_emu(sd + 6000)
        setfac(t, D["FAC_FACTORY"], lvl=D["LVL_TENT"])
        t.handlers["orig_GetFactoryMonId"] = lambda em, a: 77
        t.w16(D["A_gSpecialVar_0x8004"], D["FACTORY_FN_GENERATE"])
        t.call(ENTRY["factory"])
        r = t.call(ENTRY["facmonid"], (2, 0, 0))
        t.call(ENTRY["ptrs"])
        if r != 77 or sb_fseed(t) or t.lg or t.r32(FTM) != FM:
            fail(case, "the Slateport tent is not left to the hack (id %d seed %06X calls %d)" % (r, sb_fseed(t), len(t.lg)))
        finish(t)

    # instruction counts (one 3-member call; a full Dome rebuild)
    e = new_emu(99)
    setfac(e, D["FAC_DOME"])
    e.handlers["orig_CallBattleDomeFunction"] = draw_fill(brain_slot=0, player_slot=7)
    e.w16(D["A_gSpecialVar_0x8004"], D["DOME_FN_TRAINERS"])
    e.call(ENTRY["dome"])
    cnt = [0]
    e.u.hook_add(UC_HOOK_CODE, lambda uc, a, s, d: cnt.__setitem__(0, cnt[0] + 1), begin=0x08000000, end=0x0A000000)
    e.wr(LCB, bytes(D["LC_SIZE"]))
    e.lg = []
    e.w16(D["A_gSpecialVar_0x8004"], 7)
    e.call(ENTRY["dome"])
    res["instructions"]["dome_rebuild"] = cnt[0]
    res["instructions"]["dome_rebuild_calls"] = len(e.lg)
    res["instructions"]["per_3_member_call"] = cnt[0] // max(1, len(e.lg))
    if res.get("raw_output_compared", 0) != res["generator_calls"]:
        fails.append("only %s of %d generator outputs were compared raw" % (res.get("raw_output_compared"), res["generator_calls"]))
    res["pass"] = not fails and res["generator_calls"] > 0
    res["n_failures"] = len(fails)
    res["failures"] = fails[:80]
    json.dump(res, open(out, "w"), indent=1)
    print("UC_P2 %s: %d cases, %d generator calls, %d failures, stack %d B, dome rebuild %d instructions (%d calls)" % (
        "PASS" if res["pass"] else "FAIL", res["cases"], res["generator_calls"], len(fails), res["stack_bytes_max"],
        res["instructions"]["dome_rebuild"], res["instructions"]["dome_rebuild_calls"]))
    for x in fails[:20]:
        print("  FAIL", x)
    return res["pass"]


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=8)
    ap.add_argument("out")
    a = ap.parse_args(argv)
    return 0 if run(a.seeds, a.out) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
