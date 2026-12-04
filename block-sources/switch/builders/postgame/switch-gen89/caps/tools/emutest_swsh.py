import sys, os, struct, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UcError
from unicorn.arm64_const import *
import mkrecipe, apply, reloc
game = sys.argv[1]; blocks = sys.argv[2:]
img, segs, bid = mkrecipe.image(game)
simg, ssegs, _ = mkrecipe.image('sword')
f = lambda a: a if game == 'sword' else reloc.find(simg, ssegs[0][1], img, segs[0][1], a)
GETMIN, CALCLV, LOADER = f(0x764ba0), f(0x776c70), f(0x764b10)
gp_page = None
import capstone
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM); md.detail = True
ins = list(md.disasm(bytes(img[GETMIN:GETMIN+0x20]), GETMIN))
adrp = [i for i in ins if i.mnemonic == 'adrp'][0]; ldr = [i for i in ins if i.mnemonic == 'ldr'][0]
GPTR = adrp.operands[1].imm + ldr.operands[1].mem.disp
pimg = apply.apply(img, apply.rows(f'{mkrecipe.ROOT}/recipes/{game}', blocks)) if blocks else bytearray(img)
size = (len(pimg) + 0xFFFFF) & ~0xFFFFF
mu = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
mu.mem_map(0, size + 0x200000); mu.mem_write(0, bytes(pimg))
mu.mem_write(LOADER, struct.pack('<I', 0xd65f03c0))
OBJ = size + 0x1000; STACK = size + 0x1F0000; STOP = size + 0x100
mu.mem_write(GPTR, struct.pack('<Q', OBJ))
tables = [struct.unpack('<101I', open(f'{mkrecipe.EXT}/sword/romfs/bin/pml/grow_table/grow_{i:02d}.bin','rb').read()) for i in range(6)]
def call(fn, *args):
    for k, v in enumerate(args): mu.reg_write(UC_ARM64_REG_X0 + k, v)
    mu.reg_write(UC_ARM64_REG_SP, STACK); mu.reg_write(UC_ARM64_REG_LR, STOP)
    mu.emu_start(fn, STOP, count=200000)
    return mu.reg_read(UC_ARM64_REG_X0) & 0xFFFFFFFF
fml = {0:lambda n:n**3,1:lambda n:n**3*(160-min(n,120))//100,2:lambda n:n**3*(n//2+32)//50,3:lambda n:6*n**3//5-15*n*n+100*n-140,4:lambda n:4*n**3//5,5:lambda n:5*n**3//4}
lv = 'LEVEL255' in blocks
cap = 255 if lv else 100
errs = 0; checks = 0
for c in range(6):
    mu.mem_write(OBJ, struct.pack('<QI', 0, c) + struct.pack('<101I', *tables[c]))
    exp = lambda n: tables[c][min(n, 100)] if n <= 100 or not lv else fml[c](min(n, 255))
    for n in list(range(1, 256)) + [256, 300]:
        g = call(GETMIN, n); want = exp(min(n & (0xffff if lv else 0xff), cap)) if (lv or (n & 0xff) <= 100) else tables[c][100]
        if not lv: want = tables[c][min(n & 0xff, 100)]
        checks += 1
        if g != want: errs += 1; print('getminexp', c, n, g, want) if errs < 10 else None
    for n in range(1, cap + 1):
        for e in (exp(n), exp(n) + 1, (exp(n + 1) - 1) if n < cap else exp(n) + 10**6):
            g = call(CALLV if False else CALCLV, 1, 0, e) & 0xff
            checks += 1
            if g != n: errs += 1; print('calclevel', c, n, e, g) if errs < 10 else None
print(f'{game} blocks={blocks or ["none"]} checks={checks} errors={errs} cap={cap}')
sys.exit(1 if errs else 0)
