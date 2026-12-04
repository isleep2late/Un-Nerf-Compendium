# Unicorn test of LGPE LEVEL255 growth code (GetMinExp clamp + level-from-exp loop). UNTESTED DRAFT (is2l quant8 R8d).
import sys, os, struct, json
H = os.path.dirname(os.path.abspath(__file__)); Q = os.path.dirname(H)
sys.path.insert(0, os.path.join(Q, '..', 'caps', 'tools')); sys.path.insert(0, H); sys.path.insert(0, os.path.join(Q,'src'))
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM
from unicorn.arm64_const import *
import apply, reloc, capstone, l255build
game = sys.argv[1]; lv = sys.argv[2:] == ['LEVEL255']
img, segs, bid = l255build.image(game)
f = (lambda a: a) if game == 'lgp' else (lambda a, s=l255build.image('lgp'): reloc.find(s[0], s[1][0][1], img, segs[0][1], a))
GETMIN, CALCLV, LOADER = f(0x71fb70), f(0x738800), f(0x71fae0)
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM); md.detail = True
ins = list(md.disasm(bytes(img[GETMIN:GETMIN+0x20]), GETMIN))
adrp = [i for i in ins if i.mnemonic == 'adrp'][0]; ldr = [i for i in ins if i.mnemonic == 'ldr'][0]
add = [i for i in ins if i.mnemonic == 'add' and i.operands[0].reg == adrp.operands[0].reg]
GPTR = adrp.operands[1].imm + (add[0].operands[2].imm if add else 0) + ldr.operands[1].mem.disp
rows = json.load(open(os.path.join(Q, 'recipes', game, 'LEVEL255.json')))['rows']
pimg = apply.apply(img, rows) if lv else bytearray(img)
size = (len(pimg) + 0xFFFFF) & ~0xFFFFF
mu = Uc(UC_ARCH_ARM64, UC_MODE_ARM); mu.mem_map(0, size + 0x200000); mu.mem_write(0, bytes(pimg))
mu.mem_write(LOADER, struct.pack('<I', 0xd65f03c0))
OBJ = size + 0x1000; STACK = size + 0x1F0000; STOP = size + 0x100
mu.mem_write(GPTR, struct.pack('<Q', OBJ))
G = os.path.join(Q, '..', 'extract', game, 'romfs', 'bin', 'pokelib', 'grow_table')
tables = [struct.unpack('<101I', open(os.path.join(G, f'grow_{i:02d}.bin'), 'rb').read()[:404]) for i in range(6)]
def call(fn, *a):
    for k, v in enumerate(a): mu.reg_write(UC_ARM64_REG_X0 + k, v)
    mu.reg_write(UC_ARM64_REG_SP, STACK); mu.reg_write(UC_ARM64_REG_LR, STOP)
    mu.emu_start(fn, STOP, count=200000); return mu.reg_read(UC_ARM64_REG_X0) & 0xFFFFFFFF
fml = {0:lambda n:n**3,1:lambda n:n**3*(160-min(n,120))//100,2:lambda n:n**3*(n//2+32)//50,3:lambda n:6*n**3//5-15*n*n+100*n-140,4:lambda n:4*n**3//5,5:lambda n:5*n**3//4}
cap = 255 if lv else 100; errs = checks = 0
for c in range(6):
    mu.mem_write(OBJ, struct.pack('<QI', 0, c) + struct.pack('<101I', *tables[c]))
    exp = lambda n: tables[c][n] if n <= 100 else fml[c](n)
    for n in range(1, 256):
        g = call(GETMIN, n); w = exp(min(n, cap)); checks += 1
        if g != w: errs += 1; print('getmin', c, n, g, w) if errs < 10 else None
    for n in range(1, cap + 1):
        for e in (exp(n), exp(n) + 1, (exp(n + 1) - 1) if n < cap else exp(n) + 10**6):
            g = call(CALCLV, 1, 0, e) & 0xff; checks += 1
            if g != n: errs += 1; print('calclv', c, n, e, g) if errs < 10 else None
print(f'{game} LEVEL255={lv} checks={checks} errors={errs}')
sys.exit(1 if errs else 0)
