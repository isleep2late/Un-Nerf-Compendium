#!/usr/bin/env python3
"""Lane R8a: Gen 5 (Black, White, Black 2, White 2). UNTESTED DRAFT.

Hooks lane E2's build (../../e2-gen45/gen5/blocks_gen5.py, unchanged; BLOCKS list there, one line per block).

LEVEL255 also carries (sites found by code shape in each ROM, checked against retail bytes):
1. Battle party list (B2W2 overlay 287, BW overlay 198): the level was a 7-bit field beside the hide-gender bit. The
   level uses the whole byte; the hide-gender flag moves to bit 2 of the 3-bit gender field (genders are 0-2), the
   gender write keeps that bit (mask 7 -> 3), the hide-gender reads return 0 (the screen draws a sign only for 0 or 1).
2. PC box (B2W2 overlay 255, BW overlay 170): the level was a 7-bit field beside the egg bit. The level uses the whole
   byte; the egg flag moves to bit 3 of the next byte (the 4-bit gender field holds 0-2; its writes now mask 7), every
   egg read follows it (ldrb +1, lsl #24 -> #28).
3. Traded-Pokemon save record (arm9, both games): the level is packed into 7 bits of the save. The save layout is kept;
   the stored level is clamped to 127 (the later battle level is min(100, max(65, stored + 5)), so every level of 95
   or more already gives 100: same result as retail for 1-127, and 100 instead of a wrapped value for 128-255).

FACILITY255 also carries (B2W2): the Pokemon World Tournament levels both parties to 255 in its own tournaments
(WbtBattle_SetupBattle's two PokeRegulation_ApplyLevelToParty calls go to ITCM helper E2PWT: tournament 3 =
downloaded (link/Wi-Fi data) and 11 = the first Driftveil tournament keep the retail rule; any other tournament gets
regulation level 255, mode 4 "level of all"). The regulation is reloaded from ROM on every GetRegulation call.
"""
import os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
E2DIR = os.path.join(HERE, '..', '..', 'e2-gen45', 'gen5')
sys.path.insert(0, E2DIR)
import blocks_gen5 as B7    # noqa: E402 (lane E2 source, unchanged)
import e2gen5 as E2         # noqa: E402
C6 = B7.C6


def H(x):
    return struct.pack('<H', x)


def hx(*xs):
    return b''.join(H(x) for x in xs)


def u16(b, o):
    return struct.unpack_from('<H', b, o)[0]


def lv7_pairs(b, s, e):
    out = []
    for p in range(s, e, 2):
        x = u16(b, p)
        if x >> 11 != 0 or (x >> 6) & 31 not in (24, 25):
            continue
        imm = (x >> 6) & 31
        for k in (2, 4, 6):
            y = u16(b, p + k)
            if y >> 11 == 1 and ((y >> 6) & 31) == (25 if imm == 25 else 31) and ((y >> 3) & 7) == (x & 7):
                out.append((p, k, 'LV7' if imm == 25 else 'BIT7'))
                break
    return out


LW = hx(0x227F, 0x0600, 0x4391, 0x0E02, 0x207F, 0x4010, 0x4308)


def regions(c):
    return [(None, c.a9_ram, c.arm9)] + [(k, v['ram'], v['data']) for k, v in sorted(c.ov.items())]


def find_display(c):
    """Returns [(ovid or None, ram, old_hex, new_hex, what)]."""
    ed = []
    # ---- battle party list
    hits = [(k, ram, d, p) for k, ram, d in regions(c) for p in range(2, len(d) - 16, 2)
            if bytes(d[p:p + 14]) == LW and bytes(d[p - 2:p]) == H(0x7DA9) and bytes(d[p + 14:p + 16]) == H(0x75A8)]
    if len(hits) != 1:
        raise SystemExit('battle party list level write: %d' % len(hits))
    k, ram, d, lw = hits[0]
    b = bytes(d)
    ed += [(k, ram + lw, '7f22', 'ff22', 'battle party list: level write keeps all 8 bits (bic mask)'),
           (k, ram + lw + 8, '7f20', 'ff20', 'battle party list: level write keeps all 8 bits (and mask)')]
    old = hx(0x2801, 0x7DA9, 0xD103, 0x2080, 0x4381, 0x75A9, 0xE002, 0x2080, 0x4308, 0x75A8)
    hp = b.find(old, lw, lw + 0x40)
    if hp < 0:
        raise SystemExit('battle party list hide-gender write not found')
    new = hx(0x7DE9,   # ldrb r1,[r5,#23]   gender byte
             0x2204,   # movs r2,#4
             0x4391,   # bics r1,r2
             0x2801,   # cmp r0,#1         PRINT_GENDER TRUE -> clear
             0xD000,   # beq +0
             0x4311,   # orrs r1,r2        hide: gender bit 2
             0x75E9,   # strb r1,[r5,#23]
             0x46C0, 0x46C0, 0x46C0)
    ed.append((k, ram + hp, old.hex(), new.hex(), 'battle party list: hide-gender flag stored as gender bit 2'))
    gw = b.find(hx(0x7DEA, 0x2107, 0x438A, 0x2107, 0x4008, 0x4310, 0x75E8), hp, hp + 0x30)
    if gw < 0:
        raise SystemExit('battle party list gender write not found')
    ed += [(k, ram + gw + 2, '0721', '0321', 'battle party list: gender write keeps bit 2 (bic mask 7 -> 3)'),
           (k, ram + gw + 6, '0721', '0321', 'battle party list: gender write keeps bit 2 (and mask 7 -> 3)')]
    pr = lv7_pairs(b, 2, len(b) - 8)
    lv = [x for x in pr if x[2] == 'LV7']
    bt = [x for x in pr if x[2] == 'BIT7' and (u16(b, x[0] - 2) & 0xFFC0) == 0x7D80]
    if len(lv) != 5 or len(bt) != 2:
        raise SystemExit('battle party list reads: %d level, %d hide-gender (expected 5, 2)' % (len(lv), len(bt)))
    for p, q, _ in lv:
        ed += [(k, ram + p, b[p:p + 2].hex(), H(u16(b, p) - 0x40).hex(), 'battle party list: level read lsl #25 -> #24'),
               (k, ram + p + q, b[p + q:p + q + 2].hex(), H(u16(b, p + q) - 0x40).hex(), 'battle party list: level read lsr #25 -> #24')]
    for p, q, _ in bt:
        ed.append((k, ram + p, b[p:p + 2].hex(), H(0x2000 | ((u16(b, p) & 7) << 8)).hex(),
                   'battle party list: hide-gender read returns 0'))
    # ---- PC box
    hits = [(k, ram, d, p) for k, ram, d in regions(c) for p in range(2, len(d) - 16, 2)
            if bytes(d[p:p + 14]) == LW and bytes(d[p - 2:p]) == H(0x7CA1) and bytes(d[p + 14:p + 16]) == H(0x74A0)]
    if len(hits) != 1:
        raise SystemExit('box level write: %d' % len(hits))
    k, ram, d, lw = hits[0]
    b = bytes(d)
    ed += [(k, ram + lw, '7f22', 'ff22', 'box: level write keeps all 8 bits (bic mask)'),
           (k, ram + lw + 8, '7f20', 'ff20', 'box: level write keeps all 8 bits (and mask)')]
    old = hx(0x07C0, 0x7CA1, 0x2280, 0x0E00, 0x4391, 0x4308, 0x74A0)
    ew = b.find(old, lw, lw + 0x40)
    if ew < 0:
        raise SystemExit('box egg write not found')
    ed.append((k, ram + ew, old.hex(), hx(0x07C0, 0x7CE1, 0x2208, 0x0F00, 0x4391, 0x4308, 0x74E0).hex(),
               'box: egg flag written to bit 3 of the gender byte (+19) instead of bit 7 of the level byte'))
    sw = b.find(hx(0x7CE2, 0x210F, 0x438A, 0x210F, 0x4008, 0x4310, 0x74E0), ew, ew + 0x40)
    se = b.find(hx(0x7CE1, 0x200F, 0x4381, 0x74E1), ew, ew + 0x50)
    if sw < 0 or se < 0:
        raise SystemExit('box gender writes not found')
    ed += [(k, ram + sw + 2, '0f21', '0721', 'box: gender write keeps the egg bit (bic mask 15 -> 7)'),
           (k, ram + sw + 6, '0f21', '0721', 'box: gender write keeps the egg bit (and mask 15 -> 7)'),
           (k, ram + se + 2, '0f20', '0720', 'box: egg gender clear keeps the egg bit (mask 15 -> 7)')]
    pr = lv7_pairs(b, 2, len(b) - 8)
    lv = [x for x in pr if x[2] == 'LV7']
    eg = [x for x in pr if x[2] == 'BIT7' and (u16(b, x[0] - 2) & 0xF800) == 0x7800 and (u16(b, x[0] - 2) >> 6) & 31 == 18]
    if len(lv) != 1 or len(eg) != 11:
        raise SystemExit('box reads: %d level, %d egg (expected 1, 11)' % (len(lv), len(eg)))
    for p, q, _ in lv:
        ed += [(k, ram + p, b[p:p + 2].hex(), H(u16(b, p) - 0x40).hex(), 'box: level read lsl #25 -> #24'),
               (k, ram + p + q, b[p + q:p + q + 2].hex(), H(u16(b, p + q) - 0x40).hex(), 'box: level read lsr #25 -> #24')]
    for p, q, _ in eg:
        ed.append((k, ram + p - 2, b[p - 2:p + 2].hex(), (H(u16(b, p - 2) + 0x40) + H(u16(b, p) + 0x100)).hex(),
                   'box: egg read follows the flag (ldrb +18 -> +19, lsl #24 -> #28)'))
    # ---- traded-Pokemon save record (arm9)
    pat = bytes.fromhex('0006000e4006a17efe22000e91430843a076')
    a = bytes(c.arm9)
    p = a.find(pat)
    if p < 0 or a.count(pat) != 1:
        raise SystemExit('traded-Pokemon level write: not found once')
    ed.append((None, c.a9_ram + p, pat.hex(), (hx(0x287F, 0xD900, 0x207F) + pat[6:10] + H(0x0040) + pat[12:]).hex(),
               'traded-Pokemon save record: level clamped to 127 before the 7-bit pack (battle level stays min 100)'))
    return ed


PWT_HELPER = r'''
	ldr r12, [r5, #12]          @ sys->tournament (r5 = WbtSystem in WbtBattle_SetupBattle)
	cmp r12, #3                 @ downloaded (link / Wi-Fi) tournament: retail
	cmpne r12, #11              @ first Driftveil tournament: retail
	movne r12, #255
	strbne r12, [r0, #4]        @ regulation level 255
	movne r12, #4
	strbne r12, [r0, #5]        @ level mode 4: every Pokemon at that level
	ldr r12, =0x%08X
	bx r12
'''


NUM_HELPER = r'''
	cmp r4, #0                  @ digits 0: retail (tenExponents[0] = 10^9)
	beq 2f
1:	cmp r4, #10
	bhs 2f
	add r1, r4, #1
	ldr r1, [r0, r1, lsl #2]    @ 10^digits
	cmp r6, r1
	addhs r4, r4, #1            @ value does not fit: one more digit
	bhs 1b
2:	ldr r4, [r0, r4, lsl #2]    @ largest power of ten for the (grown) field
	bx lr
'''


def find_num(c):
    """GFL_WordSetFormatNumber: ldr r0,=tenExponents; lsls r1,r4,#2; ldr r4,[r0,r1]; cmp r4,#0 (arm9)."""
    a = bytes(c.arm9)
    ten = struct.pack('<11I', 10 ** 9, *[10 ** i for i in range(10)])
    t = a.find(ten)
    if t < 0:
        raise SystemExit('tenExponents not found')
    hits = []
    for p in range(0, len(a) - 8, 2):
        w = u16(a, p)
        if (w & 0xFF00) == 0x4800 and a[p + 2:p + 8] == hx(0x00A1, 0x5844, 0x2C00):
            lit = ((c.a9_ram + p + 4) & ~3) + (w & 0xFF) * 4
            if struct.unpack_from('<I', a, lit - c.a9_ram)[0] == c.a9_ram + t:
                hits.append(p + 2)
    if len(hits) != 1:
        raise SystemExit('GFL_WordSetFormatNumber site: %d' % len(hits))
    return hits[0]


def find_pwt(c):
    """The two PokeRegulation_ApplyLevelToParty calls in WbtBattle_SetupBattle (B2W2): [(ovid, ram, offset)], target."""
    out, tgt = [], set()
    for k, ram, d in regions(c)[1:]:
        b = bytes(d)
        p = b.find(hx(0x280B, 0xD005, 0x1C28))
        while p >= 0:
            q1 = p + 6
            if E2.bl_target(b, q1, ram) and (u16(b, q1 + 4) & 0xF807) == 0x6801 and E2.bl_target(b, q1 + 6, ram):
                g, a = E2.bl_target(b, q1, ram), E2.bl_target(b, q1 + 6, ram)
                sites = [q1 + 6]
                for r in range(q1 + 10, q1 + 0x60, 2):
                    if u16(b, r) == 0x1C28 and E2.bl_target(b, r + 2, ram) == g and (u16(b, r + 6) & 0xF807) == 0x6801 \
                            and E2.bl_target(b, r + 8, ram) == a:
                        sites.append(r + 8)
                if len(sites) == 2:
                    out += [(k, ram, s) for s in sites]
                    tgt.add(a)
            p = b.find(hx(0x280B, 0xD005, 0x1C28), p + 2)
    if len(out) != 2 or len(tgt) != 1:
        raise SystemExit('PWT level calls: %d sites' % len(out))
    return out, tgt.pop()


# ------------------------------------------------------------------------------------------ hooks
CUR = {'blocks': []}
LAST = {'edits': []}
_orig_build = B7.build
_orig_helpers = E2.helpers
_orig_wb = C6.Caps.write_back
E2.EXTRA_CAVE = 0x140
C6.CAVE_SIZE = C6.CAVE_SIZE + 0x40     # room for R8NUM (all LEVEL255 builds)
C6.HELPERS['R8NUM'] = E2.arm_words(NUM_HELPER, os.path.join(HERE, 'build', 'common'), 'r8num')


def _helpers(fam, sites, workdir):
    h = _orig_helpers(fam, sites, os.path.join(HERE, 'build', os.path.basename(workdir)))
    if fam == 'bw2':
        h['E2PWT'] = E2.arm_words(PWT_HELPER % (CUR['pwt_target'] | 1), os.path.join(HERE, 'build', os.path.basename(workdir)), 'e2pwt')
    return h


def _wb(self):
    blocks = CUR['blocks']
    ed = []
    if 'LEVEL255' in blocks:
        for k, ram, old, new, what in find_display(self):
            ed.append((k, ram, old, new, what, 'LEVEL255'))
    if 'LEVEL255' in blocks:
        p = find_num(self)
        ed.append((None, self.a9_ram + p, bytes(self.arm9[p:p + 4]).hex(), C6.thumb_blx(self.a9_ram + p, self.cave_code['R8NUM']).hex(),
                   'GFL_WordSetFormatNumber: the field grows when the value has more digits (retail printed ? first) -> ITCM helper R8NUM 0x%08X' % self.cave_code['R8NUM'],
                   'LEVEL255'))
    if 'FACILITY255' in blocks and self.fam == 'bw2':
        for k, ram, p in CUR['pwt_sites']:
            v = self.ov[k]
            ed.append((k, ram + p, bytes(v['data'][p:p + 4]).hex(), C6.thumb_blx(ram + p, self.cave_code['E2PWT']).hex(),
                       'PWT party level by tournament (own tournaments 255; downloaded and first Driftveil retail) -> ITCM helper E2PWT 0x%08X' % self.cave_code['E2PWT'],
                       'FACILITY255'))
    for k, ram, old, new, what, blk in ed:
        d = self.arm9 if k is None else self.ov[k]['data']
        base = self.a9_ram if k is None else self.ov[k]['ram']
        o = ram - base
        if bytes(d[o:o + len(old) // 2]).hex() != old:
            raise SystemExit('R8a site %08X (%s) is not retail' % (ram, what))
        d[o:o + len(new) // 2] = bytes.fromhex(new)
        self.mark(k)
        self.row(blk, self.where('arm9' if k is None else 'overlay %d' % k, k), ram, old, new, what)
    LAST['edits'] = [(('arm9' if k is None else 'ov%d' % k), ram, old, new, what, blk) for k, ram, old, new, what, blk in ed]
    return _orig_wb(self)


def _build(src, blocks, *a, **kw):
    save = dict(CUR)
    CUR['blocks'] = list(blocks)
    if src[0x0C:0x10] in (b'IREO', b'IRDO'):
        from gen5_postgame import Rom
        c = C6.Caps(Rom(bytearray(src)), os.path.join(B7.G5DIR, 'bcaps', 'blz'))
        CUR['pwt_sites'], CUR['pwt_target'] = find_pwt(c)
    try:
        return _orig_build(src, blocks, *a, **kw)
    finally:
        CUR.clear()
        CUR.update(save)


B7.build = _build
E2.helpers = _helpers
C6.Caps.write_back = _wb
