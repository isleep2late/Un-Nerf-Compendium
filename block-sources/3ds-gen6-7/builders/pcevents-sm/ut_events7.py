#!/usr/bin/env python3
import json
import os
import struct
import sys

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_INTR, UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cards7
import code7

BASE = 0x100000
HEAP = 0x10000000
STACK = 0x20000000
STOP = 0x30000000
SLOT = 0x108
SLOTS = 0x30
TIME_CALL = 0x3E8


def run(code_path, clean_path, exh_path, game):
    code = open(code_path, "rb").read()
    clean = open(clean_path, "rb").read()
    exh = open(exh_path, "rb").read()
    sym = code7.locate(clean, struct.unpack_from("<I", exh, 0x18)[0])
    table, cards_off, rows = cards7.table(game)
    mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    mu.mem_map(BASE, (len(code) + 0xFFF) & ~0xFFF)
    mu.mem_write(BASE, code)
    mu.mem_map(HEAP, 0x100000)
    mu.mem_map(STACK, 0x20000)
    mu.mem_map(STOP, 0x1000)
    inst, a, b, c = HEAP, HEAP + 0x100, HEAP + 0x200, HEAP + 0x1000
    save = (c - sym["SAVE_BIAS"]) & 0xFFFFFFFF
    mu.mem_write(inst + 0x1C, struct.pack("<I", a))
    mu.mem_write(a + 0x24, struct.pack("<I", b))
    mu.mem_write(b + 4, struct.pack("<I", c))
    ret = struct.pack("<I", 0xE12FFF1E)
    mu.mem_write(sym["GetInstance"], struct.pack("<II", 0xE59F0000, 0xE12FFF1E) + struct.pack("<I", inst))
    mu.mem_write(code7.bl_target(code, sym["PushBackGiftData"] + TIME_CALL), ret)
    params = HEAP + 0x800
    seed = [12345]

    def intr(uc, no, _):
        seed[0] = (seed[0] * 1103515245 + 12345) & 0xFFFFFFFF
        uc.reg_write(UC_ARM_REG_R0, seed[0])
        uc.reg_write(UC_ARM_REG_R1, 0)

    mu.hook_add(UC_HOOK_INTR, intr)

    def count(kind):
        mu.mem_write(params, struct.pack("<III", 1, kind, 0))
        mu.reg_write(UC_ARM_REG_R0, 0)
        mu.reg_write(UC_ARM_REG_R1, params)
        mu.reg_write(UC_ARM_REG_SP, STACK + 0x1F000)
        mu.reg_write(UC_ARM_REG_LR, STOP)
        mu.emu_start(sym["entry"], STOP, count=2000000)
        if mu.reg_read(UC_ARM_REG_PC) != STOP:
            raise SystemExit("the native did not return")
        return mu.reg_read(UC_ARM_REG_R0)

    def slot(i):
        return bytes(mu.mem_read(save + 0x104 + i * SLOT, SLOT))

    def stored():
        return [slot(i) for i in range(SLOTS) if slot(i)[2:4] != b"\0\0"]

    def bit(n):
        return struct.unpack("<I", bytes(mu.mem_read(save + 4 + 4 * (n >> 5), 4)))[0] >> (n & 31) & 1

    want = {}
    for e in rows:
        x = bytearray(e["card"])
        x[0x52] &= 0xFD
        want[bytes(x[:0x4C]) + bytes(x[0x50:])] = e
    bad = []
    if count(4 | 0x200) != 0 or stored():
        bad.append("a talk call delivered a card")
    if count(0) != 0 or stored():
        bad.append("a count of another kind delivered a card")
    got = []
    for n in range(len(rows)):
        r = count(4)
        cards = stored()
        pend = [x for x in cards if not x[0x52] & 2]
        if r != 1 or len(pend) != 1:
            bad.append("visit %d: count %d, pending %d" % (n, r, len(pend)))
            break
        x = pend[0]
        key = x[:0x4C] + x[0x50:]
        e = want.get(key)
        if e is None:
            bad.append("visit %d: the stored card is not a table card" % n)
            break
        if not bit(e["bit"]):
            bad.append("visit %d: received bit %d not set" % (n, e["bit"]))
        got.append(e["source"])
        if count(4) != 1 or len([y for y in stored() if not y[0x52] & 2]) != 1:
            bad.append("visit %d: a second card arrived while one was pending" % n)
        i = cards.index(x)
        mu.mem_write(save + 0x104 + i * SLOT + 0x52, bytes([x[0x52] | 2]))
    if len(set(got)) != len(rows):
        bad.append("%d different cards for %d rows" % (len(set(got)), len(rows)))
    if not bad and count(4) != 0:
        bad.append("a card arrived after every card was received")
    return dict(cards=len(rows), delivered=len(got), different=len(set(got)), stored_at_end=len(stored()), bad=bad)


if __name__ == "__main__":
    work, inputs = sys.argv[1], sys.argv[2]
    out = {}
    for key in sys.argv[3].split(","):
        game = key[:-2] if key.endswith("12") else key
        out[key] = run(os.path.join(work, key + ".code.bin"),
                       os.path.join(inputs, "code-q2" if key.endswith("12") else "code-clean", key + ".code.bin"),
                       os.path.join(inputs, "live-z1-l2", "z1", "exh", key + ".exh"), game)
        print(key, out[key], flush=True)
    json.dump(out, open(os.path.join(work, "ut_events7.json"), "w"), indent=1)
    sys.exit(1 if any(v["bad"] for v in out.values()) else 0)
