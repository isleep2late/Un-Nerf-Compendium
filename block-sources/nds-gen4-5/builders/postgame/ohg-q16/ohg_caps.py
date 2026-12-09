#!/usr/bin/env python3
import argparse, hashlib, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PG = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(PG, 'caps-gen4'))
sys.path.insert(0, os.path.join(PG, 'caps-gen4', 'tools'))
sys.path.insert(0, os.path.join(PG, 'hacks-gen45-h1', 'gen4'))
import caps_gen4 as C
import asm_growth
import display_gen4 as D
E2 = D.E2

BLOCKS = [
    "LEVEL255",
    "EVTOTAL",
]

NAME = 'Origin HeartGold 4.0.3 (English rc8)'
HACK = 'ohg'
REVISION = 'hack-ohg (rc8)'
RC8_SHA1 = 'a54a647599d59ed0060dfc4375c289d6e041318a'
GAME_CODE = 'IPKJ'
NARC = 'a/0/0/3'
GROWTH_A = 0x0206F0B0
GROWTH_B = 0x0206F168
HIGH_BLOCK = 0x023DC000
CAVE_SPACE_END = 0x023E0000

SITES = [
    ('LEVEL255', 'exp-cap-1', 'arm9', 0x0206EBA2, '6421', 'ff21', 'experience gain stops at the level-cap experience'),
    ('LEVEL255', 'exp-cap-2', 'arm9', 0x0206EBB2, '6421', 'ff21', 'experience gain stops at the level-cap experience'),
    ('LEVEL255', 'levelup-max', 'arm9', 0x02070082, '6421', 'ff21', 'level-up check: experience cap'),
    ('LEVEL255', 'levelup-next', 'arm9', 0x020700A0, '642902d9', '002902d1', 'level-up check: next level'),
    ('LEVEL255', 'levelup-loop', 'arm9', 0x0206B260, '6428', 'ff28', 'level-up move loop runs up to 255 levels'),
    ('LEVEL255', 'candy-check', 'arm9', 0x0208F66A, '6428', 'ff28', 'Rare Candy usable below the cap'),
    ('LEVEL255', 'candy-apply', 'arm9', 0x0208FBB8, '6428', 'ff28', 'Rare Candy applies below the cap'),
    ('LEVEL255', 'summary-info', 'arm9', 0x0208C526, '6428', 'ff28', 'summary: experience to next level'),
    ('LEVEL255', 'summary-data', 'arm9', 0x02088DB8, '6429', 'ff29', 'summary: next-level experience'),
    ('LEVEL255', 'summary-bar', 'arm9', 0x02089632, '6428', 'ff28', 'summary: experience bar'),
    ('LEVEL255', 'daycare', 'arm9', 0x0206B2C0, '6428', 'ff28', 'Day Care: experience below the cap'),
    ('LEVEL255', 'bparty-init', 'ov9', 0x021E5EFA, '6429', 'ff29', 'battle party screen: next-level experience'),
    ('LEVEL255', 'bparty-bar', 'ov9', 0x021E62D2, '6429', 'ff29', 'battle party screen: experience bar'),
    ('LEVEL255', 'bparty-text', 'ov9', 0x021E70B8, '6428', 'ff28', 'battle party screen: experience to next level'),
    ('LEVEL255', 'pokewalker', 'ov103', 0x021ED922, '6428', 'ff28', 'Pokewalker return: experience below the cap'),
    ('LEVEL255', 'battle-addexp', 'ov14', 0x02218898, '642f', 'ff2f', 'battle (hack engine): experience added below the cap'),
    ('LEVEL255', 'battle-expmax', 'ov14', 0x0221F71A, '6428', 'ff28', 'battle (hack engine): no experience only at the cap'),
    ('LEVEL255', 'healthbox-bar', 'ov14', 0x02210D78, '6428', 'ff28', 'battle (hack engine): experience bar'),
    ('EVTOTAL', 'vitamin-check', 'arm9', 0x0208FA34, 'fe010000', 'fa050000', 'vitamins: total check'),
    ('EVTOTAL', 'vitamin-apply', 'arm9', 0x02090258, 'fe010000', 'fa050000', 'vitamins: total clamp'),
    ('EVTOTAL', 'ev-total', 'arm9', 0x02072310, 'fe010000', 'fa050000', 'EV total helper: clamp of the summed EVs'),
    ('EVTOTAL', 'ev-gain', 'arm9', 0x02072340, 'fe010000', 'fa050000', 'EV gain helper (battle EV gain): total'),
]


def u16(b, o):
    return struct.unpack_from('<H', b, o)[0]


def u32(b, o):
    return struct.unpack_from('<I', b, o)[0]


def padded_size(n):
    start = (n + 0x1FF) & ~0x1FF
    return (start + 4 * 256 * 8 + 0x200 + 0x1FF) & ~0x1FF


def find_display(d):
    edits = []
    m = C.load(d, 'arm9')
    b, ram = bytes(m['data']), m['ram']
    lw_pat = D.hx(0x227F, 0x0600, 0x4391, 0x0E02, 0x207F, 0x4010, 0x4308)
    hits = [p for p in range(0, len(b) - 16, 2) if b[p:p + 14] == lw_pat and (u16(b, p - 2) & 0xF800) == 0x7800 and u16(b, p - 2) & 0x07C0 == 18 << 6]
    if len(hits) != 1:
        raise SystemExit('summary level write: %d sites' % len(hits))
    lw = hits[0]
    edits.append(('arm9', ram + lw, '7f22', 'ff22', 'summary: level write keeps all 8 bits (bic mask 0x7F -> 0xFF)'))
    edits.append(('arm9', ram + lw + 8, '7f20', 'ff20', 'summary: level write keeps all 8 bits (and mask 0x7F -> 0xFF)'))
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
    if not E2.bl_target(b, t + 10, ram) or (u16(b, t + 14) & 0xFFC7) != 0x7CC1:
        raise SystemExit('summary gender write not right after the hide-gender write')
    edits.append(('arm9', ram + hp + 8, b[hp + 8:hp + 10].hex(), 'c046', 'summary: hide-gender FALSE path no longer clears bit 7 of the level byte (nop)'))
    edits.append(('arm9', ram + t, b[t:t + 4].hex(), D.hx(0x2002, 0xE004).hex(), 'summary: hide-gender TRUE path writes gender 2 (no sign) and skips GetGender'))
    pr = D.lv7_pairs(b, ram, lw, lw + 0x3C00)
    lv = [x for x in pr if x[2] == 'LV7']
    bt = [x for x in pr if x[2] == 'BIT7']
    if len(lv) != 5 or len(bt) != 1:
        raise SystemExit('summary reads: %d level, %d hide-gender (expected 5, 1)' % (len(lv), len(bt)))
    for p, k, _ in lv:
        x, y = u16(b, p), u16(b, p + k)
        edits.append(('arm9', ram + p, b[p:p + 2].hex(), D.H(x - 0x40).hex(), 'summary: level read lsl #25 -> #24'))
        edits.append(('arm9', ram + p + k, b[p + k:p + k + 2].hex(), D.H(y - 0x40).hex(), 'summary: level read lsr #25 -> #24'))
    p = bt[0][0]
    edits.append(('arm9', ram + p, b[p:p + 2].hex(), D.H(0x2000 | ((u16(b, p) & 7) << 8)).hex(), 'summary: hide-gender read returns 0 (the gender field carries it now)'))
    tabs = []
    q = 0
    while True:
        q = b.find(D.POW10, q)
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
                if u32(b, lit - ram) == tab - 4:
                    sfi.append(p)
    if len(sfi) != 1:
        raise SystemExit('String_FormatInt power-of-ten load: %d sites' % len(sfi))
    edits.append(('arm9', ram + sfi[0] + 2, b[sfi[0] + 2:sfi[0] + 6].hex(), 'CAVE:h_r8a_sfi', 'String_FormatInt: field grows to fit the value (bl h_r8a_sfi instead of the power-of-ten load)'))
    reg = 'ov9'
    m = C.load(d, reg)
    b, ram = bytes(m['data']), m['ram']
    hits = [p for p in range(0, len(b) - 16, 2) if b[p:p + 14] == lw_pat and b[p - 2:p] == D.H(0x5D71) and b[p + 14:p + 16] == D.H(0x5570)]
    if len(hits) != 1:
        raise SystemExit('battle party level write: %d sites' % len(hits))
    lw = hits[0]
    edits.append((reg, ram + lw, '7f22', 'ff22', 'battle party: level write keeps all 8 bits (bic mask)'))
    edits.append((reg, ram + lw + 8, '7f20', 'ff20', 'battle party: level write keeps all 8 bits (and mask)'))
    old = D.hx(0x2801, 0x5D71, 0xD103, 0x2080, 0x4381, 0x5571, 0xE002, 0x2080, 0x4308, 0x5570)
    hp = b.find(old, lw, lw + 0x60)
    if hp < 0:
        raise SystemExit('battle party hide-gender write not found')
    new = D.hx(0x3601, 0x5D71, 0x2204, 0x4391, 0x2801, 0xD000, 0x4311, 0x5571, 0x46C0, 0x46C0)
    edits.append((reg, ram + hp, old.hex(), new.hex(), 'battle party: hide-gender flag stored as gender bit 2 instead of bit 7 of the level byte'))
    gw = b.find(D.hx(0x5D71, 0x2207, 0x4391, 0x2207, 0x4010, 0x4308, 0x5570), hp, hp + 0x40)
    if gw < 0:
        raise SystemExit('battle party gender write not found')
    edits.append((reg, ram + gw + 2, '0722', '0322', 'battle party: gender write keeps bit 2 (bic mask 7 -> 3)'))
    edits.append((reg, ram + gw + 6, '0722', '0322', 'battle party: gender write keeps bit 2 (and mask 7 -> 3)'))
    pr = D.lv7_pairs(b, ram, 0, len(b) - 8)
    lv = [x for x in pr if x[2] == 'LV7']
    bt = [x for x in pr if x[2] == 'BIT7' and (u16(b, x[0] - 2) & 0xFFC0) == 0x7D80]
    if len(lv) != 6 or len(bt) != 2:
        raise SystemExit('battle party reads: %d level, %d hide-gender (expected 6, 2)' % (len(lv), len(bt)))
    for p, k, _ in lv:
        x, y = u16(b, p), u16(b, p + k)
        edits.append((reg, ram + p, b[p:p + 2].hex(), D.H(x - 0x40).hex(), 'battle party: level read lsl #25 -> #24'))
        edits.append((reg, ram + p + k, b[p + k:p + k + 2].hex(), D.H(y - 0x40).hex(), 'battle party: level read lsr #25 -> #24'))
    for p, k, _ in bt:
        edits.append((reg, ram + p, b[p:p + 2].hex(), D.H(0x2000 | ((u16(b, p) & 7) << 8)).hex(), 'battle party: hide-gender read returns 0 (gender bit 2 carries it now)'))
    return edits


def high_block(a, ram):
    mp = E2.mp_of(a)
    ls, le = u32(a, mp) - ram, u32(a, mp + 4) - ram
    blocks = [struct.unpack_from('<3I', a, o) for o in range(ls, le, 12)]
    if not blocks or blocks[-1][0] != HIGH_BLOCK or blocks[-1][2] != 0:
        raise SystemExit('the last autoload block is not the hack block at %08X' % HIGH_BLOCK)
    src = u32(a, mp + 8) - ram + sum(x[1] for x in blocks[:-1])
    if src + blocks[-1][1] != ls:
        raise SystemExit('the hack block data does not end at the autoload list')
    return mp, ls, le, blocks[-1]


def cave_base(d):
    m = C.load(d, 'arm9')
    mp, ls, le, (dest, size, bss) = high_block(m['data'], m['ram'])
    base = (dest + size + 0x1F) & ~0x1F
    return base, dest + size


def install_cave(d, blob):
    m = C.load(d, 'arm9')
    a, ram = bytearray(m['data']), m['ram']
    if m['comp']:
        raise SystemExit('this build expects an uncompressed ARM9')
    mp, ls, le, (dest, size, bss) = high_block(a, ram)
    base = (dest + size + 0x1F) & ~0x1F
    chunk = b'\0' * (base - dest - size) + bytes(blob)
    chunk += b'\0' * ((-len(chunk)) % 4)
    n = len(chunk)
    if dest + size + n > CAVE_SPACE_END:
        raise SystemExit('the cave does not fit below %08X' % CAVE_SPACE_END)
    a[ls:ls] = chunk
    ls += n
    le += n
    struct.pack_into('<I', a, le - 12 + 4, size + n)
    struct.pack_into('<I', a, mp, ram + ls)
    struct.pack_into('<I', a, mp + 4, ram + le)
    a9, old = u32(d, 0x20), u32(d, 0x2C)
    foot = bytes(d[a9 + old:a9 + old + 12])
    if foot[:4] != bytes.fromhex('2106c0de'):
        raise SystemExit('ARM9 footer not found')
    limit = u32(d, 0x50) if u32(d, 0x50) > a9 else min(u32(d, 0x30), u32(d, 0x40))
    if a9 + len(a) + 12 > limit:
        raise SystemExit('ARM9 with the cave does not fit before 0x%X' % limit)
    d[a9:a9 + len(a)] = a
    d[a9 + len(a):a9 + len(a) + 12] = foot
    struct.pack_into('<I', d, 0x2C, len(a))
    return dict(cave=base, size=n, arm9_size=len(a))


def build(src, blocks, workdir):
    d = bytearray(src)
    if bytes(d[0x0C:0x10]).decode('ascii', 'replace') != GAME_CODE or d[0x1E] != 0:
        raise SystemExit('not %s (game code %s rev 0)' % (NAME, GAME_CODE))
    if hashlib.sha1(src).hexdigest() == RC8_SHA1:
        d += b'\xff' * (padded_size(len(src)) - len(src))
    regs = {}
    plan = []
    for blk, sid, reg, addr, old, new, what in SITES:
        if blk not in blocks:
            continue
        if reg not in regs:
            regs[reg] = C.load(d, reg)
        mm = regs[reg]
        o = addr - mm['ram']
        cur = bytes(mm['data'][o:o + len(old) // 2]).hex()
        if cur == new:
            raise SystemExit('block %s site %s at %08X is already patched; nothing written' % (blk, sid, addr))
        if cur != old:
            raise SystemExit('block %s site %s at %08X does not hold the expected bytes; nothing written' % (blk, sid, addr))
        plan.append((blk, sid, reg, addr, old, new, what))
    narc = None
    cave = None
    if 'LEVEL255' in blocks:
        a9 = regs.get('arm9') or C.load(d, 'arm9')
        regs['arm9'] = a9
        oa, na, ob, nb, info = asm_growth.build(a9['data'], a9['ram'], GROWTH_A, GROWTH_B)
        plan.append(('LEVEL255', 'growth-exp', 'arm9', GROWTH_A + 0x1C, oa.hex(), na.hex(), 'experience lookup reads a 256-level table'))
        plan.append(('LEVEL255', 'growth-level', 'arm9', GROWTH_B, ob.hex(), nb.hex(), 'level from experience scans 255 levels'))
        base, _ = cave_base(d)
        blob, syms = E2.assemble(D.HELPER, base, workdir, 'cave-ohg')
        cave = (blob, syms)
        for reg, ram, old, new, what in find_display(d):
            if new.startswith('CAVE:'):
                new = E2.bl(ram, syms[new[5:]]).hex()
            plan.append(('LEVEL255', 'display', reg, ram, old, new, what))
        fid = C.fnt_id(d, NARC)
        s, e = C.file_range(d, fid)
        head, btnf, files = C.narc_parse(bytes(d[s:e]))
        narc = (fid, C.narc_build(head, btnf, C.growth_tables(files)))
    for blk, sid, reg, addr, old, new, what in plan:
        if reg not in regs:
            regs[reg] = C.load(d, reg)
        mm = regs[reg]
        o = addr - mm['ram']
        if bytes(mm['data'][o:o + len(old) // 2]).hex() != old:
            raise SystemExit('%s %s at %08X changed under another edit' % (blk, sid, addr))
        mm['data'][o:o + len(new) // 2] = bytes.fromhex(new)
    for reg in sorted(set(p[2] for p in plan)):
        C.repack(d, regs[reg], [])
    info = {}
    if cave:
        info['cave'] = install_cave(d, cave[0])
    if narc:
        info['growth_at'] = C.replace_file(d, narc[0], narc[1])
    struct.pack_into('<H', d, 0x15E, C.crc16(bytes(d[0:0x15E])))
    return bytes(d), plan, info


def signature_rows(src, plan, variant='LIVE,POOL'):
    rows = []
    mods = {}
    for blk, sid, reg, addr, old, new, what in plan:
        if reg not in mods:
            mods[reg] = C.load(bytearray(src), reg)
        m = mods[reg]
        off = m['off'] + addr - m['ram']
        rows.append({"game": NAME, "revision": REVISION, "block": blk,
                     "where": "%s RAM 0x%08X (%s); ROM file offset is the offset field" % (reg, addr, sid),
                     "offset": off, "ram": "0x%08X" % addr, "retail_hex": old, "patched_hex": new, "hack": HACK, "variant": variant})
    if any(p[0] == 'LEVEL255' for p in plan):
        rows.append({"game": NAME, "revision": REVISION, "block": "LEVEL255", "where": "romfs %s, offset in the file: BTAF entry of member 0 (start, end)" % NARC,
                     "offset": 0x1C, "retail_hex": "0000000094010000", "patched_hex": "0000000000040000", "hack": HACK, "variant": variant})
    return rows


def main():
    ap = argparse.ArgumentParser(description="Un-Nerf LEVEL255 and EVTOTAL for Origin HeartGold 4.0.3 (English translation rc8)")
    ap.add_argument("rom")
    ap.add_argument("--out")
    ap.add_argument("--blocks", help="comma list; default is the BLOCKS list at the top of this file")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    blocks = [b.strip() for b in a.blocks.split(",") if b.strip()] if a.blocks is not None else list(BLOCKS)
    for b in blocks:
        if b not in ("LEVEL255", "EVTOTAL"):
            raise SystemExit("unknown block %r" % b)
    src = open(a.rom, 'rb').read()
    out, plan, info = build(src, blocks, os.path.join(HERE, 'build'))
    print("%s: %d edits for %s %s" % (NAME, len(plan), ",".join(blocks), info))
    if a.check:
        return 0
    if not a.out:
        raise SystemExit("give --out")
    if os.path.abspath(a.out) == os.path.abspath(a.rom):
        raise SystemExit("refusing to overwrite the input")
    open(a.out, 'wb').write(out)
    print("output %s\nsha1   %s" % (a.out, hashlib.sha1(out).hexdigest()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
