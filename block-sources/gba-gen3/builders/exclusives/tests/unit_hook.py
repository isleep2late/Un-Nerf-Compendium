#!/usr/bin/env python3
import importlib.util
import json
import os
import struct
import sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_INTR
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("ex", os.path.join(HERE, "..", "exclusives.py"))
EX = importlib.util.module_from_spec(spec)
spec.loader.exec_module(EX)
ORDERS = ["GAEM", "GAME", "GEAM", "GEMA", "GMAE", "GMEA", "AGEM", "AGME", "AEGM", "AEMG", "AMGE", "AMEG",
          "EGAM", "EGMA", "EAGM", "EAMG", "EMGA", "EMAG", "MGAE", "MGEA", "MAGE", "MAEG", "MEGA", "MEAG"]
STOP = 0x0FFF0000


def decode(mon):
    pid, otid = struct.unpack_from("<II", mon, 0)
    key = pid ^ otid
    data = b"".join(struct.pack("<I", struct.unpack_from("<I", mon, 32 + 4 * i)[0] ^ key) for i in range(12))
    order = ORDERS[pid % 24]
    sub = {c: data[12 * i:12 * i + 12] for i, c in enumerate(order)}
    species = struct.unpack_from("<H", sub["G"], 0)[0]
    origins = struct.unpack_from("<H", sub["M"], 2)[0]
    ivs = struct.unpack_from("<I", sub["M"], 4)[0]
    return species, (origins >> 7) & 0xF, ivs & 0x3FFFFFFF


def run(rom, S, fn, species, level, seed):
    mu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    mu.mem_map(0, 0x100000)
    mu.mem_map(0x02000000, 0x40000)
    mu.mem_map(0x03000000, 0x8000)
    mu.mem_map(0x04000000, 0x1000)
    mu.mem_map(0x08000000, len(rom))
    mu.mem_map(STOP & ~0xFFF, 0x1000)
    mu.mem_write(0x08000000, rom)
    for k in ("gRngValue", "gRandomValue"):
        if k in S:
            mu.mem_write(S[k], struct.pack("<I", seed))

    def intr(uc, n, _):
        pc = uc.reg_read(UC_ARM_REG_PC)
        swi = uc.mem_read(pc - 2, 1)[0]
        r0, r1, r2 = (uc.reg_read(r) for r in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2))
        if swi in (0x0B, 0x0C):
            n = r2 & 0x1FFFFF
            size = 4 if (r2 & (1 << 26) or swi == 0x0C) else 2
            fill = r2 & (1 << 24)
            src = bytes(uc.mem_read(r0, size)) if fill else bytes(uc.mem_read(r0, n * size))
            uc.mem_write(r1, src * n if fill else src)
        elif swi == 0x06:
            q = int(r0 / r1) if r1 else 0
            uc.reg_write(UC_ARM_REG_R0, q & 0xFFFFFFFF)
            uc.reg_write(UC_ARM_REG_R1, (r0 - q * r1) & 0xFFFFFFFF)
        else:
            raise SystemExit("swi 0x%X" % swi)
    mu.hook_add(UC_HOOK_INTR, intr)
    mu.reg_write(UC_ARM_REG_SP, 0x03007E00)
    mu.reg_write(UC_ARM_REG_LR, STOP | 1)
    mu.reg_write(UC_ARM_REG_R0, species)
    mu.reg_write(UC_ARM_REG_R1, level)
    mu.reg_write(UC_ARM_REG_R2, 0)
    mu.emu_start(S[fn] | 1, STOP, count=20000000)
    return decode(bytes(mu.mem_read(S["gEnemyParty"], 100)))


def main():
    work = sys.argv[1]
    rep = json.load(open(os.path.join(work, "report.json")))
    bad = 0
    for g, r in rep.items():
        cfg = EX.C.GAMES[g]
        clean = open(cfg["clean"], "rb").read()
        rel = [x for x in r["files"] if x.endswith(".ips")][0]
        rom = EX.B.ips_apply(clean, open(os.path.join(work, "%s.ips" % g), "rb").read())
        S, _ = EX.nm(cfg["elf"])
        fn = EX.HOOK[EX.FAMILY[g]][0]
        cases = {}
        for p in r["placed"]:
            cases[p["internal"]] = (p["species"], EX.VERSION[p["origin"]], p.get("roamer_ivs", False), p["min"])
        cases[1] = (1, EX.VERSION[g], False, 5)
        for internal, (nat, ver, roam, lv) in sorted(cases.items()):
            for seed in (0x12345678, 0x0BADF00D):
                sp, game, ivs = run(rom, S, fn, internal, lv, seed)
                ok = sp == internal and game == ver and (ivs < 0x100 if roam else True)
                if not ok:
                    bad += 1
                print("%s %s nat %d: species %d game %d ivs %08X%s" % (g, "ok " if ok else "BAD", nat, sp, game, ivs,
                                                                        " roamer" if roam else ""))
        print(g, "checked", len(cases), "file", rel)
    print("bad", bad)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
