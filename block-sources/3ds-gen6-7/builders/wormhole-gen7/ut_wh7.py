#!/usr/bin/env python3
import json, os, struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import *

BASE, STACK, MEM, RET = 0x100000, 0x30000000, 0x20000000, 0x40000000
CASES = {1: 0, 4: 1, 3: 2, 2: 3}


def run_one(code, entry, case, pick, caught):
    mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    mu.mem_map(BASE, (len(code) + 0xFFF) & ~0xFFF)
    mu.mem_write(BASE, code)
    mu.mem_map(MEM, 0x10000)
    mu.mem_map(STACK, 0x10000)
    mu.mem_map(RET, 0x1000)
    mu.mem_write(MEM + 0x18, struct.pack("<I", MEM + 0x100))
    mu.mem_write(MEM + 0x100, struct.pack("<IIII", 0, 0, case, 0))
    mu.mem_write(MEM + 0x224, struct.pack("<I", MEM + 0x300))
    mu.mem_write(MEM + 0x300, struct.pack("<IIII", 0, MEM + 0x4000, 0, MEM + 0x5000))
    st = dict(count=None, flags=[])

    def hook(u, addr, size, _):
        if entry <= addr < entry + 0x200 or addr == RET:
            return
        lr = u.reg_read(UC_ARM_REG_LR)
        o = lr - 4 - entry
        r0, r1 = u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_R1)
        if o in (0x1C, 0x2C, 0x3C, 0x4C):
            ret = r0
        elif o == 0x10C:
            st["flags"].append(r1)
            ret = 1 if r1 in caught else 0
        elif o in (0x134, 0x14C):
            ret = 1
        elif o == 0x19C:
            st["count"] = r0
            ret = pick
        else:
            raise SystemExit("unexpected call from 0x%X to 0x%X" % (lr - 4, addr))
        for r in (UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R12):
            u.reg_write(r, 0xBAD0BAD0)
        u.reg_write(UC_ARM_REG_R0, ret)
        u.reg_write(UC_ARM_REG_PC, lr)
    mu.hook_add(UC_HOOK_CODE, hook)
    mu.reg_write(UC_ARM_REG_SP, STACK + 0x8000)
    mu.reg_write(UC_ARM_REG_LR, RET)
    mu.reg_write(UC_ARM_REG_R0, MEM)
    mu.reg_write(UC_ARM_REG_R1, MEM + 0x200)
    mu.emu_start(entry, RET, count=20000)
    return mu.reg_read(UC_ARM_REG_R0), st, mu.reg_read(UC_ARM_REG_SP) == STACK + 0x8000


def run(work, k):
    info = [x for x in json.load(open(os.path.join(work, "wormhole7.json"))) if x["key"] == k][0]
    code = open(os.path.join(work, k + ".wormhole7.code.bin"), "rb").read()
    entry = int(info["picker"], 16) - 0x80
    table = int(info["table"], 16)
    n = bad = 0
    for case, g in CASES.items():
        want = info["groups"][g]
        rows = [code[table - BASE + (g * 10 + i) * 12:table - BASE + (g * 10 + i + 1) * 12] for i in range(len(want))]
        flags = {struct.unpack_from("<H", r, 4)[0]: struct.unpack_from("<I", r, 0)[0] for r in rows}
        for caught in (set(), {flags[want[-1]]}):
            exp = [s for s in want if flags[s] not in caught]
            got = []
            for pick in range(len(exp)):
                sp, st, ok = run_one(code, entry, case, pick, caught)
                got.append(sp)
                n += 1
                bad += not ok or st["count"] != len(exp)
            n += 1
            bad += got != exp
    lst = info["list_entries"]
    la = int(info["list"], 16)
    ok = struct.unpack_from("<%dH" % (len(lst) + 1), code, la - BASE) == tuple(lst + [0])
    ref = int(info["list_ref"], 16)
    w = struct.unpack_from("<I", code, ref - BASE)[0]
    ok = ok and w & 0xFFFFF000 == 0xE59F1000 and struct.unpack_from("<I", code, ref - BASE + 8 + (w & 0xFFF))[0] == la
    n += 1
    bad += not ok
    print(k, "cases", n, "bad", bad)
    return bad


if __name__ == "__main__":
    sys.exit(1 if sum(run(sys.argv[1], k) for k in sys.argv[2].split(",")) else 0)
