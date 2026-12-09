#!/usr/bin/env python3
import json, os, struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import *

BASE, MEM, RET = 0x100000, 0x20000000, 0x40000000


def run(work, k):
    info = [x for x in json.load(open(os.path.join(work, "ub7.json"))) if x["key"] == k][0]
    code = open(os.path.join(work, k + ".ub7.code.bin"), "rb").read()
    site = int(info["site"], 16)
    a, oa, b, ob = info["worlds"]
    n = bad = 0
    for r5 in (0, 1, 2, 3, 98, 99):
        for z in (321, a, 326, b, 331, oa, ob):
            mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
            mu.mem_map(BASE, (len(code) + 0xFFF) & ~0xFFF)
            mu.mem_write(BASE, code)
            mu.mem_map(MEM, 0x1000)
            mu.mem_map(RET, 0x1000)
            mu.reg_write(UC_ARM_REG_R0, 0x77)
            mu.reg_write(UC_ARM_REG_R1, z)
            mu.reg_write(UC_ARM_REG_R2, MEM + 0x100)
            mu.reg_write(UC_ARM_REG_R5, r5)
            mu.reg_write(UC_ARM_REG_SP, MEM + 0x800)
            mu.emu_start(site, site + 4, count=50)
            got = struct.unpack_from("<I", mu.mem_read(MEM + 0x110, 4))[0]
            want = {a: oa, b: ob}.get(z, z) if r5 & 1 else z
            n += 1
            bad += got != want or mu.reg_read(UC_ARM_REG_R0) != 0x77 or mu.reg_read(UC_ARM_REG_R2) != MEM + 0x100 or mu.reg_read(UC_ARM_REG_PC) != site + 4
    lst = info["list_entries"]
    ok = struct.unpack_from("<%dH" % (len(lst) + 1), code, 0x6ECC00 - BASE) == tuple(lst + [0])
    n += 1
    bad += not ok
    print(k, "cases", n, "bad", bad)
    return bad


if __name__ == "__main__":
    sys.exit(1 if sum(run(sys.argv[1], k) for k in sys.argv[2].split(",")) else 0)
