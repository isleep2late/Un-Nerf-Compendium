import sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
W = os.environ.get('BDSP_WORK') or os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(W, 'caps', 'tools'))
import a64, nso

CAVE = 0x2CF6E00
TAB = {156: 88, 180: 112}
G = {
    'BrilliantDiamond': dict(ext='bd', site=0x2BACC58, setver=0x204B820, mons=0x2044240, setmem=0x204ADE0,
                             add=[144, 145, 146, 249, 484], box=484, place=217),
    'ShiningPearl': dict(ext='sp', site=0x2CEA6C8, setver=0x24984B0, mons=0x2490ED0, setmem=0x2497A70,
                         add=[243, 244, 245, 250, 483], box=483, place=216),
}
SRC = '''
stp x29, x30, [sp, #-0x20]!
stp x19, x20, [sp, #0x10]
mov x19, x0
mov w20, w1
mov x1, xzr
bl .
cmp w0, #0x1ff
b.hi 1f
adr x8, 2f
lsr w9, w0, #3
ldrb w9, [x8, w9, uxtw]
and w10, w0, #7
lsr w9, w9, w10
tbz w9, #0, 1f
eor w20, w20, #1
cmp w0, #BOX
b.ne 1f
mov x0, x19
mov w1, #7
mov w2, #PLACE
mov x3, xzr
bl .
1:
mov x0, x19
mov w1, w20
mov x2, xzr
ldp x19, x20, [sp, #0x10]
ldp x29, x30, [sp], #0x20
b 3f
.balign 8
2:
.byte BITS
3:
b .
'''


def old_bits(line):
    b = bytes.fromhex(line.split()[1]); t = TAB[len(b)]
    return [i for i in range(512) if b[t + i // 8] >> (i % 8) & 1]


def build(g, c, bits):
    img, segs, _ = nso.load(os.path.join(W, 'bdsp-q8', 'extract', c['ext'], 'exefs', 'main'))
    bm = bytearray(64)
    for s in bits: bm[s >> 3] |= 1 << (s & 7)
    code = bytearray(a64.asm(SRC.replace('BOX', str(c['box'])).replace('PLACE', str(c['place'])).replace('BITS', ','.join(map(str, bm)))))
    bl = [i for i in range(0, len(code), 4) if struct.unpack_from('<I', code, i)[0] == 0x94000000]
    br = [i for i in range(0, len(code), 4) if struct.unpack_from('<I', code, i)[0] == 0x14000000]
    assert len(bl) == 2 and br == [len(code) - 4], (bl, br)
    code[bl[0]:bl[0] + 4] = a64.b(CAVE + bl[0], c['mons'], True)
    code[bl[1]:bl[1] + 4] = a64.b(CAVE + bl[1], c['setmem'], True)
    code[br[0]:br[0] + 4] = a64.b(CAVE + br[0], c['setver'])
    assert code[TAB[len(code)]:TAB[len(code)] + 64] == bm
    assert CAVE + len(code) <= segs[1][0] and not any(img[CAVE:CAVE + len(code)])
    assert img[c['site']:c['site'] + 4] == a64.b(c['site'], c['setver'], True)
    return bytes(code)


def main(repo):
    for g, c in G.items():
        p = os.path.join(repo, 'bdsp', g, 'exefs', 'catchevery.pchtxt')
        L = open(p).read().split('\n')
        i = [k for k, l in enumerate(L) if l.startswith('%08X ' % CAVE)]
        assert len(i) == 1, p
        bits = sorted(set(old_bits(L[i[0]])) | set(c['add']))
        code = build(g, c, bits)
        L[i[0]] = '%08X %s' % (CAVE, code.hex().upper())
        open(p, 'w').write('\n'.join(L))
        print(g, len(bits), 'species', len(code), 'bytes')


if __name__ == '__main__':
    main(sys.argv[1])
