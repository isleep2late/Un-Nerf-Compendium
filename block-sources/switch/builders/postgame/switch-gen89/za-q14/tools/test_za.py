"""test_za <build folder>: host gate for the Z-A blocks (no game run). Retail instruction per row; IPS32 on a copy
equals the rows; unicorn: the growth-row reader for every curve and level 0..300, the level-from-experience loop
(GetMinExp hooked to the same curve) at every boundary, the core EV clamp for totals around the limits."""
import sys, os, json, struct, capstone
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import zabuild as Z
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm64_const import *
OUT = sys.argv[1]; res = {'checks': 0, 'fail': []}
def ok(c, m):
    res['checks'] += 1
    if not c: res['fail'].append(m)
img, segs, bid = Z.image(); md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
WANT = {'#0xff': ('#0x64',), '#0x5e8': ('#0x1fe',), '#0x5e7': ('#0x1fd',), '#0x5e9': ('#0x1ff',)}
pat = bytearray(img); allrows = []
for b in Z.ZB.ORDER:
    ip = os.path.join(OUT, 'atmosphere/exefs_patches', Z.ZB.EXEFS_FOLDER[b], bid + '.ips')
    if not os.path.exists(ip): continue
    pat = Z.ipsapply.apply_ips32(pat, open(ip, 'rb').read()); rr, _ = Z.rows(b); allrows += rr
    for a, t in Z.ZB.CODE[b]:
        r = next(md.disasm(img[a:a + 4], a)); n = next(md.disasm(bytes(pat[a:a + 4]), a))
        imm = t.split(',')[-1].strip()
        ok(r.mnemonic == n.mnemonic and r.op_str.replace(WANT[imm][0], imm) == n.op_str, f'{a:#x}: {r.mnemonic} {r.op_str} -> {n.mnemonic} {n.op_str}')
for r in allrows:
    ok(bytes(pat[r['addr']:r['addr'] + len(r['patched']) // 2]).hex() == r['patched'], f'row {r["addr"]:#x}')
ok(sum(1 for x, y in zip(img, pat) if x != y) <= sum(len(r['patched']) // 2 for r in allrows), 'stray bytes')

def F(c, n):
    if c == 'mf': return n ** 3
    if c == 'er': return n ** 3 * (160 - min(n, 120)) // 100 if n > 50 else None
    if c == 'fl': return n ** 3 * (n // 2 + 32) // 50 if n > 36 else None
    if c == 'ms': return 6 * n ** 3 // 5 - 15 * n * n + 100 * n - 140
    if c == 'fa': return 4 * n ** 3 // 5
    if c == 'sl': return 5 * n ** 3 // 4
def table(c):
    t = [0]
    for n in range(1, 101):
        if c == 'er' and n <= 50: v = n ** 3 * (100 - n) // 50
        elif c == 'er' and n <= 68: v = n ** 3 * (150 - n) // 100
        elif c == 'er' and n <= 98: v = n ** 3 * ((1911 - 10 * n) // 3) // 500
        elif c == 'fl' and n <= 15: v = n ** 3 * ((n + 1) // 3 + 24) // 50
        elif c == 'fl' and n <= 36: v = n ** 3 * (n + 14) // 50
        else: v = F(c, n)
        t.append(max(v, 0) if n > 1 else 0)
    return t
CURVES = ['mf', 'er', 'fl', 'ms', 'fa', 'sl']
T = {c: table(c) for c in CURVES}
for c, v in (('mf', 1000000), ('er', 600000), ('fl', 1640000), ('ms', 1059860), ('fa', 800000), ('sl', 1250000)): ok(T[c][100] == v, 'table ' + c)
def expect(c, n, patched):
    n = min(n, 255 if patched else 100)
    return T[c][n] if n <= 100 else F(c, n)

def mk(code):
    mu = Uc(UC_ARCH_ARM64, UC_MODE_ARM); size = (len(code) + 0xFFFF) & ~0xFFFF
    mu.mem_map(0, size); mu.mem_write(0, bytes(code)); mu.mem_map(0x70000000, 0x200000); return mu
D = 0x70000000; SENT = 0x7FFFF000
def grow(mu, curve, level):
    B = D + 0x1000; Tb = B + 0x10; VT = Tb - 0x20; rows = Tb + 0x40
    mu.mem_write(B, struct.pack('<I', 0x10)); mu.mem_write(Tb, struct.pack('<i', 0x20)); mu.mem_write(VT, struct.pack('<HHH', 8, 0, 0x40))
    for k, c in enumerate(CURVES): mu.mem_write(rows + k * 0x194, b''.join(struct.pack('<I', v) for v in T[c]))
    sp = D + 0x100000; mu.mem_write(sp, struct.pack('<QQ', 0, SENT)); mu.mem_write(D, struct.pack('<I', 0x10))
    mu.reg_write(UC_ARM64_REG_SP, sp); mu.reg_write(UC_ARM64_REG_X0, B); mu.reg_write(UC_ARM64_REG_X20, level); mu.reg_write(UC_ARM64_REG_X19, curve)
    mu.mem_map(SENT & ~0xFFF, 0x1000) if not getattr(mu, '_s', 0) else None; mu._s = 1
    mu.emu_start(0xCF60E0, SENT, count=400); return mu.reg_read(UC_ARM64_REG_X0) & 0xFFFFFFFF
n = 0
L = os.path.exists(os.path.join(OUT, 'atmosphere/exefs_patches/is2l-unc-level255'))
for tag, code, P in (('retail', img, False), ('patched', pat, True)):
    if tag == 'patched' and not L: break
    mu = mk(code)
    for k, c in enumerate(CURVES):
        for lv in list(range(0, 301)):
            got = grow(mu, k, lv); ok(got == expect(c, lv, P), f'{tag} grow {c} {lv}: {got} != {expect(c, lv, P)}'); n += 1
res['grow_runs'] = n
def calc(mu, c, exp, P):
    st = {'c': c, 'P': P}
    def hook(m, addr, size, u):
        if addr == 0x90509C:
            lv = m.reg_read(UC_ARM64_REG_X2) & 0xFF
            m.reg_write(UC_ARM64_REG_X0, expect(st['c'], lv, st['P'])); m.reg_write(UC_ARM64_REG_PC, m.reg_read(UC_ARM64_REG_X30))
    if not getattr(mu, '_h', 0): mu.hook_add(UC_HOOK_CODE, hook, begin=0x90509C, end=0x90509C); mu._h = st
    mu._h.update(st)
    sp = D + 0x100000; mu.reg_write(UC_ARM64_REG_SP, sp); mu.reg_write(UC_ARM64_REG_X30, SENT)
    mu.reg_write(UC_ARM64_REG_X0, 1); mu.reg_write(UC_ARM64_REG_X1, 0); mu.reg_write(UC_ARM64_REG_X2, exp)
    mu.emu_start(0xD19FD0, SENT, count=20000); return mu.reg_read(UC_ARM64_REG_X0) & 0xFFFFFFFF
n = 0
for tag, code, P in (('retail', img, False), ('patched', pat, True)):
    if tag == 'patched' and not L: break
    mu = mk(code)
    try: mu.mem_map(SENT & ~0xFFF, 0x1000)
    except Exception: pass
    for c in CURVES:
        top = 255 if P else 100
        for lv in range(2, top + 1):
            e = expect(c, lv, P)
            for x in (e, e + 1):
                if lv < top and x >= expect(c, lv + 1, P): continue
                got = calc(mu, c, x, P); ok(got == lv, f'{tag} calc {c} exp {x}: {got} != {lv}'); n += 1
            if lv > 2:
                got = calc(mu, c, e - 1, P); ok(got == lv - 1, f'{tag} calc {c} exp {e - 1}: {got} != {lv - 1}'); n += 1
        if not P: got = calc(mu, c, F(c, 200), P); ok(got == 100, f'retail calc stays 100'); n += 1
res['calc_runs'] = n
if os.path.exists(os.path.join(OUT, 'atmosphere/exefs_patches/is2l-unc-evtotal')):
    for tag, code, lim in (('retail', img, 510), ('patched', pat, 1512)):
        mu = mk(code)
        for tot in (0, 300, 509, 510, 511, 600, 1000, 1511, 1512, 1513):
            for gain in (0, 4, 10, 252):
                regs = [UC_ARM64_REG_X26, UC_ARM64_REG_X21, UC_ARM64_REG_X22, UC_ARM64_REG_X23, UC_ARM64_REG_X24, UC_ARM64_REG_X25, UC_ARM64_REG_X0]
                parts = [tot // 7] * 6 + [tot - 6 * (tot // 7)]
                for r, v in zip(regs, parts): mu.reg_write(r, v)
                mu.reg_write(UC_ARM64_REG_X19, gain); mu.emu_start(0xCFF298, 0xCFF2BC, count=20)
                got = mu.reg_read(UC_ARM64_REG_X19) & 0xFFFFFFFF; want = (gain - max(0, tot - lim)) & 0xFFFFFFFF
                ok(got == want, f'{tag} ev clamp tot {tot} gain {gain}: {got} != {want}')
res['fail_count'] = len(res['fail']); res['fail'] = res['fail'][:20]
print(json.dumps(res, indent=1))
