import os, sys, json, struct, subprocess, tempfile, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), 'src', 'pcevents_bdsp.c')
WB8 = os.environ.get('WB8_PKL') or os.path.normpath(os.path.join(HERE, *(['..'] * 8), 'PKHaX', 'PKHeX.Core', 'Resources', 'legality', 'mgdb', 'wb8.pkl'))
CLANG = ['clang', '--target=aarch64-none-elf', '-mcmodel=tiny', '-mgeneral-regs-only', '-fno-vectorize',
         '-fno-slp-vectorize', '-std=gnu99', '-Os', '-ffreestanding', '-fno-builtin', '-nostdlib', '-fno-jump-tables',
         '-fno-common', '-fPIC', '-fno-function-sections', '-fno-data-sections', '-fno-asynchronous-unwind-tables',
         '-fno-unwind-tables', '-fno-stack-protector', '-Wall', '-Wextra', '-Wno-unused-function']
LLVM = '/usr/lib/llvm-18/bin/'
CARD_SIZE = 0x2DC
TAB_OFF, DATA_OFF, MAXCARDS = 0x800, 0xC00, 64
FLAG_BASE = 3930
WORK_IDX = 484
WORKS = {'W_PARAM0': 234, 'W_PARAM1': 235, 'W_TEMP0': 238, 'W_TEMP1': 239, 'W_TEMP2': 240, 'W_ANSWER': 246}
CMD = '_AK_LISNER_TRA'
SITE = 0x2C5C410
SITE_TARGET = 0x2C972E0
CAVE = 0x1B2AD30
CAVE_NAME = 'Pml.DebugViewTable$$.cctor'
CAVE_SIZE = 0x84000
FUNCS = {
    'A_CONVERT': 0x1F7F9C0, 'A_CREATE': 0x1F7FCD0, 'A_ISRECV': 0x1F7E620, 'A_SETONCE': 0x1F7E820,
    'A_RECVITEM': 0x1F7EDF0, 'A_RECVDRESS': 0x1F7EE40, 'A_ISEGG': 0x2049370, 'A_GETMEM': 0x204AC30,
    'A_GETMONS': 0x2044240, 'A_STATUS': 0x2CE2D20, 'A_PARTY': 0x2CE2B50, 'A_SEX': 0x2CE2CD0,
    'A_EGGTAKEN': 0x2BACF40, 'A_DISTRIB': 0x2BAD410, 'A_ZUKAN': 0x17DC560, 'A_ISFULL': 0x2056EB0,
    'A_ADDMEMBER': 0x2055FA0, 'A_BOXSPACE': 0x1D313C0, 'A_BOXPUT': 0x1D30620, 'A_UGADD': 0x18D16B0,
    'A_GETFLAG': 0x2CCA680, 'A_SETFLAG': 0x2CCA760, 'A_GETWORK': 0x2CCACA0, 'A_SETWORK': 0x2CCAD90,
    'A_RANGE': 0x26941E0, 'A_ISADDITEM': 0x1AEA500, 'A_UGISADD': 0x18D1A30,
}
BLSITES = {'A_INIT_METHOD': (0x2299F0C, 0x2AFAD0), 'A_ARRAY_NEW': (0x2299F28, 0x2AFB00), 'A_CLASS_INIT': (0x1F7E698, 0x2AFBE0)}
SLOTS = {'S_BYTEARR': 'byte[]_TypeInfo', 'S_ZUKAN': 'ZukanWork_TypeInfo', 'S_UGITEM': 'UgItemWork_TypeInfo', 'S_ITEMWORK': 'ItemWork_TypeInfo'}
IDXVARS = {'V_IDX_CLEAR': 0x2299F00, 'V_IDX_RECV': 0x1C4B9E4}
BYTEARR_GOT_SITE = 0x2299FAC
DATES = {9015: (22, 5, 19), 9016: (22, 5, 19), 9017: (22, 5, 19), 9026: (25, 1, 28), 138: (21, 11, 19), 151: (22, 9, 10),
         201: (21, 11, 26), 202: (21, 12, 25), 203: (22, 2, 5), 1201: (22, 6, 1), 1202: (22, 6, 1), 1701: (21, 11, 19),
         1702: (21, 11, 19), 1703: (21, 11, 19), 1704: (21, 11, 19), 1705: (21, 11, 19), 1706: (22, 2, 27), 1707: (22, 4, 1)}
TYPES = {1: 'Pokemon', 2: 'items', 4: 'clothing', 6: 'Underground items'}


def cards():
    d = open(WB8, 'rb').read()
    assert len(d) % CARD_SIZE == 0
    out = []
    for i in range(len(d) // CARD_SIZE):
        c = d[i * CARD_SIZE:(i + 1) * CARD_SIZE]
        cid = struct.unpack_from('<I', c, 8)[0]; typ = c[0x11]
        assert typ in TYPES and cid in DATES and cid < 0x10000, (cid, typ)
        out.append(dict(id=cid, type=typ, date=DATES[cid], raw=c, species=struct.unpack_from('<H', c, 0x288)[0],
                        level=c[0x28C], egg=c[0x28D]))
    assert len(out) <= MAXCARDS and DATA_OFF - TAB_OFF >= 8 + 12 * len(out)
    return out


def bl_target(img, a):
    w = struct.unpack_from('<I', img, a)[0]
    assert w >> 26 == 0x25, hex(a)
    off = w & 0x3FFFFFF
    if off & 0x2000000: off -= 0x4000000
    return a + off * 4


def got_of(img, a):
    w0, w1 = struct.unpack_from('<2I', img, a)
    assert w0 & 0x9F000000 == 0x90000000 and w1 & 0xFFC00000 == 0xF9400000, hex(a)
    imm = (((w0 >> 5) & 0x7FFFF) << 2) | ((w0 >> 29) & 3)
    if imm & 0x100000: imm -= 0x200000
    assert (w1 >> 5) & 31 == w0 & 31
    return (a & ~0xFFF) + (imm << 12) + (((w1 >> 10) & 0xFFF) << 3)


def rela(img, got):
    pat = struct.pack('<QQ', got, 0x403)
    i = img.find(pat)
    assert i >= 0 and img.find(pat, i + 1) < 0, hex(got)
    return struct.unpack_from('<Q', img, i + 16)[0]


_F = {}
def facts(Q, game):
    if game in _F: return _F[game]
    img = Q.image(game)[0]
    ka, kn, byname = Q.methods('bd')
    f = {}
    for k, a in FUNCS.items():
        assert a in ka, k
        f[k] = Q.reloc(game, a)
    for k, (site, bd_t) in BLSITES.items():
        assert bl_target(Q.image('bd')[0], site) == bd_t
        f[k] = bl_target(img, Q.reloc(game, site))
    meta = {x['Name']: x['Address'] for x in json.load(open(os.path.join(Q.Q8, 'il2cpp', game, 'script.json')))['ScriptMetadata']}
    for k, n in SLOTS.items(): f[k] = meta[n]
    for k, a in IDXVARS.items(): f[k] = rela(img, got_of(img, Q.reloc(game, a)))
    assert rela(img, got_of(img, Q.reloc(game, BYTEARR_GOT_SITE))) == f['S_BYTEARR']
    f['SITE'] = Q.reloc(game, SITE)
    assert bl_target(img, f['SITE']) == Q.reloc(game, SITE_TARGET)
    f['CAVE'] = Q.reloc(game, CAVE)
    i = ka.index(CAVE); assert kn[i].startswith(CAVE_NAME) and ka[i + 1] - CAVE == CAVE_SIZE
    _F[game] = f
    return f


def compile_blob(f):
    with tempfile.TemporaryDirectory() as d:
        cfg = os.path.join(d, 'cfg.h'); o = os.path.join(d, 'a.o'); bn = os.path.join(d, 'a.bin')
        h = ''.join('#define %s 0x%X\n' % (k, v) for k, v in sorted(f.items()))
        h += ''.join('#define %s %d\n' % (k, v) for k, v in sorted(WORKS.items()))
        h += '#define W_IDX %d\n#define TAB_OFF 0x%X\n#define DATA_OFF 0x%X\n#define MAXCARDS %d\n#define CARD_SIZE 0x%X\n' % (WORK_IDX, TAB_OFF, DATA_OFF, MAXCARDS, CARD_SIZE)
        open(cfg, 'w').write(h)
        r = subprocess.run(CLANG + ['-include', cfg, '-c', SRC, '-o', o], capture_output=True, text=True)
        if r.returncode: raise SystemExit('pcevents compile: ' + r.stderr)
        rel = subprocess.run([LLVM + 'llvm-readelf', '-r', '-S', '-W', o], capture_output=True, text=True).stdout
        assert 'R_AARCH64' not in rel, rel
        for line in rel.splitlines():
            p = line.split()
            for sec in ('.rodata', '.data', '.bss'):
                for j, t in enumerate(p):
                    if t.startswith(sec) and j + 4 < len(p): assert int(p[j + 4], 16) == 0, line
        nm = subprocess.run([LLVM + 'llvm-nm', o], capture_output=True, text=True).stdout
        ent = [l for l in nm.splitlines() if l.endswith(' is2l_pcev_entry')]
        assert len(ent) == 1 and int(ent[0].split()[0], 16) == 0, nm
        subprocess.run([LLVM + 'llvm-objcopy', '-O', 'binary', '--only-section=.text', o, bn], check=True)
        code = open(bn, 'rb').read()
    assert len(code) <= TAB_OFF and len(code) % 4 == 0, len(code)
    return code


_B = {}
def blob(Q, game):
    if game not in _B:
        f = facts(Q, game); C = cards()
        code = compile_blob(f)
        tab = struct.pack('<II', len(C), FLAG_BASE)
        for c in C: tab += struct.pack('<HBBBB3H', c['id'], c['type'], *c['date'], 0, 0, 0)
        b = code.ljust(TAB_OFF, b'\0') + tab.ljust(DATA_OFF - TAB_OFF, b'\0') + b''.join(c['raw'] for c in C)
        assert len(b) <= CAVE_SIZE
        _B[game] = (b, len(code))
    return _B[game]


def rows(Q, game):
    img = Q.image(game)[0]; f = facts(Q, game); b, ncode = blob(Q, game)
    off = (f['CAVE'] - f['SITE']) >> 2
    assert -(1 << 25) <= off < (1 << 25)
    bl = struct.pack('<I', 0x94000000 | (off & 0x3FFFFFF))
    out = [{'addr': f['SITE'], 'asm': 'bl @' + hex(f['CAVE']), 'retail': img[f['SITE']:f['SITE'] + 4].hex(), 'patched': bl.hex()}]
    spans = [(0, ncode), (TAB_OFF, len(b))]
    for s, e in spans:
        for i in range(s, e, 0x40):
            c = b[i:min(i + 0x40, e)]
            a = f['CAVE'] + i
            out.append({'addr': a, 'asm': 'pcevents blob +0x%X' % i, 'retail': img[a:a + len(c)].hex(), 'patched': c.hex()})
    return out


def card_list():
    return [dict(id=c['id'], kind=TYPES[c['type']], species=c['species'], level=c['level'], egg=c['egg'], date='20%02d-%02d-%02d' % c['date'],
                 flag=FLAG_BASE + i) for i, c in enumerate(cards())]
