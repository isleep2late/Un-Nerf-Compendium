import json
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from g4lib import *
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE, UC_HOOK_MEM_UNMAPPED
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC

import ndspy.codeCompression as cc


def itcm_code(d):
    h = header(d)
    a = bytes(d[h['arm9_off']:h['arm9_off'] + h['arm9_size']])
    k = a.find(bytes.fromhex('2106c0dedec00621'))
    mp = k - 0x1C
    if u32(a, mp + 0x14):
        a = cc.decompress(a)
        k = a.find(bytes.fromhex('2106c0dedec00621'))
        mp = k - 0x1C
    ram = h['arm9_ram']
    lst = u32(a, mp) - ram
    start = u32(a, mp + 8) - ram
    dest, size, bss = struct.unpack_from('<3I', a, lst)
    assert dest == ITCM
    return a[start:start + size], a, ram


def main():
    d = open(sys.argv[1], 'rb').read()
    rep = json.load(open(sys.argv[2]))['native']
    itcm, a, ram = itcm_code(d)
    cave = int(rep['cave'], 16)
    task = int(rep['task'], 16)
    code = bytes.fromhex(rep['code'])
    if itcm[cave - ITCM:cave - ITCM + len(code)] != code:
        print('FAIL: ITCM does not hold the reported code')
        return 1
    lit = int(rep['literal'], 16)
    if u32(a, lit - ram) != task | 1:
        print('FAIL: task literal not redirected')
        return 1
    S = dict((k, int(v, 16)) for k, v in rep['syms'].items())
    names = dict((v, k) for k, v in S.items())
    poketch = 't4_poketch' in S
    fs_save = rep.get('fs_save', 0xC)
    res = {}

    def run(state, slot, evo_species, evo_done):
        mu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        mu.mem_map(ITCM, 0x8000)
        mu.mem_write(ITCM, itcm)
        mu.mem_map(0x02000000, 0x400000)
        mu.mem_write(0x02000000, b'\x70\x47' * 0x200000)
        H = 0x02300000
        env, fs, save = H, H + 0x100, H + 0x200
        mu.mem_write(env, struct.pack('<III', 0xDA7A, state, slot) + struct.pack('<6I', *range(0xA0, 0xA6)) + struct.pack('<II', 0x6170, 0x6171))
        mu.mem_write(fs + fs_save, struct.pack('<I', save))
        calls = []

        def hook(uc, addr, size, data):
            n = names.get(addr)
            if n is None:
                return
            r = [uc.reg_read(x) for x in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)]
            sp = uc.reg_read(UC_ARM_REG_SP)
            stack = struct.unpack('<8I', uc.mem_read(sp, 32))
            calls.append((n, r, stack))
            ret = {'t4_env': env, 't4_fs': fs, 't4_orig': 0x0, 't4_party': 0x9A27, 't4_partymon': 0x40000 + r[1],
                   't4_getvalue': 0x00DE, 't4_evotarget': evo_species, 't4_evobegin': 0xE7E7, 't4_evodone': evo_done}.get(n, 0)
            if n == 't4_orig':
                ret = 0x5A
            if n == 't4_evotarget' and evo_species:
                uc.mem_write(stack[0], struct.pack('<I', 7))
            uc.reg_write(UC_ARM_REG_R0, ret)
        mu.hook_add(UC_HOOK_CODE, hook, begin=0x02000000, end=0x023FFFFF)
        mu.mem_map(0x03000000, 0x10000)
        mu.reg_write(UC_ARM_REG_SP, 0x0300F000)
        mu.reg_write(UC_ARM_REG_LR, 0x0DEAD001)
        mu.reg_write(UC_ARM_REG_R0, 0x7A5C)
        mu.mem_map(0x0DEAD000, 0x1000)
        mu.emu_start(task | 1, 0x0DEAD000, count=4000)
        st = struct.unpack('<I', mu.mem_read(env + 4, 4))[0]
        a0 = struct.unpack('<I', mu.mem_read(env + 0xC, 4))[0]
        return mu.reg_read(UC_ARM_REG_R0), st, a0, calls

    ok = True

    def check(name, cond, info):
        nonlocal ok
        print(('ok   ' if cond else 'FAIL ') + name, info)
        ok = ok and cond

    r0, st, a0, calls = run(0, 2, 0, 0)
    seq = [c[0] for c in calls]
    check('npc trade untouched', seq == ['t4_env', 't4_orig'] and r0 == 0x5A, seq)
    r0, st, a0, calls = run(3, 2, 0, 0)
    check('npc trade state 3 untouched', [c[0] for c in calls] == ['t4_env', 't4_orig'], [c[0] for c in calls])
    r0, st, a0, calls = run(0, 0x82, 0, 0)
    seq = [c[0] for c in calls]
    fill = [c for c in calls if c[0] == 't4_fill']
    copy = [c for c in calls if c[0] == 't4_copy']
    check('self state 0: fill with slot 2, receiving := giving, no receive, state 1',
          seq == ['t4_env', 't4_fs', 't4_fill', 't4_copy'] and fill[0][1][2] == 2 and copy[0][1][:2] == [0x6170, 0x6171] and st == 1 and r0 == 0,
          (seq, st, [hex(x) for x in copy[0][1][:2]] if copy else None))
    r0, st, a0, calls = run(2, 0x82, 0, 0)
    check('self state 2 passes to the game', [c[0] for c in calls] == ['t4_env', 't4_fs', 't4_orig'], [c[0] for c in calls])
    r0, st, a0, calls = run(4, 0x83, 0, 0)
    seq = [c[0] for c in calls]
    et = [c for c in calls if c[0] == 't4_evotarget']
    check('self state 4, no evolution: trade class 1 with held item, then the game restores the map',
          seq[-1] == 't4_orig' and 't4_evobegin' not in seq and et and et[0][1][0] == 0 and et[0][1][1] == 0x40003 and et[0][1][2] == 1 and et[0][1][3] == 0xDE,
          seq)
    r0, st, a0, calls = run(4, 0x83, 65, 0)
    seq = [c[0] for c in calls]
    hc = [c for c in calls if c[0] == 't4_heapcreate']
    eb = [c for c in calls if c[0] == 't4_evobegin']
    ok_eb = False
    if eb:
        r, stack = eb[0][1], eb[0][2]
        if poketch:
            ok_eb = r[:3] == [0, 0x40003, 65] and stack[5] == 7 and stack[6] == 4 and stack[7] == 26
        else:
            ok_eb = r[:3] == [0, 0x40003, 65] and stack[4] == 7 and stack[5] == 4 and stack[6] == 26
    check('self state 4, evolution: heap 26 under 3, evolution begins on the party Pokemon with the method, waits',
          hc and hc[0][1][:3] == [3, 26, 0x30000] and ok_eb and st == 0x40 and a0 == 0xE7E7 and 't4_orig' not in seq and r0 == 0,
          (seq, st, hex(a0)))
    r0, st, a0, calls = run(0x40, 0x83, 0, 0)
    seq = [c[0] for c in calls]
    check('self evolution running: wait', seq == ['t4_env', 't4_fs', 't4_evodone'] and st == 0x40 and r0 == 0, seq)
    r0, st, a0, calls = run(0x40, 0x83, 0, 1)
    seq = [c[0] for c in calls]
    hd = [c for c in calls if c[0] == 't4_heapdestroy']
    check('self evolution done: free, destroy heap 26, state 4, the game restores the map',
          seq == ['t4_env', 't4_fs', 't4_evodone', 't4_evofree', 't4_heapdestroy', 't4_orig'] and hd[0][1][0] == 26 and st == 4,
          seq)
    print('PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
