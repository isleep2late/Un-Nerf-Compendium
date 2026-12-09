#!/usr/bin/env python3
import json
import os
import struct
import subprocess
import sys

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_PC)

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDERS = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(BUILDERS, "exclusives-gen7"))
import code7
import crypt67
import games7

BASE = 0x100000
PK = "/home/gyarados/AI/is2l-cloud/results-logs/v105/takeall-gen67/pk7check/bin/pk7check.dll"
DOTNET = os.path.expanduser("~/.dotnet/dotnet")
TMP = os.environ.get("TMPDIR", "/tmp")
RET_1 = struct.pack("<II", 0xE3A00001, 0xE12FFF1E)
RET_0 = struct.pack("<II", 0xE3A00000, 0xE12FFF1E)
LEVEL_60 = struct.pack("<II", 0xE3A0003C, 0xE12FFF1E)
EVOLVE_ENTRY_BACK = 0x480
EVOLVE_ENTRY_WORD = 0xE92D41F0
C, A, BUF, EVO, SIT, STOP = 0x10001000, 0x10002000, 0x10003000, 0x10004000, 0x10005000, 0x10080000


def plain(buf):
    def good(b):
        return sum(struct.unpack_from("<%dH" % ((0xE8 - 8) // 2), b, 8)) & 0xFFFF == struct.unpack_from("<H", b, 6)[0]
    if buf[0xC8:0xCA] == b"\0\0" and buf[0x58:0x5A] == b"\0\0" and good(buf):
        return buf
    x = crypt67.xor(buf)
    d = crypt67.shuffle(x, crypt67.sv(x))
    if not good(d):
        raise SystemExit("PK7 checksum bad")
    return d


def fields(buf):
    d = plain(buf)
    return dict(species=struct.unpack_from("<H", d, 8)[0], version=d[0xDF], met=struct.unpack_from("<H", d, 0xDA)[0])


def machine(code, patches):
    mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    mu.mem_map(BASE, (len(code) + 0xFFFF) & ~0xFFFF)
    mu.mem_write(BASE, code)
    mu.mem_map(0x10000000, 0x100000)
    for a, b in patches:
        mu.mem_write(a, b)
    return mu


def call(mu, fn, buf, r1, r2=0, r3=0, stack=()):
    mu.mem_write(C + 0xC, struct.pack("<I", A))
    mu.mem_write(A, struct.pack("<III", 0, 0, BUF) + b"\0\0\0\0")
    mu.mem_write(BUF, buf)
    sp = 0x10070000
    for i, v in enumerate(stack):
        mu.mem_write(sp + 4 * i, struct.pack("<I", v))
    mu.reg_write(UC_ARM_REG_SP, sp)
    mu.reg_write(UC_ARM_REG_LR, STOP)
    mu.reg_write(UC_ARM_REG_R0, C)
    mu.reg_write(UC_ARM_REG_R1, r1)
    mu.reg_write(UC_ARM_REG_R2, r2)
    mu.reg_write(UC_ARM_REG_R3, r3)
    try:
        mu.emu_start(fn, STOP, count=400000)
    except Exception as e:
        raise SystemExit("%s at pc %X" % (e, mu.reg_read(UC_ARM_REG_PC)))
    if mu.reg_read(UC_ARM_REG_PC) != STOP:
        raise SystemExit("call to %X did not return" % fn)
    return bytes(mu.mem_read(BUF, 0xE8)), mu.reg_read(UC_ARM_REG_R0)


def make(species, version, level, place):
    f = os.path.join(TMP, "ut_origin7.pk7")
    subprocess.check_output([DOTNET, PK, "make", str(species), "0", str(version), str(level), str(place), f])
    raw = open(f, "rb").read()
    return crypt67.shuffle(raw, crypt67.inv(crypt67.sv(raw)))


def run(key, code, clean, report):
    game = key[:-2] if key.endswith("12") else key
    g = games7.G[(game, "1.2" if key.endswith("12") else "1.0")]
    own, other = g["own"], g["other"]
    info = report[key]["second_cosmog"]
    cave = int(info["cave"], 16)
    sym = {k: int(v, 16) for k, v in info["symbols"].items()}
    bad = []
    cases = []
    for species, flag, want_version, want_place in ((789, 1, other, code7.PLACE[other]), (789, 0, own, code7.PLACE[own]),
                                                    (790, 1, own, code7.PLACE[own]), (25, 1, own, code7.PLACE[own]),
                                                    (code7.OTHER_UB[other][0], 0, other, code7.PLACE[own]),
                                                    (code7.OTHER_UB[other][1], 1, other, code7.PLACE[own]),
                                                    (code7.OTHER_UB[own][0], 0, own, code7.PLACE[own]),
                                                    (code7.OTHER_UB[own][1], 0, own, code7.PLACE[own])):
        mu = machine(code, [(sym["CHECK_FLAG"], RET_1 if flag else RET_0), (sym["GAME_MANAGER"], struct.pack("<III", 0xE59F0000, 0xE12FFF1E, SIT))])
        mu.mem_write(SIT + 0x24, struct.pack("<I", SIT + 0x100))
        mu.mem_write(SIT + 0x104, struct.pack("<I", SIT + 0x200))
        raw = make(species, own, 5, code7.PLACE[own])
        try:
            out, _ = call(mu, cave, raw, own)
            f = fields(out)
        except (Exception, SystemExit) as e:
            bad.append("species %d flag %d: %s" % (species, flag, e))
            continue
        ok = f["version"] == want_version and f["met"] == want_place and f["species"] == species
        cases.append(dict(species=species, second_flag=flag, got=f, ok=ok))
        if not ok:
            bad.append("species %d flag %d: %s" % (species, flag, f))
    evo = int(info["evolution_check"], 16)
    entry = evo - EVOLVE_ENTRY_BACK
    if code7.w32(clean, entry) != EVOLVE_ENTRY_WORD:
        bad.append("evolution condition function entry not found")
    else:
        for build, name in ((code, "patched"),):
            for version in (30, 31):
                for param in (30, 31):
                    mu = machine(build, [(code7.bl_target(clean, entry + 0x18), LEVEL_60)])
                    mu.mem_write(EVO, struct.pack("<BBHHBB", 36, 0, param, 0, 53, 0))
                    raw = make(790, version, 60, code7.PLACE[version])
                    try:
                        _, r = call(mu, entry, raw, C, SIT, SIT, stack=(EVO,))
                    except (Exception, SystemExit) as e:
                        bad.append("evolution %s v%d p%d: %s" % (name, version, param, e))
                        continue
                    want = version == param
                    cases.append(dict(evolution=name, pokemon_version=version, wants_version=param, result=r))
                    if bool(r) != want:
                        bad.append("evolution patched v%d p%d gave %d" % (version, param, r))
    return dict(cases=cases, bad=bad)


if __name__ == "__main__":
    work, inputs = sys.argv[1], sys.argv[2]
    report = json.load(open(os.path.join(work, "pcevents-sm.json")))
    out = {}
    for key in sys.argv[3].split(","):
        code = open(os.path.join(work, key + ".code.bin"), "rb").read()
        clean = open(os.path.join(inputs, "code-q2" if key.endswith("12") else "code-clean", key + ".code.bin"), "rb").read()
        out[key] = run(key, code, clean, report)
        print(key, json.dumps(out[key]), flush=True)
    json.dump(out, open(os.path.join(work, "ut_origin7.json"), "w"), indent=1)
    sys.exit(1 if any(v["bad"] for v in out.values()) else 0)
