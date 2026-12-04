# Build gate test (no game): run the patched call sites and the cave in unicorn on the patched main image.
import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__)); Q8 = os.path.dirname(HERE); W = os.path.dirname(Q8)
sys.path.insert(0, os.path.join(Q8, 'src')); sys.path.insert(0, os.path.join(W, 'q7blocks', 'tools')); sys.path.insert(0, os.path.join(W, 'caps', 'tools'))
import swsh_q8_blocks as Q
import q7build as B, apply as capply
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm64_const import *
Q.install()
fails = 0; checks = 0
def ok(c, msg):
    global fails, checks
    checks += 1
    if not c:
        fails += 1; print('FAIL', msg)
for game in ('sword', 'shield'):
    img, segs, bid = B.image(game)
    rows = B.exefs_rows(game, ['LEVEL255', 'FACILITY255'])
    p = bytearray(img)
    for b in ('LEVEL255', 'FACILITY255'):
        p = capply.apply(p, rows[b], check=True)
    f255 = {r['asm'].split(' (')[0] if 'cave' not in r['asm'] else r['asm'][:40]: r for r in rows['FACILITY255']}
    sites = [int(r['addr'], 16) for r in rows['FACILITY255'] if r['asm'].startswith('bl #0x1900fc0')]
    flat = Q._site(game, img, segs, B.image('sword')[0], B.image('sword')[1], Q.FLATTEN)
    ok(len(sites) == 2, game + ' two flatten call sites')
    for site in sites:
        for case in ('reg+data', 'no-data', 'no-reg'):
            mu = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
            size = (len(p) + 0xFFFF) & ~0xFFFF
            mu.mem_map(0, size); mu.mem_write(0, bytes(p))
            H = 0x40000000; mu.mem_map(H, 0x100000)
            flt, reg, data = H, H + 0x1000, H + 0x10000
            reg_data = bytearray(0x2400); reg_data[0x60 + 0x22EB] = 50; reg_data[0x60 + 0x22EC] = 3
            mu.mem_write(data, bytes(reg_data))
            mu.mem_write(reg + 0x180, struct.pack('<Q', data if case == 'reg+data' else 0))
            mu.mem_write(flt + 0x10, struct.pack('<Q', reg if case != 'no-reg' else 0))
            regs = {UC_ARM64_REG_X0: flt, UC_ARM64_REG_X1: H + 0x2000, UC_ARM64_REG_SP: H + 0x80000}
            for k, r in enumerate(range(UC_ARM64_REG_X19, UC_ARM64_REG_X28 + 1)): regs[r] = 0x1919 + k
            for r, v in regs.items(): mu.reg_write(r, v)
            hit = []
            def hook(uc, addr, sz, u):
                if addr == flat: hit.append(addr); uc.emu_stop()
            mu.hook_add(UC_HOOK_CODE, hook)
            mu.emu_start(site, site + 0x1000, count=64)
            ok(hit == [flat], f'{game} {hex(site)} {case} reaches flatten {hex(flat)}')
            ok(mu.reg_read(UC_ARM64_REG_LR) == site + 4, f'{game} {hex(site)} {case} returns after the call site')
            for r, v in regs.items():
                ok(mu.reg_read(r) == v, f'{game} {hex(site)} {case} reg {r} kept')
            lv, md = mu.mem_read(data + 0x60 + 0x22EB, 2)
            if case == 'reg+data':
                ok((lv, md) == (Q.FACILITY_LEVEL, Q.PLAYER_FLAT_MODE), f'{game} {case} level/mode {lv}/{md}')
            else:
                ok((lv, md) == (50, 3), f'{game} {case} untouched {lv}/{md}')
    # opponent constant
    a = int([r for r in rows['FACILITY255'] if 'Restricted Sparring opponent' in r['asm']][0]['addr'], 16)
    mu = Uc(UC_ARCH_ARM64, UC_MODE_ARM); mu.mem_map(0, (len(p) + 0xFFFF) & ~0xFFFF); mu.mem_write(0, bytes(p))
    mu.emu_start(a, a + 4); ok(mu.reg_read(UC_ARM64_REG_X8) == 255, game + ' kumite opponent level 255')
print(f'{checks} checks, {fails} FAIL')
sys.exit(1 if fails else 0)
