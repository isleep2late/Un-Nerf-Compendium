import json, os, struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE
from unicorn.arm_const import *
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from x4lib import *


def arm9_any(d):
    h = header(d)
    raw = bytes(d[h['arm9_off']:h['arm9_off'] + h['arm9_size']])
    mp = arm9_module_params(raw, h['arm9_ram'])
    if u32(raw, mp + 0x14):
        import ndspy.codeCompression as cc
        raw = cc.decompress(raw)
    return bytearray(raw), arm9_module_params(raw, h['arm9_ram'])


def ov_bytes(d, n):
    h = header(d)
    e = h['ovt9'] + 32 * n
    ovid, ram, size, bss, sinit, send, fid, flag = struct.unpack_from('<8I', d, e)
    s, en = file_span(d, fid)
    data = bytes(d[s:en])
    if flag & 0x01000000:
        import ndspy.codeCompression as cc
        data = cc.decompress(data)
    return ram, data


def itcm_image(d):
    a, mp = arm9_any(d)
    ram = header(d)['arm9_ram']
    lst = u32(a, mp) - ram
    start = u32(a, mp + 8) - ram
    dest, size, bss = struct.unpack_from('<3I', a, lst)
    return dest, bytes(a[start:start + size])


def run(d, rep):
    dest, img = itcm_image(d)
    calls = []
    stubs = {rep['addwild']['get']: 'get', rep['addwild']['set']: 'set', rep['addwild']['party_add']: 'add', rep['capture']['set_box']: 'setbox'}
    state = {}

    def mk():
        u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        u.mem_map(0x01FF8000, 0x8000)
        u.mem_write(dest, img)
        u.mem_map(0x02000000, 0x400000)
        u.mem_map(0x0B000000, 0x10000)
        for a in stubs:
            u.mem_write(a & ~1, b'\x70\x47')
        u.mem_write(0x0B000100, b'\xfe\xe7')

        def hook(uc, addr, size, _):
            k = stubs.get(addr)
            if not k:
                return
            r0, r1, r2 = uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_R1), uc.reg_read(UC_ARM_REG_R2)
            if k == 'get':
                calls.append(('get', r0, r1))
                uc.reg_write(UC_ARM_REG_R0, state['sp'] if r1 == 5 else state['met'])
            elif k == 'set':
                calls.append(('set', r0, r1, struct.unpack('<I', uc.mem_read(r2, 4))[0]))
            elif k == 'add':
                calls.append(('add', r0, r1))
                uc.reg_write(UC_ARM_REG_R0, 0x55)
            elif k == 'setbox':
                calls.append(('setbox', r0, r1, r2))
        u.hook_add(UC_HOOK_CODE, hook)
        return u

    def call(fn, args, sp, met):
        calls.clear()
        state.update(sp=sp, met=met)
        u = mk()
        for r, v in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2), args):
            u.reg_write(r, v)
        u.reg_write(UC_ARM_REG_SP, 0x02300000)
        u.reg_write(UC_ARM_REG_LR, 0x0B000101)
        u.emu_start(fn | 1, 0x0B000100, count=2000)
        return list(calls), u.reg_read(UC_ARM_REG_R0)
    met = rep['met']
    bad = 0
    origin = {int(k): v for k, v in rep['origin'].items()}
    for s in range(1, 494):
        c, ret = call(rep['x4_add'], (0x02100000, 0x02200000), s, 0)
        want = [('get', 0x02200000, 5)] + ([('set', 0x02200000, met, origin[s])] if s in origin else []) + [('add', 0x02100000, 0x02200000)]
        if c != want or ret != 0x55:
            bad += 1
            print('x4_add', s, c, ret)
    for v in range(0, 16):
        c, _ = call(rep['x4_cap'], (0x02200000, met, 0x02010000), 0, v)
        want = [('get', 0x02200000, met)] + ([] if 7 <= v <= 12 else [('setbox', 0x02200000, met, 0x02010000)])
        if c != want:
            bad += 1
            print('x4_cap', v, c)
    a, mp = arm9_any(d)
    ram = header(d)['arm9_ram']
    if bl_target(a, rep['capture']['site'] - ram, ram) != rep['x4_cap']:
        bad += 1
        print('capture BL not to x4_cap')
    oram, ob = ov_bytes(d, rep.get('ov', 6))
    if bl_target(ob, rep['addwild']['site'] - oram, oram) != rep['x4_add']:
        bad += 1
        print('AddWildMonToParty BL not to x4_add')
    return bad


if __name__ == '__main__':
    tot = 0
    for rom, js in zip(sys.argv[1::2], sys.argv[2::2]):
        d = bytearray(open(rom, 'rb').read())
        rep = json.load(open(js))
        b = run(d, rep)
        print(rom, 'species 1-493 and MET_GAME 0-15 checked, bad', b)
        tot += b
    sys.exit(1 if tot else 0)
