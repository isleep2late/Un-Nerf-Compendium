#!/usr/bin/env python3
"""UNTESTED DRAFT (2026-12-03, lane Q2). Host check of a Thumb entry hook under unicorn.
check(rom, clean, addr, n, target, orig): (1) from the patched entry with r0-r3 = four markers, execution reaches `target`
with r0-r3, lr, sp and the stack at and above sp unchanged (the hook keeps all four argument registers); (2) the trampoline `orig` runs the
displaced instructions and lands on addr + n with the same registers and stack as running the clean ROM's first n bytes."""
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R12

GBA = 0x08000000
REGS = [UC_ARM_REG_R0 + i for i in range(13)] + [UC_ARM_REG_LR]
MARK = [0x11111145, 0x222222B1, 0x33333387, 0x444444F3]
SP0 = 0x03007E00


def _emu(rom):
    u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    u.mem_map(GBA, 0x02000000)
    u.mem_write(GBA, bytes(rom))
    u.mem_map(0x02000000, 0x40000)
    u.mem_map(0x03000000, 0x8000)
    return u


def _run(rom, start, stop, regs):
    u = _emu(rom)
    for r, v in zip(REGS, regs):
        u.reg_write(r, v)
    u.reg_write(UC_ARM_REG_SP, SP0)
    u.mem_write(SP0 - 0x100, bytes(range(0x100)) + bytes(range(0x40)))
    hit = {}

    def code(uc, a, size, _):
        if a == stop & ~1:
            hit["pc"] = a
            uc.emu_stop()
    u.hook_add(UC_HOOK_CODE, code)
    try:
        u.emu_start(start | 1, GBA + 0x2000000 - 2, count=64)
    except Exception as e:
        return None, str(e)
    if "pc" not in hit:
        return None, "did not reach 0x%08X (pc 0x%08X)" % (stop, u.reg_read(UC_ARM_REG_PC))
    st = [u.reg_read(r) for r in REGS] + [u.reg_read(UC_ARM_REG_SP)]
    return (st, bytes(u.mem_read(SP0 - 0x100, 0x140))), ""


def check(rom, clean, addr, n, target, orig):
    regs = MARK + [0x55555555 + i for i in range(9)] + [0x08000201]
    a, err = _run(rom, addr, target, regs)
    if a is None:
        return False, "entry: " + err
    st, stack = a
    ok1 = st[0:4] == MARK and st[-1] == SP0 and stack[0x100:] == bytes(range(0x40)) and st[13] == regs[13]
    t, err = _run(rom, orig, addr + n, regs)
    c, err2 = _run(clean, addr, addr + n, regs)
    if t is None or c is None:
        return False, "trampoline: %s %s" % (err, err2)
    keep = [i for i in range(len(REGS)) if REGS[i] != UC_ARM_REG_R12]
    lo = c[0][-1] - (SP0 - 0x100)
    ok2 = [t[0][i] for i in keep] + [t[0][-1]] == [c[0][i] for i in keep] + [c[0][-1]] and 0 <= lo and t[1][lo:] == c[1][lo:]
    return ok1 and ok2, "entry keeps r0-r3/sp/lr/stack: %s; trampoline = clean prologue (regs but ip, sp, stack): %s" % (ok1, ok2)


def entry_only(rom, addr):
    """negative control for an 8/10-byte 'ldr r3; bx r3' hook: follow its literal and report whether r0-r3 survive."""
    import struct
    A = addr & ~1
    k = 4 if A % 4 == 0 else 6
    target = struct.unpack_from("<I", rom, A - GBA + k)[0] & ~1
    regs = MARK + [0x55555555 + i for i in range(9)] + [0x08000201]
    a, err = _run(rom, A, target, regs)
    if a is None:
        return False, "entry: " + err
    st, stack = a
    ok = st[0:4] == MARK and st[-1] == SP0
    return ok, "entry to 0x%08X keeps r0-r3: %s (r3 = 0x%08X)" % (target, ok, st[3])
