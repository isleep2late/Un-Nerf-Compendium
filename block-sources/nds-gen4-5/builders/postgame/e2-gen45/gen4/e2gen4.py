"""Lane E2 (2026-12-02) for Diamond, Pearl, Platinum, HeartGold, SoulSilver. UNTESTED DRAFT.

FACILITY255 with a per-facility mode check (solo modes 255, multi and link modes retail) and the
FACILITYHACKMONS EV split (pool sets carry 255 per flagged stat).

Code that needs room lives in a code cave in ITCM: the ARM9 ITCM autoload block grows by the cave,
the ITCM arena start moves past it, and the ARM9 overlay table moves to a fixed spot after the
REMATCH region so the larger ARM9 fits in front of the first file.
"""
import os, re, struct, subprocess, tempfile, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'caps-gen4'))
import caps_gen4 as C6          # noqa: E402

ITCM = 0x01FF8000
EV_OLD, EV_NEW = 510, 6 * 255   # frontier EV split: (EV_NEW / flagged stats) capped at 255 -> 255 per flagged stat


def u16(b, o):
    return struct.unpack_from('<H', b, o)[0]


def u32(b, o):
    return struct.unpack_from('<I', b, o)[0]


def bl(src, dst):
    off = dst - (src + 4)
    if not -0x400000 <= off < 0x400000 or off & 1:
        raise SystemExit('BL from %08X to %08X is out of range' % (src, dst))
    off >>= 1
    return struct.pack('<HH', 0xF000 | ((off >> 11) & 0x7FF), 0xF800 | (off & 0x7FF))


def bl_target(b, p, ram):
    h1, h2 = u16(b, p), u16(b, p + 2)
    if (h1 & 0xF800) != 0xF000 or (h2 & 0xF800) != 0xF800:
        return None
    off = ((h1 & 0x7FF) << 12) | ((h2 & 0x7FF) << 1)
    if off & 0x400000:
        off -= 0x800000
    return ram + p + 4 + off


def assemble(src, base, workdir, tag):
    """Assemble Thumb source at a fixed address; returns (blob, symbols)."""
    os.makedirs(workdir, exist_ok=True)
    s = os.path.join(workdir, tag + '.s')
    o = os.path.join(workdir, tag + '.o')
    e = os.path.join(workdir, tag + '.elf')
    b = os.path.join(workdir, tag + '.bin')
    open(s, 'w').write('\t.syntax unified\n\t.cpu arm946e-s\n\t.thumb\n\t.text\n' + src + '\n')
    subprocess.run(['arm-none-eabi-as', '-mcpu=arm946e-s', '-mthumb', s, '-o', o], check=True)
    subprocess.run(['arm-none-eabi-ld', '-e', '0', '-Ttext=0x%08X' % base, '-o', e, o], check=True)
    subprocess.run(['arm-none-eabi-objcopy', '-O', 'binary', '-j', '.text', e, b], check=True)
    syms = {}
    for line in subprocess.run(['arm-none-eabi-nm', e], check=True, capture_output=True, text=True).stdout.splitlines():
        p = line.split()
        if len(p) == 3:
            syms[p[2]] = int(p[0], 16)
    subprocess.run(['arm-none-eabi-objdump', '-d', e], check=True, stdout=open(os.path.join(workdir, tag + '.dis'), 'w'))
    return open(b, 'rb').read(), syms


# ============================================================================================ ITCM cave
def mp_of(a):
    k = bytes(a).find(bytes.fromhex('2106c0dedec00621'))
    if k < 0:
        raise SystemExit('arm9 module parameters not found')
    return k - 0x1C


def cave_addr(d):
    """The ITCM arena start (the address right after the ITCM autoload block and its bss) is where the cave goes."""
    m = C6.load(d, 'arm9')
    a, ram = m['data'], m['ram']
    mp = mp_of(a)
    lst = u32(a, mp) - ram
    dest, size, bss = struct.unpack_from('<3I', a, lst)
    if dest != ITCM:
        raise SystemExit('first autoload block is not ITCM')
    end = dest + size + bss
    hits = [i for i in range(0, len(a) - 3, 4) if end <= u32(a, i) <= end + 0x40 and u32(a, i) % 0x20 == 0]
    if len(hits) != 1:
        raise SystemExit('ITCM arena start literal found %d times' % len(hits))
    return u32(a, hits[0]), ram + hits[0]


def install_cave(d, blob, ovt_at):
    """Insert blob at the ITCM arena start (copied by the ARM9 autoload), move the arena start past it,
    rewrite ARM9 (recompressed when it was compressed) and move the ARM9 overlay table to ovt_at."""
    m = C6.load(d, 'arm9')
    a, ram, comp = bytearray(m['data']), m['ram'], m['comp']
    mp = mp_of(a)
    lst = u32(a, mp) - ram
    start = u32(a, mp + 8) - ram
    dest, size, bss = struct.unpack_from('<3I', a, lst)
    cave, lit_ram = cave_addr(d)
    pad = cave - (dest + size)
    if bss and pad < bss:
        raise SystemExit('ITCM bss in the way')
    chunk = b'\0' * pad + bytes(blob)
    chunk += b'\0' * ((-len(chunk)) % 0x20)
    n = len(chunk)
    a[start + size:start + size] = chunk
    lst += n
    struct.pack_into('<I', a, lst + 4, size + n)
    struct.pack_into('<I', a, lst + 8, 0)
    struct.pack_into('<I', a, mp, u32(a, mp) + n)
    struct.pack_into('<I', a, mp + 4, u32(a, mp + 4) + n)
    li = lit_ram - ram
    if u32(a, li) != cave:
        raise SystemExit('arena literal moved')
    struct.pack_into('<I', a, li, dest + size + n)
    if comp:
        packed = bytearray(C6.cc.compress(bytes(a), True))
        if bytes(packed[:0x4000]) != bytes(a[:0x4000]):
            raise SystemExit('arm9 head changed in compression')
        struct.pack_into('<I', packed, mp + 0x14, ram + len(packed))
        struct.pack_into('<I', a, mp + 0x14, ram + len(packed))
        if C6.cc.decompress(bytes(packed)) != bytes(a) or C6.unblz(bytes(packed)) != bytes(a):
            raise SystemExit('arm9 recompression check failed')
    else:
        packed = a
    a9 = u32(d, 0x20)
    ovt, ovtsz = u32(d, 0x50), u32(d, 0x54)
    fat, fsz = u32(d, 0x48), u32(d, 0x4C)
    starts = [u32(d, fat + 8 * i) for i in range(fsz // 8) if u32(d, fat + 8 * i + 4) > u32(d, fat + 8 * i)]
    starts += [u32(d, 0x30), u32(d, 0x40), u32(d, 0x48)]
    limit = min(s for s in starts if s > a9)
    if a9 + len(packed) > limit:
        raise SystemExit('ARM9 with the cave (%X bytes) does not fit before 0x%X' % (len(packed), limit))
    if ovt_at % 0x200 or set(d[ovt_at:ovt_at + ovtsz]) - {0xFF}:
        raise SystemExit('overlay table slot 0x%X is not free' % ovt_at)
    d[ovt_at:ovt_at + ovtsz] = d[ovt:ovt + ovtsz]
    d[a9:limit] = b'\xff' * (limit - a9)
    d[a9:a9 + len(packed)] = packed
    struct.pack_into('<I', d, 0x2C, len(packed))
    struct.pack_into('<I', d, 0x50, ovt_at)
    return dict(cave=cave, cave_size=n - pad, arena_literal=lit_ram, arena_new=dest + size + n, arm9_size=len(packed),
                ovt_from=ovt, ovt_to=ovt_at, ovt_size=ovtsz)


# ============================================================================================ site finders
def facility_module(d, g):
    return {'DP': 'ov6', 'PT': 'ov104', 'HG': 'ov80'}[g]


def find_player_rules(b, ram):
    """'if (level > 50) set level 50' in the facility code: cmp r0,#50; bls; adds r0,r4,#0; movs r1,#5; movs r2,#0; bl;
    movs r1,#50; bl GetExpAt.  Variant: g = struct from [r6] (Castle/Arcade, type at +16), t = Tower (r5, party size at +14)."""
    out = []
    for m in re.finditer(rb'\x32\x28.\xD9\x20\x1C\x05\x21\x00\x22....\x32\x21....', b, re.S):
        s = m.start()
        if s % 2:
            continue
        back = b[max(0, s - 0x50):s]
        if any(back[i:i + 2] == b'\x30\x68' for i in range(0, len(back) - 1, 2)):
            kind = 'g'
        elif any(back[i:i + 2] in (b'\xa8\x7b', b'\xa9\x7b') for i in range(0, len(back) - 1, 2)):
            kind = 't'
        else:
            raise SystemExit('player level rule at %08X: facility struct not recognised' % (ram + s))
        skip = ram + s + 2 + 4 + 2 * (b[s + 2] if b[s + 2] < 0x80 else b[s + 2] - 0x100)
        expat = bl_target(b, s + 16, ram)
        out.append(dict(at=ram + s, off=s, kind=kind, skip=skip, expat=expat))
    return out


def find_tower_opp(b, ram):
    """Pt/HG Battle Tower: movs r2,#120; bl FrontierPokemon_InitPokemon inside the loop over the party size in r7."""
    out = []
    for m in re.finditer(rb'\x78\x22', b):
        s = m.start()
        if s % 2:
            continue
        t = bl_target(b, s + 2, ram)
        if t is None:
            continue
        fo = t - ram
        if not (0 <= fo < len(b)) or b'\x78\x2c' not in b[fo:fo + 0x20]:
            continue
        if b'\xbe\x42' not in b[s:s + 0x20]:
            raise SystemExit('tower party loop at %08X does not count with r7' % (ram + s))
        out.append(dict(at=ram + s + 2, off=s + 2, init=t))
    return out


def find_getters50(b, ram):
    """Arcade / Castle getter 'return 50' (followed by IsMultiPlayerChallenge) and every BL to it."""
    out = []
    for m in re.finditer(rb'\x32\x20\x70\x47\x02\x28\x01\xD0', b):
        if m.start() % 2:
            continue
        g = ram + m.start()
        calls = [p for p in range(0, len(b) - 3, 2) if bl_target(b, p, ram) == g]
        for p in calls:
            if b[p - 2:p] not in (b'\x28\x1c', b'\x20\x1c', b'\x30\x1c', b'\x38\x1c'):
                raise SystemExit('getter call at %08X: struct not in r0' % (ram + p))
        out.append(dict(getter=g, calls=calls))
    return out


def find_factory(b, ram):
    out = []
    for m in re.finditer(rb'(.)\x79\x00\x28\x01\xD1\x32\x20\x70\x47\x64\x20\x70\x47\x00\x00', b, re.S):
        if m.start() % 2:
            continue
        hw = u16(b, m.start())
        if (hw & 0xF83F) != 0x7800:          # ldrb r0, [r0, #imm]
            continue
        out.append(dict(at=ram + m.start(), off=m.start(), open_ofs=(hw >> 6) & 0x1F))
    return out


def find_hall(b, ram):
    out = []
    for m in re.finditer(rb'\x08\xB5(.)\x79\x49\x06\xC9\x0D\x41\x18(.)\x8b(.)\x49\x51\x18\x09\x04\x09\x0c\x01\x29\x02\xd8....\x08\xbd(.)\x79\x08\xbd\xc0\x46', b, re.S):
        s = m.start()
        if s % 4:
            continue
        cur = (u16(b, s + 2) >> 6) & 0x1F
        hw_ldrh = u16(b, s + 10)
        h_ofs = ((hw_ldrh >> 6) & 0x1F) * 2
        lit_i = b[s + 12]
        lit_at = ((s + 12 + 4) & ~3) + lit_i * 4
        lit = u32(b, lit_at)
        if lit_at != s + 36:
            raise SystemExit('hall getter literal is not at the function end')
        target = bl_target(b, s + 24, ram)
        lvl_ofs = (u16(b, s + 30) >> 6) & 0x1F
        n = (0x10000 - lit) & 0xFFFF
        out.append(dict(at=ram + s, off=s, cur=cur, h_ofs=h_ofs, n=n, target=target, lvl_ofs=lvl_ofs))
    return out


def find_ev510(b, ram):
    """Frontier EV split: ldr r0,=510; adds r1,rX,#0; blx div; cmp r0,#255; ble -- the literal has exactly one user."""
    out = []
    for L in range(0, len(b) - 3, 4):
        if u32(b, L) != EV_OLD:
            continue
        users = [p for p in range(max(0, L - 1024), L, 2) if (u16(b, p) & 0xF800) == 0x4800 and ((p + 4) & ~3) + (u16(b, p) & 0xFF) * 4 == L]
        if len(users) != 1:
            continue
        p = users[0]
        if (u16(b, p) >> 8) & 7 != 0 or (u16(b, p + 2) & 0xFFC7) != 0x1C01 or b[p + 8:p + 10] != b'\xff\x28' or b[p + 11] != 0xDD:
            continue
        out.append(dict(lit=ram + L, off=L, user=ram + p))
    return out


# ============================================================================================ helpers (Thumb, ITCM)
HELPERS = r'''
	.global h_get16
	.thumb_func
h_get16:                        @ Arcade/Castle level: r0 = facility (challenge type at +16); multi 2/3 keep 50
	ldrb r1, [r0, #16]
	movs r0, #50
	cmp r1, #2
	bhs 1f
	movs r0, #255
1:	bx lr

	.global h_ply_g_cmp
	.thumb_func
h_ply_g_cmp:                    @ player rule, Castle/Arcade: r0 = level, r4 = mon, [r6] = facility
	adds r1, r0, #0
	ldr r2, [r6]
	ldrb r2, [r2, #16]
	movs r3, #0                 @ solo: always set the level (255)
	cmp r2, #2
	blo 1f
	movs r3, #50                @ multi: retail, only above 50
1:	adds r0, r4, #0
	cmp r1, r3
	bx lr

	.global h_ply_g_lvl
	.thumb_func
h_ply_g_lvl:                    @ r0 = species; level -> r1, then GetExpAt
	ldr r1, [r6]
	ldrb r1, [r1, #16]
	cmp r1, #2
	movs r1, #255               @ (C kept)
	blo 1f
	movs r1, #50
1:	ldr r3, =GETEXPAT + 1
	bx r3
	.pool

	.global h_ply_t_cmp
	.thumb_func
h_ply_t_cmp:                    @ player rule, Battle Tower: r5 = tower (party size at +14; 2 = multi), r4 = mon
	adds r1, r0, #0
	ldrb r2, [r5, #14]
	movs r3, #0
	cmp r2, #2
	bne 1f
	movs r3, #50
1:	adds r0, r4, #0
	cmp r1, r3
	bx lr

	.global h_ply_t_lvl
	.thumb_func
h_ply_t_lvl:
	ldrb r1, [r5, #14]
	cmp r1, #2
	beq 1f
	movs r1, #255
	b 2f
1:	movs r1, #50
2:	ldr r3, =GETEXPAT + 1
	bx r3
	.pool
'''

HELPER_TOWER_PT = r'''
	.global h_tower_opp
	.thumb_func
h_tower_opp:                    @ Pt/HG Tower opponents: r7 = party size (2 = multi): 120 (Lv50 rule, retail) else 255
	movs r2, #120
	cmp r7, #2
	beq 1f
	movs r2, #255
1:	ldr r3, =INITPOKEMON + 1
	bx r3
	.pool
'''

HELPER_TOWER_DP = r'''
	.global h_dp_opp
	.thumb_func
h_dp_opp:                       @ D/P Tower opponents: CreateMon level; the caller's party size is at [sp, #40]
	push {r0}
	ldr r0, [sp, #44]
	movs r2, #50
	cmp r0, #2
	beq 1f
	movs r2, #255
1:	ldr r0, =CREATEMON + 1
	mov r12, r0
	pop {r0}
	bx r12
	.pool
'''


def factory_code(open_ofs):
    return r'''
	ldrb r1, [r0, #4]           @ challenge type
	ldrb r2, [r0, #%d]          @ open level
	movs r0, #50
	lsls r0, r2                 @ 50 or 100 (retail)
	cmp r1, #2
	bhs 1f
	movs r0, #255               @ singles/doubles
1:	bx lr
''' % open_ofs


def hall_code(h):
    return r'''
	push {r3, lr}
	ldrb r1, [r0, #4]           @ challenge type
	cmp r1, #2
	bhs 1f
	movs r0, #255               @ singles/doubles
	pop {r3, pc}
1:	ldrb r1, [r0, #%d]          @ retail body (same logic, literal folded)
	lsls r1, r1, #25
	lsrs r1, r1, #23
	adds r1, r0, r1
	ldrh r2, [r1, #%d]
	subs r2, #255
	subs r2, #%d
	cmp r2, #1
	bhi 2f
	bl 0x%08X
	pop {r3, pc}
2:	ldrb r0, [r0, #%d]
	pop {r3, pc}
''' % (h['cur'], h['h_ofs'], h['n'] - 255, h['target'], h['lvl_ofs'])


# ============================================================================================ planning
def plan(d, g, with_f255, with_fh, workdir):
    """Returns dict(edits=[(reg, ram, old_hex, new_hex, what, block)], cave_blob, cave_syms, cave, rows)."""
    regs = {}

    def mod(reg):
        if reg not in regs:
            regs[reg] = C6.load(d, reg)
        return regs[reg]
    edits = []
    fm = facility_module(d, g)
    m = mod(fm)
    b, ram = bytes(m['data']), m['ram']
    info = {}
    if with_fh:
        for reg in ([fm, 'arm9'] if g != 'DP' else [fm]):
            mm = mod(reg)
            hits = find_ev510(bytes(mm['data']), mm['ram'])
            for h in hits:
                edits.append((reg, h['lit'], struct.pack('<I', EV_OLD).hex(), struct.pack('<I', EV_NEW).hex(),
                              'frontier EV split literal 510 -> 1530 (user %08X): every flagged stat gets 255' % h['user'], 'FACILITYHACKMONS'))
        want = {'DP': 1, 'PT': 3, 'HG': 3}[g]
        n = len([e for e in edits if e[5] == 'FACILITYHACKMONS'])
        if n != want:
            raise SystemExit('frontier EV split: %d sites, expected %d' % (n, want))
    cave = cave_syms = cave_blob = None
    if with_f255:
        cave, _ = cave_addr(d)
        pr = find_player_rules(b, ram)
        want = {'DP': 1, 'PT': 3, 'HG': 3}[g]
        if len(pr) != want:
            raise SystemExit('player level rules: %d, expected %d' % (len(pr), want))
        expats = {p['expat'] for p in pr}
        if len(expats) != 1:
            raise SystemExit('GetExpAt differs between sites')
        src = HELPERS.replace('GETEXPAT', '0x%08X' % expats.pop())
        if g == 'DP':
            sites = [p for p in range(0, len(b) - 12, 2) if b[p:p + 2] == b'\x32\x22' and b[p + 2:p + 4] == b'\x23\x40' and bl_target(b, p + 4, ram)]
            if len(sites) != 1:
                raise SystemExit('D/P tower CreateMon site: %d' % len(sites))
            p = sites[0]
            cm = bl_target(b, p + 4, ram)
            fn = max(q for q in range(0, p, 2) if b[q:q + 2] == b'\xf8\xb5')
            if b[fn + 2:fn + 4] != b'\x84\xb0':
                raise SystemExit('D/P tower mon builder frame is not push {r3-r7,lr}; sub sp,#16')
            calls = [q for q in range(0, len(b) - 3, 2) if bl_target(b, q, ram) == ram + fn]
            if len(calls) != 1 or b'\x00\x98' not in b[calls[0] - 0x10:calls[0] + 0x14]:
                raise SystemExit('D/P tower mon builder: caller not as expected')
            src += HELPER_TOWER_DP.replace('CREATEMON', '0x%08X' % cm)
            info['dp_opp'] = (p + 4, cm)
        else:
            to = find_tower_opp(b, ram)
            if len(to) != 1:
                raise SystemExit('tower opponent site: %d' % len(to))
            src += HELPER_TOWER_PT.replace('INITPOKEMON', '0x%08X' % to[0]['init'])
            info['tower_opp'] = to[0]
        cave_blob, cave_syms = assemble(src, cave, workdir, 'cave-%s' % g)
        S = cave_syms
        # ---- player rules
        for p in pr:
            o = p['off']
            cmp_h, lvl_h = ('h_ply_g_cmp', 'h_ply_g_lvl') if p['kind'] == 'g' else ('h_ply_t_cmp', 'h_ply_t_lvl')
            new = bl(p['at'], S[cmp_h])
            boff = (p['skip'] - (p['at'] + 4 + 4)) // 2
            if not -128 <= boff < 128:
                raise SystemExit('bls out of range')
            new += struct.pack('<H', 0xD900 | (boff & 0xFF))
            edits.append((fm, p['at'], b[o:o + 6].hex(), new.hex(),
                          'player level rule (%s): compare by mode (solo: always set; multi/link: above 50)' % ('Castle/Arcade' if p['kind'] == 'g' else 'Battle Tower'), 'FACILITY255'))
            new2 = b'\xc0\x46' + bl(p['at'] + 16, S[lvl_h])
            edits.append((fm, p['at'] + 14, b[o + 14:o + 20].hex(), new2.hex(),
                          "player level rule: level by mode (solo 255, multi/link 50)", 'FACILITY255'))
        if g == 'DP':
            p, cm = info['dp_opp']
            edits.append((fm, ram + p, b[p:p + 4].hex(), bl(ram + p, S['h_dp_opp']).hex(),
                          'Battle Tower opponent CreateMon: level by party size (multi 2: 50, else 255)', 'FACILITY255'))
        else:
            t = info['tower_opp']
            edits.append((fm, t['at'], b[t['off']:t['off'] + 4].hex(), bl(t['at'], S['h_tower_opp']).hex(),
                          'Battle Tower opponents: level by party size (multi 2: retail 120 = Lv50 rule, else 255)', 'FACILITY255'))
            gs = find_getters50(b, ram)
            if len(gs) != 2 or any(len(x['calls']) != 2 for x in gs):
                raise SystemExit('Arcade/Castle getters: %s' % [(hex(x['getter']), len(x['calls'])) for x in gs])
            for x in gs:
                for q in x['calls']:
                    edits.append((fm, ram + q, b[q:q + 4].hex(), bl(ram + q, S['h_get16']).hex(),
                                  'Arcade/Castle opponent level call -> by challenge type (multi/link 50, else 255)', 'FACILITY255'))
            fa = find_factory(b, ram)
            if len(fa) != 1:
                raise SystemExit('Factory getter: %d' % len(fa))
            fb, _ = assemble(factory_code(fa[0]['open_ofs']), fa[0]['at'], workdir, 'factory-%s' % g)
            if len(fb) != 16:
                raise SystemExit('factory getter is %d bytes' % len(fb))
            edits.append((fm, fa[0]['at'], b[fa[0]['off']:fa[0]['off'] + 16].hex(), fb.hex(),
                          'Factory level getter: by challenge type (multi/link retail 50/100, else 255)', 'FACILITY255'))
            ha = find_hall(b, ram)
            if len(ha) != 1:
                raise SystemExit('Hall getter: %d' % len(ha))
            hb, _ = assemble(hall_code(ha[0]), ha[0]['at'], workdir, 'hall-%s' % g)
            if len(hb) != 40:
                raise SystemExit('hall getter is %d bytes' % len(hb))
            edits.append((fm, ha[0]['at'], b[ha[0]['off']:ha[0]['off'] + 40].hex(), hb.hex(),
                          'Hall opponent level: by challenge type (multi/link retail rule, else 255)', 'FACILITY255'))
    return dict(edits=edits, cave=cave, cave_blob=cave_blob, cave_syms=cave_syms, info=info)
