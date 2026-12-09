#!/usr/bin/env python3
import json, os, struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_INTR
from unicorn.arm_const import *

BASE, CARD, THIS, STACK = 0x100000, 0x108, 0x20000000, 0x30000000


def run(work, k):
    info = [x for x in json.load(open(os.path.join(work, "pcevents7.json"))) if x["key"] == k][0]
    code = open(os.path.join(work, k + ".pcevents.code.bin"), "rb").read()
    f, caller, n, tab = int(info["counter"], 16), int(info["caller"], 16), info["cards"], int(info["table"], 16)
    table = code[tab - BASE:tab - BASE + n * CARD]
    mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    mu.mem_map(BASE, (len(code) + 0xFFF) & ~0xFFF)
    mu.mem_write(BASE, code)
    mu.mem_map(THIS, 0x10000)
    mu.mem_map(STACK, 0x10000)
    tick = [0x12345]

    def intr(u, no, _):
        tick[0] = (tick[0] * 1103515245 + 12345) & 0xFFFFFFFF
        u.reg_write(UC_ARM_REG_R0, tick[0] >> 3)
        u.reg_write(UC_ARM_REG_R1, 0)
    mu.hook_add(UC_HOOK_INTR, intr)

    def call(lr):
        mu.reg_write(UC_ARM_REG_SP, STACK + 0x8000)
        mu.reg_write(UC_ARM_REG_R0, THIS)
        mu.reg_write(UC_ARM_REG_LR, lr)
        mu.emu_start(f, lr, count=200000)
        return mu.reg_read(UC_ARM_REG_R0)

    def cards():
        b = bytes(mu.mem_read(THIS + 0x104, 48 * CARD))
        return [b[i * CARD:(i + 1) * CARD] for i in range(48)]

    def mark_all():
        for i, c in enumerate(cards()):
            if struct.unpack_from("<H", c, 2)[0]:
                mu.mem_write(THIS + 0x104 + i * CARD + 0x52, bytes([c[0x52] | 2]))
    bad = 0
    if call(caller + 0x100) != 0 or any(any(c) for c in cards()):
        bad += 1
    seen = []
    for step in range(n):
        if call(caller + 4) != 1:
            bad += 1
            break
        pend = [c for c in cards() if struct.unpack_from("<H", c, 2)[0] and not c[0x52] & 2]
        if len(pend) != 1 or pend[0] not in [table[i * CARD:(i + 1) * CARD] for i in range(n)]:
            bad += 1
            break
        if call(caller + 4) != 1 or len([c for c in cards() if struct.unpack_from("<H", c, 2)[0] and not c[0x52] & 2]) != 1:
            bad += 1
        seen.append(pend[0])
        mark_all()
    if len(set(seen)) != n:
        bad += 1
    if call(caller + 4) != 0:
        bad += 1
    flags = bytes(mu.mem_read(THIS + 4, 0x100))
    bits = [i for i in range(2048) if flags[i >> 3] >> (i & 7) & 1]
    if bits != list(range(0x700, 0x700 + n)):
        bad += 1
    used = sum(1 for c in cards() if struct.unpack_from("<H", c, 2)[0])
    order = [table.index(c) // CARD for c in seen]
    print(k, "cards", n, "delivered", len(set(seen)), "album", used, "first order", order[:8], "bad", bad)
    return bad


if __name__ == "__main__":
    w = sys.argv[1]
    sys.exit(1 if sum(run(w, k) for k in sys.argv[2].split(",")) else 0)
