#!/usr/bin/env python3
"""UNTESTED DRAFT (lane K1). Host-side checks of lane K1's hooks with unicorn (no game run): the patched ROM is mapped
read-only at 0x08000000, the game's callees are stubbed, and each wrapped entry is run from the hook to the point
where the hack's own code resumes.
  - SoulGold CreateFacilityMon: r0-r3 and the two stack arguments arrive unchanged at the resume point; the level
    becomes the stubbed maximum (255) for a gEnemyParty destination and stays as passed for any other destination or
    in a multi (VAR_FRONTIER_BATTLE_MODE 2).
  - REMATCH's PartyBuilder (Heart & Soul, SoulGold: 16-byte hook keeping r3) and every other K1 hook (SoulGold TrySpawnObjectEvents, Elite Redux Pike/Pyramid generators): the hooked entry,
    through the wrapper and its trampoline, reaches the resume address with r0-r3 as the original prologue leaves them
    (compared with a run of the unpatched ROM; r4-r7 there are the wrapper's, restored by it on return).
  - CHOICES: every script of the block decodes with the hack's own command lengths up to an end/return/goto.
Run: <python with unicorn> -I k1check.py <out/source/<combo>> (writes k1check.json there)."""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE  # noqa: E402
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4,  # noqa
                               UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_PC)
import x3data as X  # noqa: E402
import k1lib as K  # noqa: E402

G = 0x08000000
R = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6,
     UC_ARM_REG_R7]
STACK = 0x03007E00
RET = 0x02000101          # a return address no code is mapped at: the run stops before it


def emu(rom, start, stop, regs, stack_words, stubs):
    uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    uc.mem_map(G, 0x2000000)
    uc.mem_write(G, bytes(rom))
    uc.mem_map(0x02000000, 0x40000)
    uc.mem_map(0x03000000, 0x8000)
    sp = STACK - 4 * len(stack_words)
    uc.mem_write(sp, struct.pack("<%dI" % len(stack_words), *stack_words))
    for r, v in zip(R, regs):
        uc.reg_write(r, v)
    uc.reg_write(UC_ARM_REG_SP, sp)
    uc.reg_write(UC_ARM_REG_LR, RET)
    seen = {"stop": False}

    def hook(u, addr, size, data):
        if addr == stop:
            seen["stop"] = True
            u.emu_stop()
        elif addr in stubs:
            r0 = stubs[addr](u)
            if r0 is not None:
                u.reg_write(UC_ARM_REG_R0, r0)
            u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR) | 1)
    uc.hook_add(UC_HOOK_CODE, hook)
    try:
        uc.emu_start(start | 1, 0, count=20000)
    except Exception as e:  # noqa
        return None, str(e)
    if not seen["stop"]:
        return None, "did not reach 0x%08X" % stop
    return uc, None


def sg_cfm(rom, rep):
    a = X.XData("soulgold-gba")
    A = 0x0807E3A0
    ENEMY = 0x02038DDC
    lv = 80          # SoulGold's struct Pokemon level offset (+80)
    mode = {"m": 0}

    def createmon(u):
        dst = u.reg_read(UC_ARM_REG_R0)
        u.mem_write(dst + lv, bytes([u.reg_read(UC_ARM_REG_R2) & 0xFF]))
    stubs = {0x08133F38: lambda u: mode["m"],                 # VarGet (VAR_FRONTIER_BATTLE_MODE)
             0x081EEA24: createmon,                             # CreateMon: writes the level byte
             0x081EF4F0: lambda u: None}                        # CalculateMonStats
    out = []
    hook = rep["blocks_detail"]["FACILITY255"]["sites"]
    resume = A + [s["len"] for s in hook if s["kind"] == "hook"][0]
    for dst, m, want in ((ENEMY + 96, 0, 255), (0x02010000, 0, 50), (ENEMY, 2, 50)):
        mode["m"] = m
        uc, err = emu(rom, A, resume, [0x0844DE94, 50, 31, 0x12345678], [0x2, dst], stubs)
        if err:
            out.append({"case": hex(dst), "pass": False, "err": err})
            continue
        r = [uc.reg_read(x) for x in R[:4]]
        sp = uc.reg_read(UC_ARM_REG_SP)
        fl, d2 = struct.unpack("<II", uc.mem_read(sp + 36, 8))
        ok = r[0] == 0x0844DE94 and (r[1] & 0xFFFF) == want and (r[2] & 0xFF) == 31 and r[3] == 0x12345678 and \
            fl == 2 and d2 == dst
        out.append({"case": "dst 0x%08X mode %d" % (dst, m), "level_at_resume": r[1] & 0xFFFF, "want": want,
                    "r0_r3_and_stack_args_kept": ok, "pass": ok})
    del a
    return out


def same_prologue(plain, patched, A, resume, stubs, nargs=2):
    regs = [0x11, 0x22, 0x33, 0x44, 0x55, 0x66, 0x77, 0x88]
    u1, e1 = emu(plain, A, resume, regs, [0xAAAA, 0xBBBB], stubs)
    u2, e2 = emu(patched, A, resume, regs, [0xAAAA, 0xBBBB], stubs)
    if e1 or e2:
        return {"pass": False, "err": e1 or e2}
    r1 = [u1.reg_read(x) for x in R]
    r2 = [u2.reg_read(x) for x in R]
    s1, s2 = u1.reg_read(UC_ARM_REG_SP), u2.reg_read(UC_ARM_REG_SP)
    m1 = u1.mem_read(s1, STACK - s1 - 8 if STACK - s1 > 8 else 0)
    m2 = u2.mem_read(s2, len(m1))
    # r0-r3 carry the arguments and the prologue's own loads; r4-r7 at the resume point belong to the wrapper's frame
    # (callee-saved: the wrapper is compiled C and restores them before it returns)
    ok = all(r1[i] == r2[i] for i in range(4))
    # pushed words: the original's frame (lr differs: the wrapper's return address)
    w1 = struct.unpack("<%dI" % (len(m1) // 4), bytes(m1))
    w2 = struct.unpack("<%dI" % (len(m2) // 4), bytes(m2))
    diff = [i for i, (x, y) in enumerate(zip(w1, w2)) if x != y]
    return {"pass": ok, "r0_r3_equal": ok, "frame_words_differing": diff, "note": "the differing frame word, if any, is "
            "the pushed lr (the wrapper's return address instead of the caller's)"}


def scripts_decode(key, rom, rep):
    K.setup(key, rom)
    blk = rep["blocks_detail"]["CHOICES"]
    lo = int(blk["region"].split("-")[0], 16)
    hi = lo + blk["size"]
    starts = set()
    for s in blk["sites"]:
        o = int(s["off"], 16)
        if s["kind"] == "script" and s["len"] == 4:
            starts.add(struct.unpack_from("<I", rom, o)[0] - G)
        elif s["kind"] == "script" and rom[o] == 0x05 and s["len"] >= 5:
            starts.add(struct.unpack_from("<I", rom, o + 1)[0] - G)
    bad, seen = [], 0
    for st in sorted(starts):
        cmds = K.disasm(rom, st, 3000)
        for o, op, b in cmds:
            seen += 1
            if b is None and lo <= o < hi:
                bad.append("0x%07X op %02X" % (G + o, op))
    return {"entries": len(starts), "commands": seen, "undecodable_in_block": bad, "pass": not bad and len(starts) > 0}


def main(d):
    res = {}
    for key in ("heart-and-soul", "soulgold-gba", "elite-redux"):
        rep = json.load(open(os.path.join(d, key, "x3-report.json")))
        gba = [f for f in os.listdir(os.path.join(d, key)) if f.endswith(".gba")][0]
        rom = open(os.path.join(d, key, gba), "rb").read()
        plain = open(X.hacklist.BYKEY[key]["plain"], "rb").read()
        r = {"choices_scripts": scripts_decode(key, rom, rep)}
        if key != "elite-redux":
            # REMATCH's PartyBuilder hook (lane K1: the 16-byte hook that keeps r3 = battleTypeFlags)
            h = [s for s in rep["blocks_detail"]["REMATCH"]["sites"] if s["kind"] == "hook"][0]
            A = int(h["off"], 16) + G
            r["PartyBuilder"] = same_prologue(plain, rom, A, A + h["len"], {})
        if key == "soulgold-gba":
            r["CreateFacilityMon"] = sg_cfm(rom, rep)
            h = [s for s in rep["blocks_detail"]["PIECES"]["sites"] if s["kind"] == "hook"][0]
            A = int(h["off"], 16) + G
            stubs = {0x08134194: lambda u: 0, 0x0813413C: lambda u: None}    # FlagGet 0 (no Champion yet), FlagClear
            r["TrySpawnObjectEvents"] = same_prologue(plain, rom, A, A + h["len"], stubs)
        if key == "elite-redux":
            for h in rep["blocks_detail"]["FACILITY255"]["sites"]:
                if h["kind"] == "hook" and ("Pike" in h["what"] or "Pyramid" in h["what"]):
                    A = int(h["off"], 16) + G
                    r[h["what"].split()[0]] = same_prologue(plain, rom, A, A + h["len"], {})
        res[key] = r
    ok = all(v.get("pass", True) if isinstance(v, dict) else all(x["pass"] for x in v)
             for r in res.values() for v in r.values())
    res["pass"] = ok
    open(os.path.join(d, "k1check.json"), "w").write(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1)[:3000])
    print("K1CHECK", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
