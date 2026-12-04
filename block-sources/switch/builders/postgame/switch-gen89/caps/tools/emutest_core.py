import sys, os, struct, json, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM
from unicorn.arm64_const import *
import mkrecipe, apply, reloc
game, specname = sys.argv[1], sys.argv[2]
img, segs, bid = mkrecipe.image(game)
rows = apply.rows(f'{mkrecipe.ROOT}/recipes/{game}', ['LEVEL255'])
pimg = apply.apply(img, rows)
core = int([r for r in rows if r['asm'] == 'growth core routine'][0]['addr'], 16)
spec = importlib.import_module(specname).spec(game)
base = spec['base']
if base != game:
    bimg, bsegs, _ = mkrecipe.image(base)
    mapa = lambda a: reloc.find(bimg, bsegs[0][1], img, segs[0][1], a)
else:
    mapa = lambda a: a
size = (len(pimg) + 0xFFFFF) & ~0xFFFFF
mu = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
mu.mem_map(0, size + 0x200000); mu.mem_write(0, bytes(pimg))
ROW = size + 0x1000; STACK = size + 0x1F0000; STOP = size + 0x100
tables = [struct.unpack('<101I', open(f'{mkrecipe.EXT}/sword/romfs/bin/pml/grow_table/grow_{i:02d}.bin','rb').read()) for i in range(6)]
fml = {0:lambda n:n**3,1:lambda n:n**3*(160-min(n,120))//100,2:lambda n:n**3*(n//2+32)//50,3:lambda n:6*n**3//5-15*n*n+100*n-140,4:lambda n:4*n**3//5,5:lambda n:5*n**3//4}
def want(c, n):
    n = min(n & 0xffff, 255)
    return tables[c][n] if n <= 100 else fml[c](n)
R = lambda k: UC_ARM64_REG_X0 + k if k <= 28 else {29: UC_ARM64_REG_X29, 30: UC_ARM64_REG_X30}[k]
errs = checks = 0
for c in range(6):
    mu.mem_write(ROW, struct.pack('<101I', *tables[c]))
    for n in list(range(0, 256)) + [256, 300, 0x1ff]:
        mu.reg_write(UC_ARM64_REG_X0, ROW); mu.reg_write(UC_ARM64_REG_X1, n)
        mu.reg_write(UC_ARM64_REG_SP, STACK); mu.reg_write(UC_ARM64_REG_LR, STOP)
        mu.emu_start(core, STOP, count=500)
        g = mu.reg_read(UC_ARM64_REG_X0) & 0xFFFFFFFF; checks += 1
        if g != want(c, n): errs += 1; print('core', c, n, g, want(c, n))
    for (site, d, r, l) in spec['core']:
        s = mapa(site)
        for n in (1, 50, 100, 101, 150, 255):
            for k in range(29): mu.reg_write(R(k), 0x1111 * (k + 1))
            mu.reg_write(R(r), ROW)
            if l is not None: mu.reg_write(R(l), n)
            mu.reg_write(UC_ARM64_REG_SP, STACK); mu.reg_write(UC_ARM64_REG_X30, 0xABCD0)
            mu.emu_start(s, s + 4, count=500)
            g = mu.reg_read(R(d)) & 0xFFFFFFFF; checks += 1
            exp = want(c, n if l is not None else 255)
            ok = g == exp and mu.reg_read(UC_ARM64_REG_SP) == STACK and mu.reg_read(UC_ARM64_REG_X30) == 0xABCD0
            for k in list(range(0, 15)) + [r] + ([l] if l is not None else []):
                if k == d: continue
                v = mu.reg_read(R(k)); e = ROW if k == r else (n if k == l else 0x1111 * (k + 1))
                if v != e: ok = False
            if not ok: errs += 1; print('stub', hex(s), c, n, g, exp)
print(f'{game} core={core:#x} stubs={len(spec["core"])} checks={checks} errors={errs}')
sys.exit(1 if errs else 0)
