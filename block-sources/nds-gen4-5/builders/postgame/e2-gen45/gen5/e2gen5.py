"""Lane E2 (2026-12-02) for Black, White, Black 2, White 2. UNTESTED DRAFT.

FACILITY255 with a per-mode check in the Battle Subway / Trial House battle setup (singles, doubles, Wi-Fi train and
the super singles/doubles get 255; multi, wireless multi, super multi and super wireless multi keep 50), and the
FACILITYHACKMONS EV split (510 -> 1530, so pool sets get 255 per flagged stat).

Round 7's FACILITY255 edit of setPartyLv50 is dropped: that function is the infrared (link) battle's level rule.
The helpers are ARM code placed after round 6's helpers in round 6's ITCM cave (FACILITY255 needs LEVEL255).
"""
import os, re, struct, subprocess

MULTI_MASK = (1 << 2) | (1 << 3) | (1 << 7) | (1 << 8)     # BSUBWAY_MODE_MULTI, COMM_MULTI, SUPER_MULTI, SUPER_COMM_MULTI
EV_OLD, EV_NEW = 510, 6 * 255
EXTRA_CAVE = 0x100


def u16(b, o):
    return struct.unpack_from('<H', b, o)[0]


def u32(b, o):
    return struct.unpack_from('<I', b, o)[0]


def bl_target(b, p, ram):
    h1, h2 = u16(b, p), u16(b, p + 2)
    if (h1 & 0xF800) != 0xF000 or (h2 & 0xF800) != 0xF800:
        return None
    off = ((h1 & 0x7FF) << 12) | ((h2 & 0x7FF) << 1)
    if off & 0x400000:
        off -= 0x800000
    return ram + p + 4 + off


def arm_words(src, workdir, tag):
    """Assemble position-independent ARM code; returns the list of words as hex strings (round 6 HELPERS format)."""
    os.makedirs(workdir, exist_ok=True)
    s, o, b = (os.path.join(workdir, tag + x) for x in ('.s', '.o', '.bin'))
    open(s, 'w').write('\t.syntax unified\n\t.cpu arm946e-s\n\t.arm\n\t.text\n' + src + '\n\t.ltorg\n')
    subprocess.run(['arm-none-eabi-as', '-mcpu=arm946e-s', s, '-o', o], check=True)
    subprocess.run(['arm-none-eabi-objcopy', '-O', 'binary', '-j', '.text', o, b], check=True)
    subprocess.run(['arm-none-eabi-objdump', '-d', o], check=True, stdout=open(os.path.join(workdir, tag + '.dis'), 'w'))
    blob = open(b, 'rb').read()
    if len(blob) % 4:
        raise SystemExit('helper not word sized')
    return ['%08x' % u32(blob, i) for i in range(0, len(blob), 4)]


MODE_TO = r'''
	mov {t}, #0x{mask:X}
	mov {t}, {t}, lsr {m}
	tst {t}, #1
	moveq {d}, #255
	movne {d}, #50
'''


def mode_to(dst, mode_reg, tmp):
    return MODE_TO.format(t=tmp, mask=MULTI_MASK, m=mode_reg, d=dst)


def find_sites(c, fam):
    """Returns {'opp':..., 'ply':..., 'cmp':..., 'ev':[...]} as (ovid, base, offset) tuples."""
    out = {}

    def scan(pat, step=2):
        hits = []
        for k, v in sorted(c.ov.items()):
            b = bytes(v['data'])
            for m in re.finditer(pat, b, re.S):
                if m.start() % step == 0:
                    hits.append((k, v['ram'], m.start(), b))
        return hits
    if fam == 'bw2':
        h = scan(rb'\x30\x1c\x32\x22....\x03\xb0\xf0\xbd')
        if len(h) != 1:
            raise SystemExit('B2W2 opponent party level site: %d' % len(h))
        k, ram, p, b = h[0]
        fn = max(q for q in range(0, p, 2) if b[q:q + 2] == b'\xf0\xb5')
        if b'\x1f\x1c' not in b[fn:fn + 0x10]:
            raise SystemExit('B2W2 opponent party: mode is not in r7')
        out['opp'] = (k, ram, p + 4, bl_target(b, p + 4, ram))
        h = scan(rb'\x32\x1c\x32\x23\x32\x24....')
        if len(h) != 1:
            raise SystemExit('B2W2 player party level site: %d' % len(h))
        k, ram, p, b = h[0]
        fn = max(q for q in range(0, p, 2) if b[q:q + 2] == b'\xf0\xb5')
        if b'\x07\x0c' not in b[fn:fn + 0x20]:
            raise SystemExit('B2W2 player party: mode is not in r7')
        out['ply'] = (k, ram, p + 6, bl_target(b, p + 6, ram))
    else:
        h = scan(rb'\x32\x28\x03\xd0\x28\x1c\x32\x21....')
        if len(h) != 1:
            raise SystemExit('B/W player party level site: %d' % len(h))
        k, ram, p, b = h[0]
        fn = max(q for q in range(0, p, 2) if b[q:q + 2] == b'\xf0\xb5')
        if b[fn + 2:fn + 4] != b'\x91\xb0' or b'\x0a\x90' not in b[fn:fn + 0x20]:
            raise SystemExit('B/W subway setup frame: mode is not at [sp, #40]')
        out['cmp'] = (k, ram, p, ram + p + 4 + 8)
        out['ply'] = (k, ram, p + 8, bl_target(b, p + 8, ram))
        big = ram + fn
        h = scan(rb'\x32\x22\x00\x93....')
        h = [x for x in h if x[0] == k]
        if len(h) != 1:
            raise SystemExit('B/W subway mon builder level site: %d' % len(h))
        k2, ram2, p2, b2 = h[0]
        fn2 = max(q for q in range(0, p2, 2) if b2[q:q + 2] == b'\xf0\xb5')
        if b2[fn2 + 2:fn2 + 4] != b'\x8b\xb0':
            raise SystemExit('B/W subway mon builder frame is not push {r4-r7,lr}; sub sp,#44')
        callers = [q for q in range(0, len(b2) - 3, 2) if bl_target(b2, q, ram2) == ram2 + fn2]
        if not callers or any(not (big <= ram2 + q < big + 0x400) for q in callers):
            raise SystemExit('B/W subway mon builder is called from outside the subway setup')
        out['opp'] = (k2, ram2, p2 + 4, bl_target(b2, p2 + 4, ram2))
    ev = []
    for k, v in sorted(c.ov.items()):
        b = bytes(v['data'])
        for m in re.finditer(rb'(.)\x48....\xff\x28\x00\xdd\xff\x20', b, re.S):
            p = m.start()
            if p % 2 or b[p + 1] != 0x48:
                continue
            L = ((p + 4) & ~3) + b[p] * 4
            if u32(b, L) == EV_OLD:
                ev.append((k, v['ram'], L, p))
    if len(ev) != 1:
        raise SystemExit('frontier EV split literal: %d' % len(ev))
    out['ev'] = ev
    return out


def helpers(fam, sites, workdir):
    H = {}
    if fam == 'bw2':
        H['E2OPP'] = arm_words(mode_to('r2', 'r7', 'r12') + '\tldr r12, =0x%08X\n\tbx r12\n' % (sites['opp'][3] | 1), workdir, 'e2opp')
        H['E2PLY'] = arm_words(mode_to('r3', 'r7', 'r12') + '\tldr r12, =0x%08X\n\tbx r12\n' % (sites['ply'][3] | 1), workdir, 'e2ply')
    else:
        H['E1CMP'] = arm_words('\tldrh r12, [sp, #40]\n' + mode_to('r1', 'r12', 'r1') +
                               '\tcmp r0, r1\n\taddeq lr, lr, #8\n\tbx lr\n', workdir, 'e1cmp')
        H['E1PLY'] = arm_words('\tldrh r12, [sp, #40]\n' + mode_to('r1', 'r12', 'r1') +
                               '\tldr r12, =0x%08X\n\tbx r12\n' % (sites['ply'][3] | 1), workdir, 'e1ply')
        H['E1OPP'] = arm_words('\tpush {r1}\n\tldrh r12, [sp, #108]\n' + mode_to('r2', 'r12', 'r1') +
                               '\tpop {r1}\n\tldr r12, =0x%08X\n\tbx r12\n' % (sites['opp'][3] | 1), workdir, 'e1opp')
    return H
