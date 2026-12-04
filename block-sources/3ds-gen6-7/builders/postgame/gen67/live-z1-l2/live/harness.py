#!/usr/bin/env python3
# UNTESTED DRAFT (lane W4-gen6-7): runs lw4_hook + the livegen 3DS ARM blob in unicorn on synthetic memory and
# compares the rewritten trpoke records with livegen.c (build/lgrun) + the Python reference conversion.
import json, os, struct, subprocess, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import *
LG = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/livegen-q14"
HERE = os.path.dirname(os.path.abspath(__file__))
BLOB = open(LG + "/build/3ds-arm/livegen.bin", "rb").read()
A_BLOB, A_TAB, A_HOOK, A_RNG, A_ORIG, A_BUF, A_STK = 0x200000, 0x300000, 0x400000, 0x410000, 0x420000, 0x500000, 0x700000
GAMES = {"sun": ("7", 485), "moon": ("7", 485), "ultrasun": ("7", 653), "ultramoon": ("7", 653),
         "x": ("6", 785), "y": ("6", 785), "omegaruby": ("6", 950), "alphasapphire": ("6", 950)}
PER = 40  # 8 teams x 5 ladder levels (LEVEL255 build)


def conv(m, level, fmt):
    slot, nat = m[20], m[21]
    b0 = ((slot + 1) & 0xF) << 4 if slot != 0xFF else 0
    sp, item = struct.unpack_from("<H", m, 0)[0], struct.unpack_from("<H", m, 14)[0]
    mv = struct.unpack_from("<4H", m, 6)
    if fmt == "6":
        return struct.pack("<BBHHHH4H", 0xFF, b0, level, sp, 0, item, *mv)
    ev = min(252, struct.unpack_from("<H", m, 26)[0])
    return struct.pack("<BB6BIHHHHHH4H", b0, 0 if nat == 0xFF else nat, *([ev] * 6), 0x3FFFFFFF, 0, level, sp, 0, item, 0, *mv)


def main(seeds):
    tot = bad = 0
    for game, (fmt, base) in GAMES.items():
        hook = bytearray(open(os.path.join(HERE, "hook%s.bin" % fmt), "rb").read())
        syms = {l.split()[2]: int(l.split()[0], 16) for l in subprocess.check_output(["arm-none-eabi-nm", os.path.join(HERE, "hook%s.elf" % fmt)]).decode().splitlines() if len(l.split()) == 3}
        tab = open("%s/tables/%s.lgt" % (LG, game), "rb").read()
        js = json.load(open("/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/out/%s.json" % game))
        themes = [(L["theme_types"][0]["id"] if isinstance(L.get("theme_types"), list) and L["theme_types"] else 0xFF) for L in js["leaders"]]
        lb = syms["lit_base"]
        struct.pack_into("<7I", hook, lb, base, PER * len(themes), PER, A_TAB, A_RNG, A_BLOB, A_ORIG)
        hook[lb + 28:lb + 44] = bytes(themes + [0xFF] * (16 - len(themes)))
        rs = 18 if fmt == "6" else 32
        for li, th in enumerate(themes):
            out = subprocess.check_output([LG + "/build/lgrun", "%s/tables/%s.lgt" % (LG, game), "0", str(th), "255", "6", "0", "0",
                                           str(0x1000 + li * 7919), str(seeds)])
            for k in range(seeds):
                seed = 0x1000 + li * 7919 + k
                ref = out[k * 241:(k + 1) * 241]
                n = ref[0]
                level = [100, 150, 200, 250, 255][k % 5]
                tid = base + li * PER + (k % PER)
                u = Uc(UC_ARCH_ARM, UC_MODE_ARM)
                for a, s in ((A_BLOB, 0x10000), (A_TAB, 0x10000), (A_HOOK, 0x1000), (A_RNG, 0x1000), (A_ORIG, 0x1000), (A_BUF, 0x1000), (A_STK - 0x10000, 0x10000)):
                    u.mem_map(a, s)
                u.mem_write(A_BLOB, BLOB); u.mem_write(A_TAB, tab); u.mem_write(A_HOOK, bytes(hook))
                u.mem_write(A_RNG, struct.pack("<III", 0xE59F0000, 0xE12FFF1E, seed))
                baked = bytearray()
                for i in range(6):
                    r = bytearray(rs)
                    struct.pack_into("<H", r, 2 if fmt == "6" else 14, level)
                    baked += r
                u.mem_write(A_BUF, bytes(baked))
                regs = {UC_ARM_REG_R0: 0x11, UC_ARM_REG_R1: 0x22, UC_ARM_REG_R2: A_BUF, UC_ARM_REG_R3: 0x33, UC_ARM_REG_R4: 0x44,
                        UC_ARM_REG_R5: tid, UC_ARM_REG_R6: 0x66, UC_ARM_REG_R7: 0x77, UC_ARM_REG_R8: 0x88, UC_ARM_REG_R9: 0x99,
                        UC_ARM_REG_R10: 0xAA, UC_ARM_REG_R11: 0xBB, UC_ARM_REG_R12: 0xCC, UC_ARM_REG_LR: 0xDEAD0000, UC_ARM_REG_SP: A_STK - 0x100}
                for r_, v in regs.items():
                    u.reg_write(r_, v)
                u.emu_start(A_HOOK, A_ORIG, count=20_000_000)
                ok = u.reg_read(UC_ARM_REG_PC) == A_ORIG
                ok = ok and all(u.reg_read(r_) == v for r_, v in regs.items() if r_ != UC_ARM_REG_R12)
                got = bytes(u.mem_read(A_BUF, rs * 6))
                exp = b"".join(conv(ref[1 + 40 * i:41 + 40 * i], level, fmt) for i in range(n)) + bytes(baked[rs * n:])
                gen = bytes(u.mem_read(A_STK - 0x100 - 52 - 280 + 40, 240))
                ok = ok and n == 6 and got == exp and gen[:40 * n] == ref[1:1 + 40 * n]
                tot += 1
                if not ok:
                    bad += 1
                    if bad < 5:
                        print("MISMATCH", game, li, seed, n)
            # a non-REMATCH id must pass through untouched
        u2 = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        for a, s in ((A_HOOK, 0x1000), (A_ORIG, 0x1000), (A_BUF, 0x1000), (A_STK - 0x10000, 0x10000)):
            u2.mem_map(a, s)
        u2.mem_write(A_HOOK, bytes(hook)); u2.mem_write(A_BUF, b"\x5A" * 0x100)
        for tid in (0, 1, base - 1, base + PER * len(themes)):
            u2.reg_write(UC_ARM_REG_R5, tid); u2.reg_write(UC_ARM_REG_R2, A_BUF); u2.reg_write(UC_ARM_REG_SP, A_STK - 0x100)
            u2.reg_write(UC_ARM_REG_LR, 0xDEAD0000)
            u2.emu_start(A_HOOK, A_ORIG, count=1000)
            tot += 1
            if u2.reg_read(UC_ARM_REG_PC) != A_ORIG or bytes(u2.mem_read(A_BUF, 0x100)) != b"\x5A" * 0x100:
                bad += 1; print("PASS-THROUGH FAIL", game, tid)
        print("%-14s gen%s leaders %2d cases so far %d failures %d" % (game, fmt, len(themes), tot, bad), flush=True)
    print("TOTAL cases", tot, "failures", bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 50))
