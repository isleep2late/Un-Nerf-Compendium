import os
import struct
import sys

HERE = '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/q7blocks/../swsh-mod/tools'
sys.path.insert(0, HERE)
import amxtool_shim
from swshamx import fnv1_32, Amx

OPS = amxtool_shim.ops()
NAMES = {v: k for k, v in OPS.items()}


class Halt(Exception):
    pass


def run(amx, start, natives, stub_targets, max_steps=200000, args=()):
    code = bytes(amx.code)
    data = bytearray(amx.data) + bytearray(65536)
    names = amx.native_names
    mem = {}
    stk = 1 << 40
    base = stk
    frm = 0
    pri = alt = 0
    trace = []

    def push(v):
        nonlocal stk
        stk -= 8
        mem[stk] = v

    def pop():
        nonlocal stk
        v = mem.pop(stk, 0)
        stk += 8
        return v

    for a in reversed(args):
        push(a)
    push(8 * len(args))
    push(-1)
    cip = start
    steps = 0
    while True:
        steps += 1
        if steps > max_steps:
            raise RuntimeError('too many steps')
        if cip == -1:
            break
        w = struct.unpack_from('<Q', code, cip)[0]
        op = NAMES[w & 0xFFFFFFFF]
        packed = op.endswith('_P') or '_P_' in op
        po = struct.unpack('<i', struct.pack('<I', w >> 32))[0]
        def opnd(k):
            return struct.unpack_from('<q', code, cip + 8 * k)[0]
        nxt = cip + 8
        if op == 'OP_PROC':
            push(frm)
            frm = stk
        elif op == 'OP_RETN':
            frm = pop()
            ret = pop()
            n = pop()
            stk += n
            nxt = ret
        elif op == 'OP_CALL':
            target = cip + opnd(1)
            nxt = cip + 16
            if target in stub_targets:
                n = pop()
                stk += n
                trace.append(('call-original', hex(target)))
                pri = 0
            else:
                push(nxt)
                nxt = target
        elif op == 'OP_PUSH_P_C':
            push(po)
        elif op == 'OP_PUSH_C':
            push(opnd(1)); nxt = cip + 16
        elif op == 'OP_PUSH_P_S':
            push(mem.get(frm + po, 0))
        elif op == 'OP_LOAD_P_S_PRI':
            pri = mem.get(frm + po, 0)
        elif op == 'OP_STOR_P_S_PRI':
            mem[frm + po] = pri
        elif op == 'OP_STACK_P':
            stk += po
            alt = stk
        elif op == 'OP_ADD_P_C':
            pri = pri + po
        elif op == 'OP_ZERO_PRI':
            pri = 0
        elif op == 'OP_ZERO_ALT':
            alt = 0
        elif op == 'OP_CONST_P_PRI':
            pri = po
        elif op == 'OP_EQ_P_C_PRI':
            pri = 1 if pri == po else 0
        elif op == 'OP_CONST_P_ALT':
            alt = po
        elif op == 'OP_PUSH_PRI':
            push(pri)
        elif op == 'OP_ADDR_ALT':
            alt = frm + opnd(1); nxt = cip + 16
        elif op == 'OP_FILL':
            for k in range(0, opnd(1), 8):
                mem[alt + k] = pri
            nxt = cip + 16
        elif op == 'OP_PUSH_P_ADR':
            push(frm + po)
        elif op == 'OP_ADDR_P_PRI':
            pri = frm + po
        elif op == 'OP_LOAD_I':
            pri = mem.get(pri, 0)
        elif op == 'OP_LOAD_S_BOTH':
            pri = mem.get(frm + opnd(1), 0); alt = mem.get(frm + opnd(2), 0); nxt = cip + 24
        elif op == 'OP_INC_P_S':
            mem[frm + po] = mem.get(frm + po, 0) + 1
        elif op == 'OP_ZERO_P_S':
            mem[frm + po] = 0
        elif op in ('OP_JSLESS', 'OP_JSGEQ'):
            t = cip + opnd(1)
            nxt = cip + 16
            if (op == 'OP_JSLESS' and pri < alt) or (op == 'OP_JSGEQ' and pri >= alt):
                nxt = t
        elif op == 'OP_HALT':
            nxt = cip + 16
            trace.append(('halt',))
        elif op in ('OP_JZER', 'OP_JNZ', 'OP_JUMP'):
            t = cip + opnd(1)
            nxt = cip + 16
            if op == 'OP_JUMP' or (op == 'OP_JZER' and pri == 0) or (op == 'OP_JNZ' and pri != 0):
                nxt = t
        elif op == 'OP_SYSREQ_N':
            idx, nb = opnd(1), opnd(2)
            nxt = cip + 24
            name = names[idx]
            a = [mem.get(stk + 8 * k, 0) for k in range(nb // 8)]
            stk += nb
            if hasattr(natives, 'mem'):
                natives.mem = mem
            r = natives(name, a)
            trace.append((name,) + tuple(a))
            pri = r if r is not None else 0
        else:
            raise RuntimeError('unsupported opcode in new code: %s at 0x%X' % (op, cip))
        cip = nxt
    if stk != base:
        raise RuntimeError('stack not balanced: %d' % (base - stk))
    return trace, pri


def strat(amx, addr):
    out = ''
    while True:
        c = struct.unpack_from('<q', amx.data, addr)[0]
        if c == 0:
            return out
        out += chr(c)
        addr += 8
