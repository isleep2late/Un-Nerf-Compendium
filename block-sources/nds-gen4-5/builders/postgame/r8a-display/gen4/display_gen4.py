#!/usr/bin/env python3
"""Lane R8a: Gen 4 (Diamond, Pearl, Platinum, HeartGold, SoulSilver) level and number display for LEVEL255. UNTESTED DRAFT.

Part of the LEVEL255 block (comment LEVEL255 out in ../../e2-gen45/gen4/blocks_gen4.py BLOCKS, or pass --blocks, and
none of this is applied). Sites are found by their code shape in each ROM and checked against retail bytes.

1. Summary screen (arm9): the level was a 7-bit field beside the hide-gender bit. The level now uses the whole byte
   (write mask 0x7F -> 0xFF, every read lsl/lsr #25 -> #24). The hide-gender bit is gone: when the game would hide
   the sign (Nidoran with its own name sign, eggs) the gender field is written as 2 (genderless), so no sign is drawn;
   the hide-gender read returns 0.
2. Battle party screen (overlay): same 7-bit level field. The level uses the whole byte. The hide-gender flag moves to
   bit 2 of the 3-bit gender field (genders are 0, 1, 2, so bit 2 is free); the gender write keeps that bit (mask 7 ->
   3). The screen draws a sign only for gender 0 or 1, so 4-6 draw none. The hide-gender reads return 0.
3. Numbers printed through String_FormatInt (summary HP, stats and experience, battle party stats, level-up stat
   windows, every StringTemplate number): when the value has more digits than the field, the field grows to fit
   (retail printed '?' as the first digit). Helper h_r8a_sfi in the ITCM cave.
"""
import os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
E2DIR = os.path.join(HERE, '..', '..', 'e2-gen45', 'gen4')
sys.path.insert(0, os.path.join(HERE, '..', '..', 'blocks7-gen4', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'caps-gen4'))
sys.path.insert(0, E2DIR)
import blocks_gen4 as B7   # noqa: E402  (lane E2 source, unchanged)
import e2gen4 as E2        # noqa: E402

HELPER = r'''
	.align 2
	.thumb_func
	.global h_r8a_sfi
h_r8a_sfi:                      @ String_FormatInt: r1 = maxDigits*4, r6 = value (>= 0); returns r4 = 10^(digits-1)
	push {r2, r3}
	lsrs r1, r1, #2
	adr r2, r8a_pow10
1:	cmp r1, #10
	bhs 2f
	lsls r3, r1, #2
	ldr r3, [r2, r3]
	cmp r6, r3
	blt 2f
	adds r1, r1, #1
	b 1b
2:	subs r1, r1, #1
	lsls r1, r1, #2
	ldr r4, [r2, r1]
	pop {r2, r3}
	bx lr
	.align 2
r8a_pow10:
	.word 1, 10, 100, 1000, 10000, 100000, 1000000, 10000000, 100000000, 1000000000
'''

POW10 = struct.pack('<10I', *[10 ** i for i in range(10)])
REG = {'DP': 'ov9', 'PT': 'ov13', 'HG': 'ov8'}   # battle party screen overlay


def H(x):
    return struct.pack('<H', x)


def hx(*xs):
    return b''.join(H(x) for x in xs)


def lv7_pairs(b, ram, s, e):
    """lsls rX,rY,#25 + lsrs rZ,rX,#25 within 6 bytes (7-bit field reads) and lsls #24 + lsrs #31 (bit 7 reads)."""
    out = []
    for p in range(s, e, 2):
        x = struct.unpack_from('<H', b, p)[0]
        if x >> 11 != 0 or (x >> 6) & 31 not in (24, 25):
            continue
        imm = (x >> 6) & 31
        for k in (2, 4, 6):
            y = struct.unpack_from('<H', b, p + k)[0]
            if y >> 11 == 1 and ((y >> 6) & 31) == (25 if imm == 25 else 31) and ((y >> 3) & 7) == (x & 7):
                out.append((p, k, 'LV7' if imm == 25 else 'BIT7'))
                break
    return out


def find_all(d, g):
    """Returns a list of (reg, ram, old_hex, new_hex, what)."""
    edits = []
    # ---------------------------------------------------------------- summary screen (arm9)
    m = B7.C6.load(d, 'arm9')
    b, ram = bytes(m['data']), m['ram']
    lw_pat = hx(0x227F, 0x0600, 0x4391, 0x0E02, 0x207F, 0x4010, 0x4308)
    hits = [p for p in range(0, len(b) - 16, 2) if b[p:p + 14] == lw_pat and (struct.unpack_from('<H', b, p - 2)[0] & 0xF800) == 0x7800]
    hits = [p for p in hits if struct.unpack_from('<H', b, p - 2)[0] & 0x07C0 == 18 << 6]
    if len(hits) != 1:
        raise SystemExit('summary level write: %d sites' % len(hits))
    lw = hits[0]
    edits.append(('arm9', ram + lw, '7f22', 'ff22', 'summary: level write keeps all 8 bits (bic mask 0x7F -> 0xFF)'))
    edits.append(('arm9', ram + lw + 8, '7f20', 'ff20', 'summary: level write keeps all 8 bits (and mask 0x7F -> 0xFF)'))
    # hide-gender paths: bne; ldrb r1,[rB,#18]; movs r0,#0x80; bics r1,r0; strb r1,[rB,#18]; b +3;
    #                     ldrb r1,[rB,#18]; movs r0,#0x80; orrs r0,r1; strb r0,[rB,#18]; adds r0,rM; bl GetGender; ldrb r1,[rB,#19]
    hp = None
    for p in range(lw, lw + 0x80, 2):
        w = struct.unpack_from('<10H', b, p)
        if (w[0] & 0xFF00) == 0xD100 and (w[1] & 0xFFC7) == 0x7C81 and w[2] == 0x2080 and w[3] == 0x4381 and (w[4] & 0xFFC7) == 0x7481 \
                and w[5] == 0xE003 and (w[6] & 0xFFC7) == 0x7C81 and w[7] == 0x2080 and w[8] == 0x4308 and (w[9] & 0xFFC7) == 0x7480:
            hp = p
            break
    if hp is None:
        raise SystemExit('summary hide-gender write not found')
    t = hp + 12
    if not E2.bl_target(b, t + 10, ram) or (struct.unpack_from('<H', b, t + 14)[0] & 0xFFC7) != 0x7CC1:
        raise SystemExit('summary gender write not right after the hide-gender write')
    edits.append(('arm9', ram + hp + 8, b[hp + 8:hp + 10].hex(), 'c046',
                  'summary: hide-gender FALSE path no longer clears bit 7 of the level byte (nop)'))
    edits.append(('arm9', ram + t, b[t:t + 4].hex(), hx(0x2002, 0xE004).hex(),
                  'summary: hide-gender TRUE path writes gender 2 (no sign) and skips GetGender'))
    pr = [x for x in lv7_pairs(b, ram, lw, lw + 0x3800)]
    lv = [x for x in pr if x[2] == 'LV7']
    bt = [x for x in pr if x[2] == 'BIT7']
    if len(lv) != 5 or len(bt) != 1:
        raise SystemExit('summary reads: %d level, %d hide-gender (expected 5, 1)' % (len(lv), len(bt)))
    for p, k, _ in lv:
        x, y = struct.unpack_from('<H', b, p)[0], struct.unpack_from('<H', b, p + k)[0]
        edits.append(('arm9', ram + p, b[p:p + 2].hex(), H(x - 0x40).hex(), 'summary: level read lsl #25 -> #24'))
        edits.append(('arm9', ram + p + k, b[p + k:p + k + 2].hex(), H(y - 0x40).hex(), 'summary: level read lsr #25 -> #24'))
    p = bt[0][0]
    x = struct.unpack_from('<H', b, p)[0]
    edits.append(('arm9', ram + p, b[p:p + 2].hex(), H(0x2000 | ((x & 7) << 8)).hex(),
                  'summary: hide-gender read returns 0 (the gender field carries it now)'))
    # ---------------------------------------------------------------- String_FormatInt (arm9)
    tabs = []
    q = 0
    while True:
        q = b.find(POW10, q)
        if q < 0:
            break
        tabs.append(ram + q)
        q += 4
    sfi = []
    for tab in tabs:
        for p in range(0, len(b) - 12, 2):
            w = struct.unpack_from('<6H', b, p)
            if w[0] == 0x0081 and (w[1] & 0xFF00) == 0x4800 and w[2] == 0x5844 and w[3] == 0x2C00 and w[5] == 0x1C30:
                lit = ((ram + p + 2 + 4) & ~3) + (w[1] & 0xFF) * 4
                if struct.unpack_from('<I', b, lit - ram)[0] == tab - 4:
                    sfi.append(p)
    if len(sfi) != 1:
        raise SystemExit('String_FormatInt power-of-ten load: %d sites' % len(sfi))
    edits.append(('arm9', ram + sfi[0] + 2, b[sfi[0] + 2:sfi[0] + 6].hex(), 'CAVE:h_r8a_sfi',
                  'String_FormatInt: field grows to fit the value (bl h_r8a_sfi instead of the power-of-ten load)'))
    # ---------------------------------------------------------------- battle party screen (overlay)
    reg = REG[g]
    m = B7.C6.load(d, reg)
    b, ram = bytes(m['data']), m['ram']
    hits = [p for p in range(0, len(b) - 16, 2) if b[p:p + 14] == lw_pat and b[p - 2:p] == H(0x5D71) and b[p + 14:p + 16] == H(0x5570)]
    if len(hits) != 1:
        raise SystemExit('battle party level write: %d sites' % len(hits))
    lw = hits[0]
    edits.append((reg, ram + lw, '7f22', 'ff22', 'battle party: level write keeps all 8 bits (bic mask)'))
    edits.append((reg, ram + lw + 8, '7f20', 'ff20', 'battle party: level write keeps all 8 bits (and mask)'))
    old = hx(0x2801, 0x5D71, 0xD103, 0x2080, 0x4381, 0x5571, 0xE002, 0x2080, 0x4308, 0x5570)
    hp = b.find(old, lw, lw + 0x60)
    if hp < 0:
        raise SystemExit('battle party hide-gender write not found')
    new = hx(0x3601,            # adds r6,#1        -> the gender byte (+27)
             0x5D71,            # ldrb r1,[r6,r5]
             0x2204,            # movs r2,#4
             0x4391,            # bics r1,r2        clear the hide flag (gender bit 2)
             0x2801,            # cmp r0,#1         PRINT_GENDER == TRUE -> keep clear
             0xD000,            # beq +0
             0x4311,            # orrs r1,r2        hide: set gender bit 2
             0x5571,            # strb r1,[r6,r5]
             0x46C0, 0x46C0)    # nop; nop  (r6 is set again right after)
    edits.append((reg, ram + hp, old.hex(), new.hex(),
                  'battle party: hide-gender flag stored as gender bit 2 instead of bit 7 of the level byte'))
    gw = b.find(hx(0x5D71, 0x2207, 0x4391, 0x2207, 0x4010, 0x4308, 0x5570), hp, hp + 0x40)
    if gw < 0:
        raise SystemExit('battle party gender write not found')
    edits.append((reg, ram + gw + 2, '0722', '0322', 'battle party: gender write keeps bit 2 (bic mask 7 -> 3)'))
    edits.append((reg, ram + gw + 6, '0722', '0322', 'battle party: gender write keeps bit 2 (and mask 7 -> 3)'))
    pr = lv7_pairs(b, ram, 0, len(b) - 8)
    lv = [x for x in pr if x[2] == 'LV7']
    bt = [x for x in pr if x[2] == 'BIT7' and (struct.unpack_from('<H', b, x[0] - 2)[0] & 0xFFC0) == 0x7D80]
    if len(lv) != 6 or len(bt) != 2:
        raise SystemExit('battle party reads: %d level, %d hide-gender (expected 6, 2)' % (len(lv), len(bt)))
    for p, k, _ in lv:
        x, y = struct.unpack_from('<H', b, p)[0], struct.unpack_from('<H', b, p + k)[0]
        edits.append((reg, ram + p, b[p:p + 2].hex(), H(x - 0x40).hex(), 'battle party: level read lsl #25 -> #24'))
        edits.append((reg, ram + p + k, b[p + k:p + k + 2].hex(), H(y - 0x40).hex(), 'battle party: level read lsr #25 -> #24'))
    for p, k, _ in bt:
        x = struct.unpack_from('<H', b, p)[0]
        edits.append((reg, ram + p, b[p:p + 2].hex(), H(0x2000 | ((x & 7) << 8)).hex(),
                      'battle party: hide-gender read returns 0 (gender bit 2 carries it now)'))
    return edits


# ------------------------------------------------------------------------------------------ hook into lane E2's build
CUR = {'blocks': []}
_orig_plan = E2.plan
_orig_apply = B7.apply_blocks
E2.HELPERS = E2.HELPERS + HELPER
LAST = {}


def _plan(d, g, with_f255, with_fh, workdir):
    workdir = os.path.join(HERE, 'build', os.path.basename(workdir))   # never write into lane E2's folder
    r = _orig_plan(d, g, with_f255, with_fh, workdir)
    if 'LEVEL255' in CUR['blocks']:
        if not r['cave_syms']:
            raise SystemExit('no ITCM cave to hold h_r8a_sfi')
        ed = []
        for reg, ram, old, new, what in find_all(d, g):
            if new.startswith('CAVE:'):
                new = E2.bl(ram, r['cave_syms'][new[5:]]).hex()
            ed.append((reg, ram, old, new, what, 'LEVEL255'))
        r['edits'] = r['edits'] + ed
        LAST['edits'] = ed
    else:
        LAST['edits'] = []
    LAST['cave_syms'] = r['cave_syms']
    return r


def _apply(src, blocks):
    CUR['blocks'] = list(blocks)
    return _orig_apply(src, blocks)


E2.plan = _plan
B7.apply_blocks = _apply
