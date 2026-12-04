#!/usr/bin/env python3
"""UNTESTED DRAFT (2026-12-02, lane P2: lane K3's uc_live.py, run on the P2 x3 build; the Dome/Factory cases are in
uc_p2.py). Lane K3's text follows. UNTESTED DRAFT (2026-12-02, lane K3). Host-side unicorn check of the LIVE add-ons (no game run): the hack ROM with
one LIVE add-on applied is mapped; the block's hook function is called the way the game calls it; every game function
it calls (CreateMon*, SetMonData, GetMonData, SetMonMoveSlot, CalculateMonStats, ZeroEnemyPartyMons, Random/Random32,
VarGet/VarSet, CB2_InitBattle, the orig_* trampolines) is a Python stub; the livegen blob and the hack's table run as
Thumb code from the ROM. For every generator call it checks that the blob's output in RAM equals livegen.c (host build,
tools/lgreq) for the same request bytes, that the request is what the block should ask (mode, theme = the leader's
type id, size, item clause, no exclusions, seed = the game's random numbers), and that every built slot got the
member's species, level, moves, item, nature, ability slot, EVs and friendship. Negative paths: other trainers and
battle types leave the party alone.
usage: <python with unicorn> uc_live.py --family fr|em|x3 [--seeds N] OUT.json [hack...]"""
import argparse
import json
import os
import random
import struct
import subprocess
import sys

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UcError
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP,
                               UC_ARM_REG_LR, UC_ARM_REG_PC)

HERE = os.path.dirname(os.path.abspath(__file__))
LIVE = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(os.path.dirname(LIVE), "gen3-hacks-live-l2", "tools"))
import livecommon as LC  # noqa: E402
import pkg_live as PK  # noqa: E402

GBA = 0x08000000
RET = 0x0F000000
LGREQ = os.path.join(os.path.dirname(LIVE), "gen3-hacks-live-l2", "build", "host", "lgreq")


def defs_of(path):
    d = {}
    for line in open(path):
        p = line.split()
        if len(p) >= 3 and p[0] == "#define":
            v = p[2].rstrip("u")
            try:
                d[p[1]] = int(v, 0)
            except ValueError:
                d[p[1]] = p[2]
    return d


def nm(elf):
    out = {}
    for line in subprocess.run(["arm-none-eabi-nm", elf], capture_output=True, text=True).stdout.splitlines():
        p = line.split()
        if len(p) == 3:
            out[p[2]] = int(p[0], 16) & ~1
    return out


def host(table, reqs):
    p = subprocess.run([LGREQ, table], input="".join(r.hex() + "\n" for r in reqs).encode(), capture_output=True)
    o = p.stdout
    return [o[i * 241:(i + 1) * 241] for i in range(len(reqs))]


class Emu:
    def __init__(self, rom, D, S, fam, pksize, maxlvl):
        self.D, self.S, self.fam, self.pk, self.maxlvl = D, S, fam, pksize, maxlvl
        u = self.u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        u.mem_map(GBA, 0x2000000)
        u.mem_write(GBA, rom)
        u.mem_map(0x02000000, 0x40000)
        u.mem_map(0x03000000, 0x8000)
        u.mem_map(RET, 0x1000)
        self.mons, self.vars, self.calls, self.rng, self.lg = {}, {}, [], [], []
        self.stubs = {}
        names = ["CreateMonWithNature", "CreateMon", "SetMonData", "GetMonData", "SetMonMoveSlot", "CalculateMonStats",
                 "ZeroEnemyPartyMons", "Random", "Random32", "VarGet", "VarSet", "CB2_InitBattle", "FlagGet"]
        for n in names:
            a = D.get("A_" + n)
            if isinstance(a, int):
                self.stubs[a & ~1] = n
        for n, a in S.items():
            if n.startswith("orig_"):
                self.stubs[a] = n
        for a in self.stubs:
            u.hook_add(UC_HOOK_CODE, self.stub, begin=a, end=a)
        u.hook_add(UC_HOOK_CODE, self.lgcall, begin=S["lg_code"], end=S["lg_code"])
        self.low = 0x03007E00
        u.hook_add(UC_HOOK_MEM_WRITE, self.stackw, begin=0x03000000, end=0x03007E00)
        self.enemy = D["A_gEnemyParty"]
        self.md = {k[3:] if k.startswith("MD_") else k: v for k, v in D.items() if k.startswith("MD_")}
        if fam == "fr":
            self.md = {"SPECIES": 11, "HELD_ITEM": 12, "EXP": 25, "HP_EV": 26, "FRIENDSHIP": 32, "ABILITY_NUM": 46,
                       "LEVEL": 56}
        self.orig_ret = 0
        self.orig_fill = None

    def r(self, reg):
        return self.u.reg_read(reg)

    def stackarg(self, i):
        return struct.unpack("<I", self.u.mem_read(self.r(UC_ARM_REG_SP) + 4 * i, 4))[0]

    def mon(self, a):
        return self.mons.setdefault(a, {})

    def stackw(self, uc, access, addr, size, value, ud):
        if addr < self.low:
            self.low = addr

    def lgcall(self, uc, addr, size, ud):
        req = bytes(uc.mem_read(self.r(UC_ARM_REG_R1), 36))
        self.lg.append({"req": req, "out": self.r(UC_ARM_REG_R2), "table": self.r(UC_ARM_REG_R0),
                        "rng": self.r(UC_ARM_REG_R3), "rng_idx": len(self.rng)})

    def stub(self, uc, addr, size, ud):
        n = self.stubs[addr]
        if self.lg and "snap" not in self.lg[-1]:
            # the first game call after the blob returned: its output as the blob left it (stubs write RAM later)
            L = self.lg[-1]
            L["snap"] = bytes(uc.mem_read(L["out"], 40 * L["req"][3]))
        a0, a1, a2, a3 = (self.r(x) for x in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3))
        ret = 0
        md = self.md
        if n == "CreateMonWithNature":
            self.mons[a0] = {"species": a1 & 0xFFFF, "level": min(a2 & 0xFF, self.maxlvl), "iv": a3 & 0xFF,
                             "nature": self.stackarg(0) & 0xFF}
        elif n == "CreateMon":
            if self.fam == "x3" and self.D.get("ENG_E115"):
                pers = a3
            else:
                pers = self.stackarg(1)
            lv = min(a2 & 0xFF, self.maxlvl)
            self.mons[a0] = {"species": a1 & 0xFFFF, "level": lv, "nature": pers % 25, "pers": pers}
            if "LVOFF" in self.D:
                uc.mem_write(a0 + self.D["LVOFF"], bytes([0]))
        elif n == "CalculateMonStats":
            m = self.mons.get(a0)
            if m and "LVOFF" in self.D:
                uc.mem_write(a0 + self.D["LVOFF"], bytes([m.get("level", 0)]))
        elif n == "SetMonData":
            v = struct.unpack("<I", uc.mem_read(a2, 4))[0]
            self.mon(a0).setdefault("data", {})[a1] = v
        elif n == "GetMonData":
            m = self.mons.get(a0, {})
            if a1 == md["SPECIES"]:
                ret = m.get("species", 0)
            elif a1 == md["LEVEL"]:
                ret = m.get("level", 0)
            elif a1 == md["HELD_ITEM"]:
                ret = m.get("data", {}).get(a1, 0)
            else:
                ret = m.get("data", {}).get(a1, 0)
        elif n == "SetMonMoveSlot":
            self.mon(a0).setdefault("moves", {})[a2 & 0xFF] = a1 & 0xFFFF
        elif n == "ZeroEnemyPartyMons":
            for i in range(6):
                self.mons.pop(self.enemy + self.pk * i, None)
            self.calls.append("ZeroEnemyPartyMons")
        elif n == "Random":
            ret = random.getrandbits(16)
            self.rng.append(("16", ret))
        elif n == "Random32":
            ret = random.getrandbits(32)
            self.rng.append(("32", ret))
        elif n == "VarGet":
            ret = self.vars.get(a0 & 0xFFFF, 0)
        elif n == "VarSet":
            self.vars[a0 & 0xFFFF] = a1 & 0xFFFF
            ret = 1
        elif n == "CB2_InitBattle":
            self.calls.append("CB2_InitBattle")
        elif n == "FlagGet":
            ret = 0
        elif n.startswith("orig_"):
            self.calls.append(n)
            ret = self.orig_ret
            if self.orig_fill:
                self.orig_fill(self)
        self.u.reg_write(UC_ARM_REG_R0, ret & 0xFFFFFFFF)
        self.u.reg_write(UC_ARM_REG_PC, self.r(UC_ARM_REG_LR) | 1)

    def call(self, fn, args=(), stack=()):
        u = self.u
        sp = 0x03007E00 - 4 * len(stack)
        for i, v in enumerate(stack):
            u.mem_write(sp + 4 * i, struct.pack("<I", v & 0xFFFFFFFF))
        u.reg_write(UC_ARM_REG_SP, sp)
        for reg, v in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3), args):
            u.reg_write(reg, v & 0xFFFFFFFF)
        u.reg_write(UC_ARM_REG_LR, RET | 1)
        self.min_sp = sp
        u.emu_start(fn | 1, RET, count=30_000_000)
        return self.r(UC_ARM_REG_R0)


def member_check(e, slot_addr, m, level, fam, slots):
    """the built slot against one 40-byte generator member"""
    sp, it = struct.unpack_from("<HH", m, 0)[0], struct.unpack_from("<H", m, 14)[0]
    moves = list(struct.unpack_from("<4H", m, 6))
    st = e.mons.get(slot_addr, {})
    md = e.md
    data = st.get("data", {})
    errs = []
    if st.get("species") != sp:
        errs.append("species %s != %d" % (st.get("species"), sp))
    if st.get("level") != level:
        errs.append("level %s != %d" % (st.get("level"), level))
    if [st.get("moves", {}).get(k, 0) for k in range(4)] != moves:
        errs.append("moves")
    if data.get(md["HELD_ITEM"]) != it:
        errs.append("item %s != %d" % (data.get(md["HELD_ITEM"]), it))
    nat = m[21] if m[21] < 25 else 0
    if st.get("nature") != nat:
        errs.append("nature %s != %d" % (st.get("nature"), nat))
    if "HIDDEN_NATURE" in md and data.get(md["HIDDEN_NATURE"]) != nat:
        errs.append("hidden nature")
    ab = m[20] if m[20] < slots else 0
    if data.get(md["ABILITY_NUM"]) != ab:
        errs.append("ability slot %s != %d" % (data.get(md["ABILITY_NUM"]), ab))
    for k in range(6):
        if data.get(md["HP_EV"] + k) != m[26]:
            errs.append("ev%d" % k)
            break
    fr = 0 if 218 in moves else 255
    if data.get(md["FRIENDSHIP"]) != fr:
        errs.append("friendship")
    return errs


def run_family(fam, hacks, seeds, out):
    res = {"family": fam, "cases": 0, "calls": 0, "failures": [], "hacks": {}}
    sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-r8b/tools")
    for key in hacks:
        plain, un, live, linfo, _, mod = PK.BUILD[fam](key, {"REMATCH": "LIVE", "FACILITYHACKMONS": "LIVE"})
        bdir = {"fr": os.path.join(LIVE, "fr", "build"), "em": os.path.join(LIVE, "em", "build"),
                "x3": os.path.join(LIVE, "x3", "build")}[fam]
        table = LC.table_path(key)
        hres = {}
        for blk in [b for b in LC.LIVE_BLOCKS if b in live]:
            rom = bytearray(plain)
            for s in live[blk]:
                rom[s["off"]:s["off"] + len(s["post"])] = s["post"]
            D = defs_of(os.path.join(bdir, key, blk, "game.h"))
            S = nm(os.path.join(bdir, key, blk, "block.elf"))
            pk = D.get("PKSIZE", 100)
            slots = 2 if fam == "fr" else 3
            n_case = n_call = 0
            fails = []
            deepest = [0]

            def run_case(name, setup, entry, expect_gen, check):
                nonlocal n_case, n_call
                for maxlvl in (100, 255):
                    for sd in range(seeds):
                        random.seed(hash((key, blk, name, maxlvl, sd)) & 0xFFFFFFFF)
                        e = Emu(bytes(rom), D, S, fam, pk, maxlvl)
                        ctx = setup(e, sd)
                        try:
                            entry(e, ctx)
                        except UcError as x:
                            fails.append("%s %s: %s" % (blk, name, x))
                            continue
                        n_case += 1
                        deepest[0] = max(deepest[0], 0x03007E00 - e.low)
                        if not expect_gen:
                            if e.lg:
                                fails.append("%s %s: generator called on a negative path" % (blk, name))
                            check(e, ctx, None)
                            continue
                        if len(e.lg) != 1:
                            fails.append("%s %s: %d generator calls" % (blk, name, len(e.lg)))
                            continue
                        n_call += 1
                        L = e.lg[0]
                        h = host(table, [L["req"]])[0]
                        got = L.get("snap") or bytes(e.u.mem_read(L["out"], 40 * L["req"][3]))
                        if h[0] != L["req"][3] or h[1:1 + 40 * h[0]] != got:
                            fails.append("%s %s seed %d: blob output != livegen.c" % (blk, name, sd))
                            continue
                        if L["table"] != S["lg_table"] or L["rng"] != 0:
                            fails.append("%s %s: table/rng argument" % (blk, name))
                        seed = struct.unpack_from("<I", L["req"], 8)[0]
                        ri = L["rng_idx"]
                        rv = e.rng[ri - 2:ri] if ri >= 2 and e.rng[ri - 1][0] == "16" else e.rng[ri - 1:ri]
                        want = (rv[0][1] << 16 | rv[1][1]) if len(rv) == 2 and rv[0][0] == "16" else rv[0][1] if rv else None
                        if seed != want:
                            fails.append("%s %s: seed %08X is not the game's random numbers" % (blk, name, seed))
                        if L["req"][6] or L["req"][7] or L["req"][2] != 0xFF:
                            fails.append("%s %s: exclusions/partner" % (blk, name))
                        check(e, ctx, h)

            if blk == "REMATCH":
                leaders = [l for l in linfo[blk]["leaders"]]
                theme = [l.get("theme_type_id", 0xFF) for l in leaders]
                ladder = linfo[blk]["ladder"] + [linfo[blk]["after"]]
                for li, ld in enumerate(leaders):
                    for cnt in (0, 2, 6):
                        def setup(e, sd, li=li, cnt=cnt):
                            return rm_setup(e, fam, D, S, li, cnt, key)

                        def entry(e, ctx):
                            rm_entry(e, fam, D, S, ctx)

                        def check(e, ctx, h, li=li, cnt=cnt):
                            req = e.lg[0]["req"]
                            if req[0] != 0 or req[1] != theme[li] or req[3] != 6 or req[4] != 0:
                                fails.append("REMATCH %s: request %s" % (ld["name"], req[:6].hex()))
                            lvl = ladder[min(cnt, 6)]
                            lvl = min(lvl, e.maxlvl) if fam != "fr" else (100 if lvl > 100 and not ctx["l255"] else lvl)
                            if fam != "fr" and lvl > 100 and e.maxlvl <= 100:
                                lvl = 100
                            for i in range(h[0]):
                                er = member_check(e, e.enemy + pk * i, h[1 + 40 * i:41 + 40 * i], lvl, fam, slots)
                                if er:
                                    fails.append("REMATCH %s slot %d: %s" % (ld["name"], i, ", ".join(er)))
                        run_case("leader %s count %d" % (ld["name"], cnt), setup, entry, True, check)
                # negative: armed for one leader, another trainer battle
                def setup_n(e, sd):
                    ctx = rm_setup(e, fam, D, S, 0, 0, key)
                    ctx["other"] = True
                    return ctx

                def check_n(e, ctx, h):
                    if any(m.get("data") for m in e.mons.values()):
                        fails.append("REMATCH negative: the party was rebuilt")
                run_case("another trainer", setup_n, lambda e, ctx: rm_entry(e, fam, D, S, ctx), False, check_n)
            else:
                for case in fh_cases(fam, D, linfo[blk]):
                    def setup(e, sd, case=case):
                        return fh_setup(e, fam, D, S, case, sd)

                    def check(e, ctx, h, case=case):
                        if case["gen"]:
                            req = e.lg[0]["req"]
                            want = (0, 0xFF, ctx["n"], 0) if case.get("tt") else (1, 0xFF, ctx["n"], 2)
                            if (req[0], req[1], req[3], req[4]) != want:
                                fails.append("FH %s: request %s" % (case["name"], req[:6].hex()))
                            k = 0
                            for i in range(6):
                                if ctx["lv"][i]:
                                    er = member_check(e, e.enemy + pk * i, h[1 + 40 * k:41 + 40 * k],
                                                      min(ctx["lv"][i], e.maxlvl), fam, slots)
                                    k += 1
                                    if er:
                                        fails.append("FH %s slot %d: %s" % (case["name"], i, ", ".join(er)))
                        else:
                            if any(m.get("data") for m in e.mons.values()):
                                fails.append("FH %s: the party was rebuilt on a negative path" % case["name"])
                        if case.get("cb2") and e.calls.count("CB2_InitBattle") != 1:
                            fails.append("FH %s: CB2_InitBattle called %d times" % (case["name"], e.calls.count("CB2_InitBattle")))
                    run_case(case["name"], setup, lambda e, ctx: fh_entry(e, fam, D, S, ctx), case["gen"], check)
            hres[blk] = {"cases": n_case, "generator_calls": n_call, "failures": fails[:50], "n_failures": len(fails),
                         "stack_bytes_max": deepest[0]}
            res["cases"] += n_case
            res["calls"] += n_call
            res["failures"] += ["%s %s" % (key, f) for f in fails]
            print("%-16s %-17s cases %5d calls %5d failures %d  stack %d B" % (key, blk, n_case, n_call, len(fails),
                                                                             deepest[0]), flush=True)
        res["hacks"][key] = hres
    res["pass"] = not res["failures"] and res["calls"] > 0
    json.dump(res, open(out, "w"), indent=1)
    print("UNICORN %s %s: %d cases, %d generator calls, %d failures" % (
        fam, "PASS" if res["pass"] else "FAIL", res["cases"], res["calls"], len(res["failures"])))
    return res["pass"]


# ------------------------------------------------------------------ REMATCH entry per family
def rm_setup(e, fam, D, S, li, cnt, key):
    ctx = {"li": li, "cnt": cnt, "l255": e.maxlvl > 100}
    rd = lambda a, n: bytes(e.u.mem_read(a, n))
    if fam == "fr":
        slot = rd(S["rm_slot"] + 2 * li, 2)
        cvar = struct.unpack("<H", rd(S["rm_cvars"] + 2 * slot[0], 2))[0]
        e.vars[cvar] = (cnt & 7) << slot[1]
        e.vars[D["RM_VCTL"]] = ((li + 1) & 0x1F) | 0x20
        e.u.mem_write(D["A_gBattleTypeFlags"], struct.pack("<I", 0x8))
        if ctx["l255"]:
            e.u.mem_write(D["L255_SITE"] - GBA + GBA, bytes([D["L255_POST"]]))
    else:
        slot = rd(S["rm_slot"] + 2 * li, 2)
        if fam == "em":
            cvar = D["RM_VAR0"] + slot[0]
            act = D["RM_VAR0"] + D["RM_NCV"]
        else:
            cvar = struct.unpack("<H", rd(S["rm_vars"] + 2 * slot[0], 2))[0]
            act = D["RM_VACT"]
        e.vars[cvar] = (cnt & 7) << slot[1]
        e.vars[act] = li + 1
        ctx["tid"] = struct.unpack("<H", rd(S["rm_ids"] + 2 * D["RM_IDS"] * li, 2))[0]
    return ctx


def rm_entry(e, fam, D, S, ctx):
    if fam == "fr":
        if ctx.get("other"):
            e.u.mem_write(D["A_gBattleTypeFlags"], struct.pack("<I", 0x8 | 0x40))     # a multi battle
        e.call(S["rm_post_party"])
        return
    tid = 0xFFFE if ctx.get("other") else ctx["tid"]
    e.orig_ret = 3
    if fam == "x3" and D.get("ENG_E115"):
        e.u.mem_write(D["A_gTrainerBattleParameter"] + 2, struct.pack("<H", tid))
        e.call(S["rm_PartyBuilder"], (e.enemy, 0x08001000, 1, 8), stack=(0, 0))
    elif fam == "x3":
        e.call(S["rm_PartyBuilder"], (e.enemy, tid, 1))
    else:
        e.call(S["rm_CreateNPCTrainerParty"], (e.enemy, tid, 1))


# ------------------------------------------------------------------ FACILITYHACKMONS per family
BT = {"TOWER": 1 << 8, "PALACE": 1 << 17, "ARENA": 1 << 18, "PIKE": 1 << 20, "PYRAMID": 1 << 21, "DOME": 1 << 16,
      "FACTORY": 1 << 19, "LINK": 1 << 1, "MULTI": 1 << 6, "TRAINER": 1 << 3, "DOUBLE": 1}


def fh_cases(fam, D, info):
    cs = []
    if fam == "fr":
        if "FAC_TT" in str(info.get("facility", "")) or info.get("facility") == "Trainer Tower":
            for n in (1, 2):
                cs.append({"name": "Trainer Tower %d opponent(s)" % n, "tt": True, "n": n, "gen": True})
        else:
            for n in (1, 3, 6):
                cs.append({"name": "CFRU frontier %d" % n, "flags": 0x100 | 0x8, "n": n, "gen": True})
            cs.append({"name": "CFRU frontier, link", "flags": 0x100 | 0x8 | 0x2, "n": 3, "gen": False})
            cs.append({"name": "not a frontier battle", "flags": 0x8, "n": 3, "gen": False})
        return cs
    for fac in ("TOWER", "PALACE", "ARENA", "PIKE", "PYRAMID"):
        for n, dbl in ((3, 0), (4, BT["DOUBLE"]), (1, 0)):
            if fac in ("PIKE", "PYRAMID") and n == 4:
                continue
            cs.append({"name": "%s %d" % (fac, n), "flags": BT[fac] | dbl | (BT["TRAINER"] if n > 1 else 0), "n": n,
                       "gen": True, "pool": True, "cb2": True})
    cs.append({"name": "TOWER, pool not active (tent)", "flags": BT["TOWER"], "n": 3, "gen": False, "pool": False, "cb2": True})
    cs.append({"name": "PYRAMID wild, pool pointer not set", "flags": BT["PYRAMID"], "n": 1, "gen": True, "pool": False, "cb2": True})
    for neg in ("DOME", "FACTORY", "LINK", "MULTI"):
        cs.append({"name": "TOWER + %s" % neg, "flags": BT["TOWER"] | BT[neg], "n": 3, "gen": False, "pool": True, "cb2": True})
    cs.append({"name": "TOWER multi mode var", "flags": BT["TOWER"], "n": 3, "gen": False, "pool": True, "cb2": True,
               "mode": 2})
    cs.append({"name": "wild battle", "flags": 0, "n": 1, "gen": False, "pool": True, "cb2": True})
    return cs


def fh_setup(e, fam, D, S, case, sd):
    lvs = [50, 100, 255, 73, 50, 100]
    n = case["n"]
    lv = [lvs[(i + sd) % 6] if i < n else 0 for i in range(6)]
    if fam == "fr" and case.get("tt"):
        lv = [lvs[sd % 6]] * n + [0] * (6 - n)
    for i in range(6):
        if lv[i]:
            e.mons[e.enemy + e.pk * i] = {"species": 1 + i, "level": min(lv[i], e.maxlvl)}
    ctx = {"lv": [min(x, e.maxlvl) for x in lv], "n": n, "case": case}
    if fam == "fr":
        if case.get("tt"):
            snap = dict(e.mons)
            e.mons.clear()

            def fill(em, snap=snap):
                em.mons.update(snap)
            e.orig_fill = fill
        else:
            e.u.mem_write(D["A_gBattleTypeFlags"], struct.pack("<I", case["flags"]))
        return ctx
    e.u.mem_write(D["A_gBattleTypeFlags"], struct.pack("<I", case["flags"]))
    e.vars[D["VAR_FRONTIER_BATTLE_MODE"]] = case.get("mode", 0)
    e.u.mem_write(D["A_gFacilityTrainerMons"], struct.pack("<I", S["fh_mons"] if case.get("pool") else 0x08001234))
    return ctx


def fh_entry(e, fam, D, S, ctx):
    if fam == "fr":
        if ctx["case"].get("tt"):
            e.call(S["fh_BuildEnemyParty"])
        else:
            e.call(S["fh_post_party"])
        return
    e.call(S["fh_CB2_InitBattle"])


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--family", required=True, choices=["fr", "em", "x3"])
    ap.add_argument("--seeds", type=int, default=8)
    ap.add_argument("out")
    ap.add_argument("hacks", nargs="*")
    a = ap.parse_args(argv)
    ok = run_family(a.family, a.hacks or PK.FAM[a.family]["hacks"], a.seeds, a.out)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
