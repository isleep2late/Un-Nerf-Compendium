#!/usr/bin/env python3
import struct
import sys

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

import pce6

CAVE, SAVE, SITE, STOP, STACK = 0x680000, 0x800000, 0x900000, 0x910000, 0xA00000


def ips_apply(src, ips):
    out = bytearray(src)
    if ips[:5] != b"PATCH":
        raise ValueError("not IPS")
    i = 5
    while ips[i:i + 3] != b"EOF" or i + 3 != len(ips):
        o = int.from_bytes(ips[i:i + 3], "big")
        n = int.from_bytes(ips[i + 3:i + 5], "big")
        i += 5
        if n:
            d = ips[i:i + n]
            i += n
        else:
            n = int.from_bytes(ips[i:i + 2], "big")
            d = ips[i + 2:i + 3] * n
            i += 3
        if o + n > len(out):
            out += bytes(o + n - len(out))
        out[o:o + n] = d
    return bytes(out)


def run(game, code_path, rng, ips_path=None):
    clean = open(code_path, "rb").read()
    if ips_path:
        out = ips_apply(clean, open(ips_path, "rb").read())
        import cards6
        rows = cards6.select(game)
        S0 = pce6.locate(clean, rng)
        w = struct.unpack_from("<I", out, S0["count"] - pce6.BASE)[0]
        cave = S0["count"] + 8 + ((((w & 0xFFFFFF) ^ 0x800000) - 0x800000) << 2)
        want = pce6.blob(game, cave, S0)[0]
        if w >> 24 != 0xEA or out[cave - pce6.BASE:cave - pce6.BASE + len(want)] != want:
            print("the built code does not hold the PCEVENTS cave and table")
            return 1
        info = dict(cave="0x%X" % cave, built=ips_path)
        out = out + bytes(0x700000 - len(out))
    else:
        img = bytearray(clean) + bytes(0x700000 - len(clean))
        out, info, rows = pce6.apply(game, clean, bytes(img), CAVE, CAVE - pce6.BASE, 0x40000, rng)
    S = pce6.locate(clean, rng)
    mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    mu.mem_map(0x100000, 0x700000)
    mu.mem_write(0x100000, out)
    mu.mem_map(SAVE, 0x10000)
    mu.mem_map(SITE, 0x20000)
    mu.mem_map(STACK - 0x10000, 0x10000)
    mu.mem_write(SITE, struct.pack("<4I", 0xE2806B65, 0xE2866058, 0, 0))
    state = dict(rand=0)

    def hook(u, addr, size, _):
        if addr == S["rand"]:
            n = u.reg_read(UC_ARM_REG_R0)
            u.reg_write(UC_ARM_REG_R0, state["rand"] % n if state["rand"] < 0xFFFFFFF0 else n + 5)
            u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))

    mu.hook_add(UC_HOOK_CODE, hook, begin=S["rand"], end=S["rand"])

    def count(lr=SITE + 16):
        mu.reg_write(UC_ARM_REG_R0, SAVE)
        mu.reg_write(UC_ARM_REG_SP, STACK - 0x100)
        mu.mem_write(STOP, struct.pack("<I", 0xE1A00000) * 4)
        if lr != SITE + 16:
            mu.mem_write(lr - 16, struct.pack("<4I", 1, 2, 3, 4))
        mu.reg_write(UC_ARM_REG_LR, lr)
        mu.emu_start(S["count"], lr, count=200000)
        return mu.reg_read(UC_ARM_REG_R0)

    def card(i):
        return bytes(mu.mem_read(SAVE + 0x104 + 0x108 * i, 0x108))

    def flags():
        return bytes(mu.mem_read(SAVE + 4, 0x100))

    def bit(f, i):
        return f[i >> 3] >> (i & 7) & 1

    def use(i):
        c = bytearray(card(i))
        c[0x52] |= 2
        mu.mem_write(SAVE + 0x104 + 0x108 * i, bytes(c))

    bad = 0
    n = len(rows)
    raws = {r[2]: k for k, r in enumerate(rows)}
    if count(SITE + 0x100) != 0 or any(flags()) or any(card(0)):
        bad += 1
        print("other caller changed the save")
    got = []
    for step in range(n + 3):
        state["rand"] = (step * 7919) if step % 5 else 0xFFFFFFFF
        c = count()
        slot = min(step, 23)
        if step < n:
            k = raws.get(card(slot))
            if k is None or c != min(step + 1, 24):
                bad += 1
                print("step", step, "no card", c)
                continue
            got.append(k)
            f = flags()
            if not bit(f, rows[k][1]) or not bit(f, rows[k][0].id):
                bad += 1
                print("step", step, "flag not set")
            c2 = count()
            if card(slot) != rows[k][2] or c2 != c:
                bad += 1
                print("step", step, "pending card replaced")
            use(slot)
        else:
            if c != min(n, 24) or card(23)[0x52] & 2 == 0:
                bad += 1
                print("step", step, "injected after the list ran out")
    if sorted(got) != list(range(n)):
        bad += 1
        print("cards given", len(set(got)), "of", n)
    print(game, "cards", n, "given once each", len(set(got)), "bad", bad, info)
    return bad


if __name__ == "__main__":
    sys.exit(1 if run(sys.argv[1], sys.argv[2], int(sys.argv[3], 16), sys.argv[4] if len(sys.argv) > 4 else None) else 0)
