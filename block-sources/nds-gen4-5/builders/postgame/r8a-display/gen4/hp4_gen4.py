#!/usr/bin/env python3
import os
import struct
import sys

BAR_BASE = 0x3DC
TILE_LIMIT = 0x400
PANEL0 = bytes([1, 6, 1, 9, 2, 0])
LEVEL0 = bytes([1, 0, 4, 6, 2, 0])
HP_SLOTS = (2, 7, 12, 17, 22, 27, 32, 37, 42)
BAR_OWNERS = (3, 8, 13, 18, 23, 28)
BAR_SLOTS = (3, 8, 13, 18, 23, 28, 33, 34, 38, 39, 43, 44)
COMPAT_SLOTS = (4, 9, 14, 19, 24, 29)


def H(x):
    return struct.pack('<H', x)


def hw(b, p):
    return struct.unpack_from('<H', b, p)[0]


def is_bl(b, p):
    return p + 4 <= len(b) and (hw(b, p) & 0xF800) == 0xF000 and (hw(b, p + 2) & 0xF800) == 0xF800


def bl_dest(b, p, ram):
    hi, lo = hw(b, p), hw(b, p + 2)
    off = ((hi & 0x7FF) << 12) | ((lo & 0x7FF) << 1)
    if off & 0x400000:
        off -= 0x800000
    return ram + p + 4 + off


def find_templates(b):
    hits = []
    i = 0
    while True:
        i = b.find(PANEL0, i)
        if i < 0:
            break
        if b[i + 8:i + 14] == LEVEL0 and i % 2 == 0:
            hits.append(i)
        i += 1
    if len(hits) != 1:
        raise SystemExit('party panel window templates: %d tables' % len(hits))
    t = hits[0]
    rows = [list(b[t + 8 * k:t + 8 * k + 6]) + [hw(b, t + 8 * k + 6)] for k in range(45)]
    if any(r[0] != 1 for r in rows):
        raise SystemExit('party panel window templates: a row is not on BG main 1')
    for k in HP_SLOTS:
        if rows[k][3:5] != [8, 2] or rows[k][1] not in (7, 23):
            raise SystemExit('party panel HP text window %d is not 8x2 at column 7/23' % k)
    for k in BAR_SLOTS:
        if rows[k][3:5] != [6, 1]:
            raise SystemExit('party panel HP bar window %d is not 6x1' % k)
    for k in COMPAT_SLOTS:
        if rows[k][1] != rows[k - 2][1] - 1 or rows[k][3:5] != [10, 2] or rows[k][6] != rows[k - 2][6]:
            raise SystemExit('party panel window %d is not the 10x2 window sharing the HP text tiles' % k)
    for j, k in enumerate(BAR_OWNERS):
        if rows[k][6] != rows[k - 1][6] + 16:
            raise SystemExit('party panel HP bar %d does not follow its HP text tiles' % k)
    top = max(r[6] + r[3] * r[4] for r in rows)
    if top > BAR_BASE:
        raise SystemExit('party panel windows reach tile %X, above the new HP bar tiles' % top)
    return t, rows


def hp_sites(b, ram):
    cur = []
    mx = []
    for p in range(0, len(b) - 28, 2):
        w = struct.unpack_from('<11H', b, p)
        if w[0] != 0x9400 or (w[1] & 0xFF00) != 0x2000 or w[2] != 0x9001 or w[3] != 0x2002 or (w[4] & 0xFF00) != 0x4D00:
            continue
        if w[5] != 0x9002 or w[6] != 0x5950 or w[8] != 0x5B49 or w[9] != 0x2203 or not is_bl(b, p + 22):
            continue
        if w[7] == 0x3572 and w[10] == 0x2301 and (w[1] & 0xFF) in (0, 4):
            cur.append((p, w[1] & 0xFF, bl_dest(b, p + 22, ram)))
        elif w[7] == 0x3574 and w[10] == 0x2300 and (w[1] & 0xFF) == 36:
            mx.append((p, 36, bl_dest(b, p + 22, ram)))
    if len(cur) != 1 or len(mx) != 1:
        raise SystemExit('party HP print calls: %d current, %d max (expected 1, 1)' % (len(cur), len(mx)))
    c, m = cur[0], mx[0]
    if c[2] != m[2] or not 0 < m[0] - c[0] < 0x100:
        raise SystemExit('party HP print calls do not belong together')
    clr = [p for p in range(c[0], m[0], 2) if b[p:p + 6] == H(0x2018) + H(0x9000) + H(0x2010)]
    if len(clr) != 1:
        raise SystemExit('party HP clear: %d sites' % len(clr))
    sl = []
    for p in range(max(0, c[0] - 0x400), c[0], 2):
        if hw(b, p) == 0x2100 and hw(b, p + 2) == 0x231C and is_bl(b, p + 4) and b[p - 6:p] == H(0x1C92) + H(0x0112) + H(0x189A):
            sl.append(p)
    if len(sl) != 1:
        raise SystemExit('party HP slash: %d sites' % len(sl))
    return c, m, clr[0], sl[0]


def find_hp4(b, ram):
    t, rows = find_templates(b)
    c, m, clr, sl = hp_sites(b, ram)
    out = []
    for k in HP_SLOTS:
        o = t + 8 * k
        out.append((ram + o + 1, b[o + 1:o + 5].hex(), bytes([rows[k][1] - 1, rows[k][2], 10, 2]).hex(),
                    'party panel: HP text window %d one tile left and 10 tiles wide' % k))
    owner = {rows[k][6]: BAR_BASE + 6 * j for j, k in enumerate(BAR_OWNERS)}
    for k in BAR_SLOTS:
        o = t + 8 * k
        if rows[k][6] not in owner:
            raise SystemExit('party panel HP bar window %d has tiles %X that no panel owns' % (k, rows[k][6]))
        nb = owner[rows[k][6]]
        if nb + 6 > TILE_LIMIT:
            raise SystemExit('new HP bar tiles out of range')
        out.append((ram + o + 6, b[o + 6:o + 8].hex(), H(nb).hex(), 'party panel: HP bar window %d tiles %X -> %X' % (k, rows[k][6], nb)))
    cx = c[1]
    out.append((ram + c[0] + 2, b[c[0] + 2:c[0] + 4].hex(), H(0x2000 | cx).hex(), 'party panel: current HP x stays %d' % cx))
    out.append((ram + c[0] + 18, '0322', '0422', 'party panel: current HP 4 digits'))
    out.append((ram + clr, '1820', '2020', 'party panel: current HP clear 32 px wide'))
    out.append((ram + m[0] + 2, '2420', '2c20', 'party panel: max HP x 36 -> 44'))
    out.append((ram + m[0] + 18, '0322', '0422', 'party panel: max HP 4 digits'))
    out.append((ram + sl + 2, '1c23', '2423', 'party panel: slash x 28 -> 36'))
    return [e for e in out if e[1] != e[2]]


BATTLE_MAX = bytes.fromhex('800d6000a0066000800c6000a0066000800c6000a0066000')
BATTLE_CUR = bytes.fromhex('00000000000d60002006600000000000' + '00000000000c60002006600000000000' * 2)
BATTLE_REGS = ('ov16', 'ov12', 'ov11', 'ov14')


def battle_module(d, C6):
    ovn = struct.unpack_from('<I', d, 0x54)[0] // 32
    order = [r for r in BATTLE_REGS if int(r[2:]) < ovn] + ['ov%d' % i for i in range(ovn) if 'ov%d' % i not in BATTLE_REGS]
    hits = []
    for reg in order:
        m = C6.load(d, reg)
        if bytes(m['data']).find(BATTLE_MAX) >= 0:
            hits.append(m)
            if reg in BATTLE_REGS:
                break
    if len(hits) != 1:
        raise SystemExit('battle HP box tables: found in %d overlays' % len(hits))
    return hits[0]


def one(b, pat, what):
    i = b.find(pat)
    if i < 0 or b.find(pat, i + 1) >= 0:
        raise SystemExit('%s: not found exactly once' % what)
    return i


def battle_func(b, ram, table, shift, what):
    refs = [q for q in range(0, len(b) - 4, 4) if struct.unpack_from('<I', b, q)[0] == ram + table]
    if len(refs) != 1:
        raise SystemExit('%s: %d references to its table' % (what, len(refs)))
    head = H(0x2005) + H(0x2160)
    starts = [p for p in range(max(0, refs[0] - 0xA0), refs[0], 2) if b[p:p + 4] == head and is_bl(b, p + 4)]
    if len(starts) != 1:
        raise SystemExit('%s: %d allocation sites' % (what, len(starts)))
    p = starts[0]
    fill = [q for q in (p + 8, p + 10) if b[q:q + 4] == H(0x21FF) + H(0x2260)]
    if len(fill) != 1:
        raise SystemExit('%s: the buffer fill is not the expected one' % what)
    dig = [q for q in range(fill[0] + 4, refs[0], 2) if hw(b, q) == 0x2203 and hw(b, q + 2) in (0x2300, 0x2301)
           and (is_bl(b, q + 4) or (hw(b, q + 4) == 0x9400 and is_bl(b, q + 6)))]
    if len(dig) != 1:
        raise SystemExit('%s: %d digit count sites' % (what, len(dig)))
    if not [q for q in range(dig[0], refs[0], 2) if (hw(b, q) & 0xFFF8) == (shift << 6)]:
        raise SystemExit('%s: the table index shift is not the expected one' % what)
    return p, fill[0], dig[0]


def find_hp4_battle(b, ram):
    mx = one(b, BATTLE_MAX, 'battle max HP tile table')
    cu = one(b, BATTLE_CUR, 'battle current HP tile table')
    out = []
    for table, shift, name in ((cu, 3, 'current HP'), (mx, 2, 'max HP')):
        p, f, q = battle_func(b, ram, table, shift, 'battle ' + name)
        out.append((ram + p + 2, '6021', '8021', 'battle HP box: %s buffer 3 -> 4 tiles' % name))
        out.append((ram + f + 2, '6022', '8022', 'battle HP box: %s buffer fill 3 -> 4 tiles' % name))
        out.append((ram + q, '0322', '0422', 'battle HP box: %s 4 digits' % name))
        mode = hw(b, q + 2) & 0xFF
        if table == cu and mode != 1:
            raise SystemExit('battle current HP is not printed right-aligned')
        if table == mx and mode == 1:
            out.append((ram + q + 2, '0123', '0023', 'battle HP box: max HP printed from the left, as retail does (this build right-aligned it in 3 tiles)'))
    for row, pos in ((0, 0x5E0), (2, 0x4E0), (4, 0x4E0)):
        out.append((ram + cu + 8 * row, '00000000', (H(pos) + H(0x20)).hex(),
                    'battle HP box type %d: current HP starts one tile left (first tile at 0x%X)' % (row, pos)))
        out.append((ram + mx + 4 * row + 2, '6000', '8000', 'battle HP box type %d: max HP 4 tiles' % row))
    return out


BP_REGS = ('ov13', 'ov8', 'ov9')
BP_SLOT = bytes([0, 0, 15, 5, 9, 133, 0])


def find_hp4_bparty(b, ram):
    if b.find(BP_SLOT) < 0:
        return None
    fn = []
    for p in range(0, len(b) - 0x40, 2):
        if hw(b, p) != 0x2203 or hw(b, p + 2) != 0x2301 or not is_bl(b, p + 4):
            continue
        q = [x for x in range(p + 8, p + 0x50, 2) if hw(b, x) == 0x2203 and hw(b, x + 2) == 0x2300 and is_bl(b, x + 4)
             and bl_dest(b, x + 4, ram) == bl_dest(b, p + 4, ram)]
        if len(q) != 1:
            continue
        sl = [x for x in range(p + 8, q[0], 2) if hw(b, x) == 0x3318 and is_bl(b, x + 2)]
        mx = [x for x in range(p + 8, q[0], 2) if hw(b, x) == 0x3720]
        if len(sl) == 1 and len(mx) == 1:
            fn.append((p, sl[0], mx[0], q[0]))
    if len(fn) != 1:
        return None
    p, sl, mx, q = fn[0]
    start = p
    while start > p - 0x60 and (hw(b, start) & 0xFF00) != 0xB500:
        start -= 2
    if (hw(b, start) & 0xFF00) != 0xB500:
        raise SystemExit('battle party HP print: function start not found')
    calls = [x for x in range(0, len(b) - 4, 2) if is_bl(b, x) and bl_dest(b, x, ram) == ram + start]
    if len(calls) != 1 or hw(b, calls[0] - 2) != 0x2338:
        raise SystemExit('battle party HP print: %d callers, or x is not 56' % len(calls))
    c = calls[0]
    fill = [x for x in range(c - 0x48, c, 2) if hw(b, x) == 0x2018 and hw(b, x + 2) == 0x9000 and hw(b, x + 4) == 0x2008]
    fx = [x for x in range(c - 0x48, c, 2) if hw(b, x) == 0x2238 and hw(b, x + 2) == 0x2320 and is_bl(b, x + 4)]
    if len(fill) != 1 or len(fx) != 1 or fx[0] < fill[0]:
        raise SystemExit('battle party HP clear: not the expected code')
    lv = [x for x in range(start - 0x60, start, 2) if hw(b, x) == 0x3308]
    lvd = [x for x in range(start - 0x60, start, 2) if hw(b, x) == 0x2101 and hw(b, x + 4) == 0x2303 and is_bl(b, x + 6)]
    if len(lv) != 1 or len(lvd) != 1 or lvd[0] < lv[0]:
        raise SystemExit('battle party level print: not the expected code')
    return [
        (ram + lv[0], '0833', '0433', 'battle party list: level text 4 px left, so a gap stays before a 4-digit HP'),
        (ram + fill[0], '1820', '2020', 'battle party list: HP clear 32 px wide'),
        (ram + fx[0], '3822', '3022', 'battle party list: HP clear starts at x 48'),
        (ram + c - 2, '3823', '3023', 'battle party list: HP text starts at x 48 (window is 120 px, the text now ends at 120)'),
        (ram + p, '0322', '0422', 'battle party list: current HP 4 digits'),
        (ram + sl, '1833', '2033', 'battle party list: slash 24 -> 32 px after the start'),
        (ram + mx, '2037', '2837', 'battle party list: max HP 32 -> 40 px after the start'),
        (ram + q, '0322', '0422', 'battle party list: max HP 4 digits'),
    ]


def bparty_module(d, C6):
    ovn = struct.unpack_from('<I', d, 0x54)[0] // 32
    order = [r for r in BP_REGS if int(r[2:]) < ovn] + ['ov%d' % i for i in range(ovn) if 'ov%d' % i not in BP_REGS]
    hits = []
    for reg in order:
        m = C6.load(d, reg)
        ed = find_hp4_bparty(bytes(m['data']), m['ram'])
        if ed:
            hits.append((m, ed))
            if reg in BP_REGS:
                break
    if len(hits) != 1:
        raise SystemExit('battle party list HP print: found in %d overlays' % len(hits))
    return hits[0]


def modules(d, C6):
    m9 = C6.load(d, 'arm9')
    mb = battle_module(d, C6)
    mp, ep = bparty_module(d, C6)
    return [(m9, find_hp4(bytes(m9['data']), m9['ram'])), (mb, find_hp4_battle(bytes(mb['data']), mb['ram'])), (mp, ep)]


def caps_module():
    here = os.path.dirname(os.path.abspath(__file__))
    for sub in (('..', '..', 'caps-gen4'), ('..', '..', 'caps-gen4', 'tools')):
        sys.path.insert(0, os.path.join(here, *sub))
    import caps_gen4 as C6
    return C6


def apply_rom(d):
    C6 = caps_module()
    src = bytes(d)
    mods = modules(d, C6)
    fat, fatsz = struct.unpack_from('<II', src, 0x48)
    starts = sorted(s for s, e in (struct.unpack_from('<2I', src, fat + 8 * i) for i in range(fatsz // 8)) if e > s)
    ed = []
    notes = []
    for m, edits in mods:
        for a, old, new, what in edits:
            o = a - m['ram']
            if m['data'][o:o + len(old) // 2].hex() != old:
                raise SystemExit('%08X: not the expected bytes (%s)' % (a, what))
            m['data'][o:o + len(new) // 2] = bytes.fromhex(new)
            ed.append((m['reg'], a, old, new, what))
        notes.append(C6.repack(d, m, starts))
    return ed, '; '.join(notes)


def main(argv):
    import argparse
    import hashlib
    ap = argparse.ArgumentParser(description='LEVEL255: four-digit current and max HP on the party panel and in battle (Platinum, HeartGold, SoulSilver and Origin HeartGold)')
    ap.add_argument('rom')
    ap.add_argument('--out')
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args(argv)
    d = bytearray(open(a.rom, 'rb').read())
    if a.check:
        for m, edits in modules(d, caps_module()):
            for x in edits:
                print(m['reg'], '%08X %s -> %s  %s' % x)
        return 0
    ed, note = apply_rom(d)
    print('%d edits; %s' % (len(ed), note))
    if a.out:
        with open(a.out + '.tmp', 'wb') as f:
            f.write(d)
        os.replace(a.out + '.tmp', a.out)
        print('sha1', hashlib.sha1(d).hexdigest())
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
