import os, sys, struct, argparse

BID = 'AEE8F150DDA1B5A838806E1A5EA6827AD9F3C51E'
TABLE = 0x3788B60
GRIT_FIRST = 1759
SITES = [
    ('can_use', 0x109E7B4, 19, 'b.eq', 0x109E95C, 4),
    ('can_use', 0x109E804, 19, 'b.eq', 0x109E95C, 4),
    ('can_use', 0x109E854, 19, 'b.eq', 0x109E95C, 4),
    ('can_use', 0x109E8A4, 19, 'b.eq', 0x109E95C, 4),
    ('can_use', 0x109E8F4, 19, 'b.eq', 0x109E95C, 4),
    ('can_use', 0x109E944, 19, 'b.eq', 0x109E95C, 4),
    ('apply', 0x10A32B8, 21, 'b.ne', 0x10A32E4, 6),
    ('mask', 0x10A33CC, 19, 'cset', 21, 4),
    ('mask', 0x10A341C, 19, 'cset', 8, 4),
    ('mask', 0x10A3470, 19, 'cset', 8, 4),
    ('mask', 0x10A34C4, 19, 'cset', 8, 4),
    ('mask', 0x10A3518, 19, 'cset', 8, 4),
    ('mask', 0x10A356C, 19, 'cset', 8, 4),
]
NOP = 0xD503201F


def bcond(at, target, cond):
    off = (target - at) // 4
    assert -(1 << 18) <= off < (1 << 18)
    return 0x54000000 | ((off & 0x7FFFF) << 5) | cond


def retail_ok(w, kind, reg, extra, n):
    assert w[0] == 0xD37DF108, hex(w[0])
    ld = w[n - 3]
    cm = w[n - 2]
    assert (ld & 0xFFFFFC1F) == 0x78686808, hex(ld)
    assert cm == (0x6B20201F | (reg << 16) | (8 << 5)), hex(cm)
    last = w[n - 1]
    if kind == 'b.eq':
        assert (last & 0xFF00001F) == 0x54000000
    elif kind == 'b.ne':
        assert (last & 0xFF00001F) == 0x54000001
    else:
        assert last == (0x1A9F17E0 | extra), hex(last)


def new_words(at, kind, reg, extra, n):
    seq = [0x12003C00 | (reg << 5) | 8, 0x51000000 | ((GRIT_FIRST & 0xFFF) << 10) | (8 << 5) | 8, 0x7100001F | (3 << 10) | (8 << 5)]
    seq += [NOP] * (n - 4)
    last_at = at + 4 * (n - 1)
    if kind == 'b.eq':
        seq.append(bcond(last_at, extra, 9))
    elif kind == 'b.ne':
        seq.append(bcond(last_at, extra, 8))
    else:
        seq.append(0x1A9F87E0 | extra)
    return seq


def rows(img):
    tab = [struct.unpack_from('<HH', img, TABLE + 8 * i) for i in range(4)]
    assert [t[0] for t in tab] == [GRIT_FIRST + i for i in range(4)], tab
    out = []
    for kind, at, reg, br, extra, n in SITES:
        w = list(struct.unpack_from('<%dI' % n, img, at))
        retail_ok(w, br, reg, extra, n)
        nw = new_words(at, br, reg, extra, n)
        out.append((at, b''.join(struct.pack('<I', x) for x in w), b''.join(struct.pack('<I', x) for x in nw)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--main-img', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    img = open(a.main_img, 'rb').read()
    rs = rows(img)
    txt = [f'@nsobid-{BID}', '@flag offset_shift 0x100', '', '@enabled']
    txt += [f'{at:08X} {new.hex().upper()}' for at, old, new in rs]
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    open(a.out, 'w').write('\n'.join(txt + ['@stop']) + '\n')
    for at, old, new in rs:
        print(f'{at:08X} {old.hex()} -> {new.hex()}')


if __name__ == '__main__':
    main()
