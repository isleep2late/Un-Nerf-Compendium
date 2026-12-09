import sys, os, json, struct
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm64_const import *
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), 'w5-live-l2', 'tools'))
import build_core as BC

POS = [0,1,2,3, 0,1,3,2, 0,2,1,3, 0,3,1,2, 0,2,3,1, 0,3,2,1, 1,0,2,3, 1,0,3,2, 2,0,1,3, 3,0,1,2, 2,0,3,1, 3,0,2,1, 1,2,0,3, 1,3,0,2, 2,1,0,3, 3,1,0,2, 2,3,0,1, 3,2,0,1, 1,2,3,0, 1,3,2,0, 2,1,3,0, 3,1,2,0, 2,3,1,0, 3,2,1,0, 0,1,2,3, 0,1,3,2, 0,2,1,3, 0,3,1,2, 0,2,3,1, 0,3,2,1, 1,0,2,3, 1,0,3,2]


def crypt(d, seed):
    d = bytearray(d)
    for i in range(0, len(d) - 1, 2):
        seed = (seed * 0x41C64E6D + 0x6073) & 0xFFFFFFFF
        d[i] ^= (seed >> 16) & 0xFF
        d[i + 1] ^= (seed >> 24) & 0xFF
    return bytes(d)


def decrypt(e):
    ec = struct.unpack_from('<I', e)[0]
    t = e[:8] + crypt(e[8:0xE8], ec) + crypt(e[0xE8:0x104], ec)
    sv = (ec >> 13) & 31
    body = b''.join(t[8 + 0x38 * POS[sv * 4 + b]:8 + 0x38 * POS[sv * 4 + b] + 0x38] for b in range(4))
    d = t[:8] + body + t[0xE8:]
    ok = struct.unpack_from('<H', d, 6)[0] == sum(struct.unpack_from('<112H', d, 8)) & 0xFFFF
    return d, ok


def run(game, core, data):
    f = json.load(open(os.path.join(core, game, 'facts.json')))
    cfg = open(os.path.join(core, game, 'cfg.h')).read()
    D = {l.split()[1]: l.split()[2] for l in cfg.splitlines() if l.startswith('#define EV_') and len(l.split()) == 3}
    E = {k: int(v.rstrip('ULL'), 16) for k, v in D.items() if v.startswith('0x')}
    blob = open(os.path.join(core, game, 'blob.bin'), 'rb').read()
    hook = f['blob']['hook'] if isinstance(f['blob']['hook'], int) else int(f['blob']['hook'], 16)
    nh = sum(1 for h in f['hooks'])
    hev = [i for i, h in enumerate(f['hooks']) if h['name'] == 'EVENT'][0]
    tab = open(os.path.join(data, f'events_{game}.bin'), 'rb').read()
    n = struct.unpack_from('<I', tab, 8)[0]
    vec = [l.split() for l in open(os.path.join(data, f'vectors_{game}.txt'))]
    starter = bytes.fromhex(vec[10][4])
    sd, ok = decrypt(starter)
    assert ok
    MB, MOD, HEAP, STK = 0x10000000, 0x30000000, 0x40000000, 0x50000000
    mu = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
    mu.mem_map(MB, 0x1800000); mu.mem_map(MOD, 0x10000); mu.mem_map(HEAP, 0x100000); mu.mem_map(STK, 0x100000)
    mu.mem_map(0x60000000, 0x100000)
    mu.mem_write(MOD, blob)
    mu.reg_write(UC_ARM64_REG_CPACR_EL1, 0x300000)
    GMP, GM, GD, CONT, WORK, CELL, OUT, OUTCP, SEED = [HEAP + k * 0x200 for k in range(9)]
    STOR = 0x60000000
    HDR = HEAP + 0x2000
    START = HEAP + 0x3000
    CPS = HEAP + 0x10000
    q = lambda a, v: mu.mem_write(a, struct.pack('<Q', v))
    q(MB + E['EV_GOT'], GMP); q(GMP, GM); q(GM + E['EV_GD'], GD); q(GD + E['EV_CONT'], CONT)
    q(GM + 0xA0, SEED); q(SEED, 0x1234567890ABCDEF); q(SEED + 8, 0x0FEDCBA987654321)
    ZK = HEAP + 0x40000
    q(CONT + E['EV_ZUKANOBJ'], ZK)
    q(CONT + E['EV_WORKOBJ'], WORK); q(CONT + E['EV_STOROBJ'], STOR); q(STOR + E['EV_HDR'], HDR)
    for i in range(1000):
        q(STOR + E['EV_SLOTS'] + 8 * i, CPS + 0x10 * i)
    mu.mem_write(START, starter)

    tramp = [0x1700000]
    def stub(addr, text):
        at = tramp[0]; tramp[0] += 0x400
        mu.mem_write(MB + at, BC.asm(text))
        mu.mem_write(MB + addr, struct.pack('<I', BC.enc_b(addr, at)))
    def mov(r, v):
        return '\n'.join([f'movz {r}, #{(v >> 0) & 0xFFFF}'] + [f'movk {r}, #{(v >> s) & 0xFFFF}, lsl #{s}' for s in (16, 32, 48)])
    stub(E['EV_GETWORK'], mov('x9', CELL) + f'\n{mov("x10", E["EV_WORKHASH"])}\ncmp x1, x10\nb.ne 1f\nldr w0, [x9]\nret\n1: mov w0, #0x7777\nret\n')
    stub(E['EV_SETWORK'], mov('x9', CELL) + f'\n{mov("x10", E["EV_WORKHASH"])}\ncmp x1, x10\nb.ne 1f\nstr w2, [x9]\n1: ret\n')
    stub(E['EV_SER'], mov('x9', START) + '\nmov x10, #0\n1: ldrb w11, [x9, x10]\nstrb w11, [x1, x10]\nadd x10, x10, #1\ncmp x10, #0x104\nb.ne 1b\nret\n')
    stub(E['EV_DESER'], mov('x9', OUT) + '\n' + mov('x12', OUTCP) + '\nstr x0, [x12]\nmov x10, #0\n1: ldrb w11, [x1, x10]\nstrb w11, [x9, x10]\nadd x10, x10, #1\ncmp x10, #0x104\nb.ne 1b\nret\n')

    def call(count, starter_idx=0):
        mu.mem_write(HDR + 0x54, struct.pack('<7HH', 0, 1001, 1001, 1001, 1001, 1001, starter_idx, count))
        mu.mem_write(OUT, bytes(0x104)); q(OUTCP, 0)
        mu.reg_write(UC_ARM64_REG_SP, STK + 0xF0000)
        mu.reg_write(UC_ARM64_REG_X0, hev); mu.reg_write(UC_ARM64_REG_X1, 1); mu.reg_write(UC_ARM64_REG_X2, MB)
        mu.reg_write(UC_ARM64_REG_X3, STK + 0xF8000); mu.reg_write(UC_ARM64_REG_X4, MOD); mu.reg_write(UC_ARM64_REG_X5, 0)
        mu.reg_write(UC_ARM64_REG_X30, 0x60000000 + 0x80000)
        mu.mem_write(0x60080000, b'\x00\x00\x00\xd4')
        seen_pc = set()
        mu.hook_add(UC_HOOK_CODE, lambda uc, a, s, u: seen_pc.add(a), begin=MB, end=MB + 0x1800000) if DEBUG else None
        mu.emu_start(MOD + hook, 0x60080000, count=5_000_000)
        if DEBUG: print('pc', hex(mu.reg_read(UC_ARM64_REG_PC)), 'main pcs', sorted(hex(x - MB) for x in seen_pc)[:20])
        cnt = struct.unpack_from('<H', mu.mem_read(HDR + 0x62, 2))[0]
        return cnt, bytes(mu.mem_read(OUT, 0x104)), struct.unpack('<Q', mu.mem_read(OUTCP, 8))[0], struct.unpack('<I', mu.mem_read(CELL, 4))[0]

    res = {'game': game, 'events': n, 'given': [], 'errors': []}
    mu.mem_write(CELL, b'\0' * 4)
    seen = set(); count = 1
    for k in range(n + 2):
        cnt, out, cp, cell = call(count)
        if k >= n:
            if cnt != count or cp: res['errors'].append(f'call {k}: gave after all received')
            continue
        if cnt != count + 1 or cp != CPS + 0x10 * count:
            res['errors'].append(f'call {k}: count {cnt} cp {hex(cp)}'); continue
        d, ok = decrypt(out)
        sp = struct.unpack_from('<H', d, 8)[0]
        bit = [i for i in range(n) if (cell >> i) & 1 and i not in seen]
        if not ok or len(bit) != 1: res['errors'].append(f'call {k}: ok {ok} bits {bit}'); continue
        i = bit[0]; seen.add(i)
        rec = tab[16 + 0x1A0 * i:16 + 0x1A0 * (i + 1)]
        if sp != struct.unpack_from('<H', rec, 2)[0]: res['errors'].append(f'call {k}: species {sp}')
        player = rec[0] & 1
        nm = d[0xB0:0xCA] if player else d[0x78:0x92]
        if nm != sd[0xB0:0xCA]: res['errors'].append(f'call {k}: trainer name')
        if player and d[0x0C:0x10] != sd[0x0C:0x10]: res['errors'].append(f'call {k}: id')
        if not player and d[0x93] != 1: res['errors'].append(f'call {k}: handler')
        zd = bytes(mu.mem_read(ZK + E['EV_ZUKAN_DATA'], E['EV_ZUKAN_SIZE']))
        for e in range(struct.unpack_from('<H', rec, 0x110)[0]):
            o, mk = struct.unpack_from('<HB', rec, 0x112 + 4 * e)
            if zd[o] & mk != mk: res['errors'].append(f'call {k}: dex bit {o:x}')
        res['given'].append(i)
        open(os.path.join(OUTDIR, f'{game}_{k:02d}.pb7'), 'wb').write(d)
        count += 1
    mu.mem_write(CELL, b'\0' * 4)
    cnt, out, cp, cell = call(1000)
    if cnt != 1000 or cp or cell: res['errors'].append('full storage: changed')
    cnt, out, cp, cell = call(5, starter_idx=1001)
    mu.mem_write(HDR + 0x54, struct.pack('<H', 1001))
    res['all_once'] = sorted(res['given']) == list(range(n))
    return res


OUTDIR = sys.argv[3]
DEBUG = os.environ.get('EMU_DEBUG')
os.makedirs(OUTDIR, exist_ok=True)
allok = True
for g in ('lgp', 'lge'):
    r = run(g, sys.argv[1], sys.argv[2])
    print(g, 'events', r['events'], 'given', len(r['given']), 'each once', r['all_once'], 'errors', r['errors'][:5])
    allok &= r['all_once'] and not r['errors']
print('EMU', 'PASS' if allok else 'FAIL')
sys.exit(0 if allok else 1)
