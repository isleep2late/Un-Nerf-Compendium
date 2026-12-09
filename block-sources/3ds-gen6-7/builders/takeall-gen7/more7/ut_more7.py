#!/usr/bin/env python3
import json, os, struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import *

BASE, PP, STACK, RET, MEM = 0x100000, 0x20001000, 0x30000000, 0x40000000, 0x20000000


def run(work, k):
    info = [x for x in json.load(open(os.path.join(work, "more7.json"))) if x["key"] == k][0]["code"]
    code = open(os.path.join(work, k + ".more7.code.bin"), "rb").read()
    cave = int(info["cave"], 16)
    lits = struct.unpack_from("<11I", code, cave - BASE + info["cave_size"] - 44)
    setv, keep, mons, getv, ctx, chk, species, other, flag, metloc, loc = lits
    assert metloc == int(info["metloc"], 16) and loc == info["loc"]
    own = info["own"]
    bad = n = 0
    for entry, fall in ((int(info["gift_site"], 16), setv), (int(info["keep_sites"][0], 16), keep), (int(info["keep_sites"][4], 16), keep)):
        for sp in (species, 25):
            for ver in (own, other, 0):
                for fl in (0, 1):
                    mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
                    mu.mem_map(BASE, (len(code) + 0xFFF) & ~0xFFF)
                    mu.mem_write(BASE, code)
                    mu.mem_map(MEM, 0x10000)
                    mu.mem_map(STACK, 0x10000)
                    mu.mem_write(MEM + 0x1C, struct.pack("<I", MEM + 0x100))
                    mu.mem_write(MEM + 0x124, struct.pack("<I", MEM + 0x200))
                    mu.mem_write(MEM + 0x204, struct.pack("<I", MEM + 0x4000))
                    mu.mem_write(PP + 0xC, struct.pack("<I", MEM + 0x8000))
                    log = []

                    def hook(u, addr, size, _):
                        r0, r1, lr = u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_R1), u.reg_read(UC_ARM_REG_LR)
                        if addr == mons:
                            u.reg_write(UC_ARM_REG_R0, sp if r0 == PP else 0xDEAD)
                        elif addr == getv:
                            u.reg_write(UC_ARM_REG_R0, ver if r0 == PP else 0xDEAD)
                        elif addr == ctx:
                            u.reg_write(UC_ARM_REG_R0, MEM)
                        elif addr == chk:
                            log.append(("chk", r0, r1))
                            u.reg_write(UC_ARM_REG_R0, fl)
                        elif addr == setv:
                            log.append(("setv", r0, r1))
                        elif addr == keep:
                            log.append(("keep", r0, r1))
                        elif addr == metloc:
                            log.append(("metloc", r0, r1))
                        else:
                            return
                        for r in (UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R12):
                            u.reg_write(r, 0xBAD0BAD0)
                        u.reg_write(UC_ARM_REG_PC, lr)
                    mu.hook_add(UC_HOOK_CODE, hook)
                    mu.reg_write(UC_ARM_REG_SP, STACK + 0x8000)
                    mu.reg_write(UC_ARM_REG_R0, PP)
                    mu.reg_write(UC_ARM_REG_R1, own)
                    for r, v in ((UC_ARM_REG_R4, 44), (UC_ARM_REG_R5, 55), (UC_ARM_REG_R6, 66)):
                        mu.reg_write(r, v)
                    mu.emu_start(entry, entry + 4, count=2000)
                    sets = [x for x in log if x[0] in ("setv", "keep", "metloc")]
                    name = "setv" if fall == setv else "keep"
                    if sp != species:
                        want = [(name, PP, own)]
                    elif ver == other:
                        want = []
                    elif fl:
                        want = [("setv", PP, other), ("metloc", MEM + 0x8000, loc)]
                    else:
                        want = [(name, PP, own)]
                    chks = [x for x in log if x[0] == "chk"]
                    ok = sets == want and mu.reg_read(UC_ARM_REG_SP) == STACK + 0x8000 and all(c == ("chk", MEM + 0x4000 + 0x15D8, flag) for c in chks) \
                        and [mu.reg_read(r) for r in (UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6)] == [44, 55, 66]
                    n += 1
                    bad += not ok
    evo = int(info["evolution"], 16)
    t = evo + 8 + 4 * 5 + (struct.unpack_from("<I", code, evo - BASE + 20)[0] & 0xFFFFFF) * 4
    f = evo + 8 + 4 * 6 + (struct.unpack_from("<I", code, evo - BASE + 24)[0] & 0xFFFFFF) * 4
    for ver in (30, 31, 32, 33):
        for arg in (30, 31, 32, 33):
            mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
            mu.mem_map(BASE, (len(code) + 0xFFF) & ~0xFFF)
            mu.mem_write(BASE, code)
            mu.mem_map(MEM, 0x10000)
            mu.mem_write(MEM + 2, struct.pack("<H", arg))

            def hook(u, addr, size, _):
                if addr == getv:
                    u.reg_write(UC_ARM_REG_R0, ver if u.reg_read(UC_ARM_REG_R0) == PP else 0xDEAD)
                    u.reg_write(UC_ARM_REG_R1, 0xBAD0BAD0)
                    u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))
                elif addr in (t, f):
                    u.reg_write(UC_ARM_REG_R9, 1 if addr == t else 2)
                    u.emu_stop()
            mu.hook_add(UC_HOOK_CODE, hook)
            mu.reg_write(UC_ARM_REG_R4, MEM)
            mu.reg_write(UC_ARM_REG_R6, PP)
            mu.reg_write(UC_ARM_REG_R9, 0)
            mu.emu_start(evo, evo + 0x1000, count=50)
            n += 1
            bad += mu.reg_read(UC_ARM_REG_R9) != (1 if (ver ^ arg) & 1 == 0 else 2)
    print(k, "cases", n, "bad", bad, "true/false", hex(t), hex(f))
    return bad


if __name__ == "__main__":
    sys.exit(1 if sum(run(sys.argv[1], k) for k in sys.argv[2].split(",")) else 0)
