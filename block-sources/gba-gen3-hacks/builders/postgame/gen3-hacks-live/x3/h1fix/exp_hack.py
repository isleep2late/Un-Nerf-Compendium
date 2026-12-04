"""H1: LEVEL255 for the modern pokeemerald-expansion hacks (Heart & Soul, Lazarus, Seaglass, SoulGold GBA) and
Elite Redux. UNTESTED DRAFT.

These engines store the experience in a 21-bit field (struct PokemonSubstruct0 `u32 experience:21`, checked in the
expansion source at 1.9.2, 1.9.4, 1.15.2, Heart & Soul 2.0.6 and Elite Redux), so the most a Pokemon can hold is
2,097,151. Levels 101-255 therefore keep each curve's own shape but are scaled so that level 255 needs TOP exp
(TOP = 0x1E8000 = 1,998,848, the same for every curve, leaving 98,303 of headroom under the field's limit).

Method (R8b's planned growth-rate remap, factor 4):
- every species' growthRate g becomes 4g, so table[growthRate] starts 4 rows (404 entries) further per curve and
  every existing reader (stride 101 entries, in its own compiled form) reads 404 entries per curve with no code change;
- the new table (24 rows x 101 words) holds curve g at entries 404g..404g+403: levels 0-255, then 0xFFFFFFFF;
  the sentinel at level 256 ends the level-from-exp loops by itself;
- every LDR literal pointing into the old table is moved by the same offset, except &table[0][MAX_LEVEL] (offset 400),
  which becomes &table[0][255] (TOP);
- the dex growth-rate switch (cmp #5 ; lsls #2 jump table) reads the remapped value (cmp #20 ; lsls #0);
- loop bounds, the TryIncrementMonLevel clamp, its u8 next-level wrap and the level-cap function's uncapped 100.
"""
import struct
from collections import Counter

import frfam
import thumb
from caps_hack import site, cmp_retarget, HackError
from sigs import caps

GBA = 0x08000000
TOP = 0x1E8000
FIELD_MAX = (1 << 21) - 1
REMAP = 4
ROWS = 6 * REMAP
NWORDS = ROWS * 101


def curve_old(g, n, er=False):
    if er:  # Elite Redux: every curve is Slow, level 1 needs 1 exp
        return 0 if n == 0 else (1 if n == 1 else 5 * n * n * n // 4)
    return caps.exp_formula(g, n) if n > 1 else n * 0 + (0 if n == 0 else 1)


def curve_ext(g, row100, er=False):
    """levels 0..255 of curve g: the hack's own 0..100, then the curve's own formula scaled so level 255 = TOP."""
    e100 = row100[100]
    f = (lambda n: 5 * n * n * n // 4) if er else (lambda n: caps.exp_formula(g, n))
    f100, f255 = f(100), f(255)
    row = list(row100)
    for n in range(101, 256):
        row.append(e100 + (TOP - e100) * (f(n) - f100) // (f255 - f100))
    row[255] = TOP
    for n in range(1, 256):
        if row[n] <= row[n - 1] and n > 1:
            raise HackError("curve %d not rising at %d" % (g, n))
    if max(row) > FIELD_MAX:
        raise HackError("curve %d exceeds the 21-bit field" % g)
    return row


def find_table(rom, er=False):
    if er:
        row = struct.pack("<101I", *[curve_old(5, n, True) for n in range(101)])
        hits = []
        p = rom.find(row * 6)
        while p != -1:
            if p % 4 == 0:
                hits.append(p)
            p = rom.find(row * 6, p + 1)
        # Elite Redux has 8 identical rows (two unused copies), so 6-row matches overlap: keep the first
        if hits and all(b - a == 404 for a, b in zip(hits, hits[1:])):
            hits = hits[:1]
    else:
        row = struct.pack("<99I", *[n ** 3 for n in range(2, 101)])
        hits = []
        p = rom.find(row)
        while p != -1:
            t = p - 8
            if t % 4 == 0 and struct.unpack_from("<2I", rom, t) == (0, 1) and struct.unpack_from("<I", rom, t + 404 + 8)[0] == 15:
                hits.append(t)
            p = rom.find(row, p + 1)
    good = [t for t in hits if table_refs(rom, t)]
    if len(good) != 1:
        raise HackError("experience table: %d candidates with references (%s)" % (len(good), [hex(x) for x in hits]))
    t = good[0]
    rows = [list(struct.unpack_from("<101I", rom, t + g * 404)) for g in range(6)]
    for g in range(6):
        for n in range(101):
            if rows[g][n] != curve_old(g, n, er):
                raise HackError("table row %d level %d: %d is not the curve" % (g, n, rows[g][n]))
    return t, rows


def table_refs(rom, t):
    """(word offset, byte offset into the table, [ldr users]) for every aligned word pointing into the table."""
    import numpy as np
    w = np.frombuffer(rom[:len(rom) // 4 * 4], dtype="<u4")
    idx = np.nonzero((w >= GBA + t) & (w < GBA + t + 6 * 404))[0]
    out = []
    for i in idx:
        p = int(i) * 4
        k = int(w[i]) - GBA - t
        out.append((p, k, frfam.ldr_users(rom, p)))
    return out


def species_table(rom, refs):
    """gSpeciesInfo/gBaseStats base, growthRate byte offset, entry size and count, from the table readers:
    LDR rB,=base ... LDRB rG,[rX,#off] followed by the stride multiply on rG."""
    votes = Counter()
    for p, k, users in refs:
        for u in users:
            lo = u - 0x30
            for j in range(lo, u + 0x30, 2):
                h = thumb.hw(rom, j)
                if (h & 0xF800) == 0x7800:  # ldrb rd,[rn,#imm5]
                    imm = (h >> 6) & 0x1F
                    rd = h & 7
                    # the loaded byte is multiplied soon (muls with rd)
                    mul = any((thumb.hw(rom, q) & 0xFFC0) == 0x4340 and (thumb.hw(rom, q) & 7) == rd or
                              (thumb.hw(rom, q) & 0xFFC0) == 0x4340 and ((thumb.hw(rom, q) >> 3) & 7) == rd
                              for q in range(j + 2, j + 12, 2))
                    if not mul:
                        continue
                    for q in range(j - 0x24, j, 2):
                        L = thumb.ldr_lit(rom, q)
                        if L:
                            v = struct.unpack_from("<I", rom, L[1])[0]
                            if GBA <= v < GBA + len(rom):
                                votes[(v - GBA, imm)] += 1
    if not votes:
        raise HackError("species table not found next to the experience-table readers")
    (base, off), n = votes.most_common(1)[0]
    return base, off, votes


def species_stride(rom, base, off, refsize=None):
    best = None
    for s in range(0x14, 0x200, 4):
        vals = [rom[base + off + i * s] for i in range(1, 400)]
        if all(v <= 5 for v in vals) and len(set(vals)) >= 4:
            best = s
            break
    if best is None:
        raise HackError("species entry size not found")
    return best


def species_count(rom, base, off, stride, refsize=None, hint=None):
    """entries from 0 while the entry looks like entries 1..300: every 'small' byte field (max <= 31 and at least two
    values in entries 1..300, e.g. types, growth rate, egg groups) stays <= 31, and every pointer field (a ROM
    pointer in all of entries 1..300 that are not 0) is a ROM pointer or 0. Entry 0 (SPECIES_NONE) may be empty."""
    n0 = 300
    small, ptroffs = [], []
    for o in range(stride):
        vals = [rom[base + i * stride + o] for i in range(1, n0 + 1)]
        if max(vals) <= 31 and len(set(vals)) >= 2:
            small.append(o)
    for o in range(0, stride - 3, 4):
        ok = nz = 0
        for i in range(1, n0 + 1):
            v = struct.unpack_from("<I", rom, base + i * stride + o)[0]
            ok += v == 0 or GBA <= v < GBA + len(rom)
            nz += v != 0
        if ok == n0 and nz >= n0 // 2:
            ptroffs.append(o)
    i = 1
    while True:
        e = base + i * stride
        if e + stride > len(rom) or rom[e + off] > 5:
            break
        if not ptroffs:
            # no pointer fields (Elite Redux gBaseStats): stop at the first entry that reads as level-up learnset data
            # ({u16 move, u16 level} pairs with levels 0-100 and at least 3 moves) or breaks two small fields
            hws = struct.unpack_from("<%dH" % (stride // 2), rom, e)
            pairs = [(hws[q], hws[q + 1]) for q in range(2, len(hws) - 1, 2)]
            if sum(1 for m, l in pairs if m) >= 3 and all(l <= 100 and m < 0x800 for m, l in pairs):
                break
            if sum(1 for o in small if rom[e + o] > 31) >= 2:
                break
        if any(not (lambda v: v == 0 or GBA <= v < GBA + len(rom))(struct.unpack_from("<I", rom, e + o)[0]) for o in ptroffs):
            break
        i += 1
    return i, ptroffs


def enc(s):
    out = bytearray()
    for c in s:
        if "A" <= c <= "Z":
            out.append(0xBB + ord(c) - 65)
        elif "a" <= c <= "z":
            out.append(0xD5 + ord(c) - 97)
        elif c == " ":
            out.append(0x00)
        elif c == ".":
            out.append(0xAD)
        elif c == "-":
            out.append(0xAE)
        else:
            raise ValueError(c)
    return bytes(out) + b"\xff"


GROWTH_NAMES = [["MED. FAST", "Medium Fast", "Med Fast", "Medium-Fast", "MEDIUM FAST", "Med. Fast"], ["Erratic", "ERRATIC"],
                ["Fluctuating", "FLUCTUATING", "Fluctuat"], ["MED. SLOW", "Medium Slow", "Med Slow", "Medium-Slow", "MEDIUM SLOW"],
                ["Fast", "FAST"], ["Slow", "SLOW"]]


def dex_switch(rom):
    """the dex growth-rate display: a 6-way jump table on the growth rate whose cases load the six growth-rate
    names. Returns [(cmp_off, lsls_off)] (one per switch found)."""
    import numpy as np
    strs = {}
    for g, names in enumerate(GROWTH_NAMES):
        for nm in names:
            b = enc(nm)
            p = rom.find(b)
            while p != -1:
                if rom[p - 1] == 0xFF or p % 4 == 0:
                    strs.setdefault(g, set()).add(p)
                p = rom.find(b, p + 1)
    if len(strs) < 6:
        return [], "growth-rate names not found (%s)" % sorted(strs)
    lit = {}
    for g, ps in strs.items():
        for p in ps:
            for q in frfam.all_word_refs(rom, GBA + p):
                lit.setdefault(g, []).append(q)
    out = []
    w = np.frombuffer(rom[:len(rom) // 4 * 4], dtype="<u4")
    # candidate jump tables: 6 consecutive Thumb code pointers whose targets each load (within 0x10) a literal of name g
    cand = set()
    for g in range(6):
        for q in lit.get(g, []):
            for u in frfam.ldr_users(rom, q):
                cand.add((g, u))
    by_g = {}
    for g, u in cand:
        by_g.setdefault(g, []).append(u)
    # find dispatch: cmp rX,#5 ; bls/bhi ; ... lsls rY,rX,#2 ; ldr rT,=jt ; ldr rT,[rT,rY] ; mov pc,rT
    hits = []
    for g0u in by_g.get(0, []):
        for k in range(g0u - 0x80, g0u, 2):
            c = thumb.cmp_imm(thumb.hw(rom, k))
            if not c or c[1] != 5:
                continue
            for j in range(k + 2, k + 12, 2):
                h = thumb.hw(rom, j)
                if (h & 0xFFC0) == 0x0080 and ((h >> 3) & 7) == c[0]:  # lsls rY,rX,#2
                    for jj in range(j + 2, j + 8, 2):
                        L = thumb.ldr_lit(rom, jj)
                        if not L:
                            continue
                        jt = struct.unpack_from("<I", rom, L[1])[0] - GBA
                        if not (0 <= jt < len(rom) - 24):
                            continue
                        tg = [struct.unpack_from("<I", rom, jt + 4 * i)[0] for i in range(6)]
                        if not all(GBA <= x < GBA + len(rom) for x in tg):
                            continue
                        okc = 0
                        for g in range(6):
                            t0 = (tg[g] & ~1) - GBA
                            if any(t0 <= u < t0 + 0x14 for u in by_g.get(g, [])):
                                okc += 1
                        if okc == 6:
                            hits.append((k, j, jt))
    hits = sorted(set(hits))
    return hits, None if hits else "growth-rate jump table not found"


def find_getters(rom, refs, rs):
    import scan
    g = set()
    for n in ("GetMonData", "GetMonData2", "GetMonData3", "GetBoxMonData", "GetBoxMonData2", "GetBoxMonData3"):
        s = scan.sym_off(rs, n) if rs else None
        if s:
            g.add(s[0])
    # BL targets called with r1 = MON_DATA_EXP right next to the table readers
    return sorted(g)


def bl_targets_with_r1(rom, lo, hi, r1):
    out = []
    for k in range(lo, hi, 2):
        if (thumb.hw(rom, k) & 0xF800) == 0xF000 and (thumb.hw(rom, k + 2) & 0xF800) == 0xF800:
            for j in range(k - 8, k, 2):
                if thumb.hw(rom, j) == (0x2100 | r1):
                    out.append(thumb.bl_target(rom, k))
    return out


def lin_eval(rom, start, end, init):
    """tiny forward evaluator of Thumb register values as coef*s + const (Fractions) from start to end
    (straight-line code; unknown on anything else)."""
    from fractions import Fraction as F
    R = dict(init)
    k = start
    while k < end:
        h = thumb.hw(rom, k)
        def g(r):
            return R.get(r)
        if (h & 0xF800) == 0xF000:  # bl: r0-r3 clobbered
            for r in range(4):
                R.pop(r, None)
            k += 4
            continue
        op = h >> 11
        if op in (0, 1) and (h & 0xF800) != 0x1800:  # lsls/lsrs imm
            imm = (h >> 6) & 31; rm = (h >> 3) & 7; rd = h & 7
            v = g(rm)
            if v is None:
                R.pop(rd, None)
            elif op == 0:
                R[rd] = (v[0] * (1 << imm), v[1] * (1 << imm))
            else:
                R[rd] = (v[0] / (1 << imm), v[1] / (1 << imm))
        elif (h & 0xFE00) == 0x1800:  # adds rd,rn,rm
            rm = (h >> 6) & 7; rn = (h >> 3) & 7; rd = h & 7
            a, b = g(rn), g(rm)
            R[rd] = (a[0] + b[0], a[1] + b[1]) if a and b else None
            if R[rd] is None: R.pop(rd)
        elif (h & 0xFE00) == 0x1A00:  # subs rd,rn,rm
            rm = (h >> 6) & 7; rn = (h >> 3) & 7; rd = h & 7
            a, b = g(rn), g(rm)
            R[rd] = (a[0] - b[0], a[1] - b[1]) if a and b else None
            if R[rd] is None: R.pop(rd)
        elif (h & 0xFE00) == 0x1C00:  # adds rd,rn,#imm3
            imm = (h >> 6) & 7; rn = (h >> 3) & 7; rd = h & 7
            a = g(rn)
            if a: R[rd] = (a[0], a[1] + imm)
            else: R.pop(rd, None)
        elif (h & 0xF800) == 0x2000:
            R[(h >> 8) & 7] = (F(0), F(h & 0xFF))
        elif (h & 0xF800) == 0x3000:
            a = g((h >> 8) & 7)
            if a: R[(h >> 8) & 7] = (a[0], a[1] + (h & 0xFF))
        elif (h & 0xF800) == 0x3800:
            a = g((h >> 8) & 7)
            if a: R[(h >> 8) & 7] = (a[0], a[1] - (h & 0xFF))
        elif (h & 0xFFC0) == 0x4340:  # muls rd,rm
            rm = (h >> 3) & 7; rd = h & 7
            a, b = g(rd), g(rm)
            if a and b and (a[0] == 0 or b[0] == 0):
                R[rd] = (a[0] * b[1] + b[0] * a[1], a[1] * b[1])
            else:
                R.pop(rd, None)
        elif (h & 0xF800) == 0x4800:
            L = thumb.ldr_lit(rom, k)
            R[(h >> 8) & 7] = (F(0), F(struct.unpack_from("<I", rom, L[1])[0]))
        elif (h & 0xF800) == 0x2800:
            pass
        elif (h & 0xFF00) == 0x4600:  # mov hi
            rd = (h & 7) | ((h >> 4) & 8); rm = (h >> 3) & 15
            if rm in R: R[rd] = R[rm]
            else: R.pop(rd, None)
        elif (h & 0xF000) in (0x5000, 0x6000, 0x7000, 0x8000, 0x9000):
            if (h & 0xF000) == 0x9000 and not (h & 0x0800):
                pass
            elif (h & 0xF000) == 0x5000:
                if (h & 0x0E00) in (0x0800, 0x0A00, 0x0C00, 0x0E00, 0x0600) or True:
                    if (h & 0x0800) or (h & 0x0E00) == 0x0600:
                        R.pop(h & 7, None)
            elif h & 0x0800:
                R.pop(h & 7 if (h & 0xF000) != 0x9000 else (h >> 8) & 7, None)
        else:
            # anything else: forget the destination if it is a low-register data op
            if (h & 0xFC00) == 0x4000:
                R.pop(h & 7, None)
        k += 2
    return R


def species_stride_code(rom, refs, base, off, species_id):
    """entry size from the code: species read (GetMonData r1=#species, its result) -> address of the growth byte."""
    from fractions import Fraction as F
    sizes = Counter()
    for p, k, users in refs:
        for u in users:
            for j in range(u - 0x40, u + 0x30, 2):
                h = thumb.hw(rom, j)
                if (h & 0xF800) != 0x7800 or ((h >> 6) & 0x1F) != off:
                    continue
                rn = (h >> 3) & 7
                # find a species read before j
                for c in range(j - 0x40, j, 2):
                    if (thumb.hw(rom, c) & 0xF800) == 0xF000 and any(thumb.hw(rom, q) == (0x2100 | species_id) for q in range(c - 8, c, 2)):
                        R = lin_eval(rom, c + 4, j, {0: (F(1), F(0))})
                        v = R.get(rn)
                        if v and v[1] == base + GBA and v[0] > 0 and v[0].denominator == 1:
                            sizes[int(v[0])] += 1
    return sizes


def dex_switch2(rom):
    """the dex growth-rate display found by shape: CMP rX,#5 ; BLS/BHI ; (B) ; then within 8 halfwords
    LSLS rY,rX,#2, an LDR rT,=jt and LDR rT,[rT,rY] ; MOV PC,rT, with the catch-rate chain (cmp #10/#70/#100/#150/#200,
    printed just before it in pokedex_plus_hgss / Elite Redux pokedex.c) within 0x300 bytes before.
    Returns [(cmp_off, lsls_off, jt)]."""
    import numpy as np
    a = np.frombuffer(rom[:len(rom) // 2 * 2], dtype="<u2")
    cand = np.nonzero((a & 0xF8FF) == 0x2805)[0] * 2
    out = []
    for k in cand:
        k = int(k)
        rx = (thumb.hw(rom, k) >> 8) & 7
        if (thumb.hw(rom, k + 2) & 0xFE00) != 0xD800:  # bls/bhi
            continue
        ls = jt = None
        mpc = False
        for j in range(k + 4, k + 20, 2):
            h = thumb.hw(rom, j)
            if (h & 0xFFC0) == 0x0080 and ((h >> 3) & 7) == rx and ls is None:
                ls = j
            L = thumb.ldr_lit(rom, j)
            if L and jt is None:
                jt = struct.unpack_from("<I", rom, L[1])[0] - GBA
            if (h & 0xFF87) == 0x4687:
                mpc = True
                break
        if ls is None or jt is None or not mpc or not (0 <= jt < len(rom) - 24):
            continue
        tg = [struct.unpack_from("<I", rom, jt + 4 * i)[0] for i in range(6)]
        if not all(GBA <= x < GBA + len(rom) for x in tg):
            continue
        imms = []
        for q in range(k - 0x300, k, 2):
            c = thumb.cmp_imm(thumb.hw(rom, q))
            if c:
                imms.append(c[1])
        if all(x in imms for x in (10, 70, 100, 150, 200)):
            out.append((k, ls, jt))
    return out


# ---------------------------------------------------------------------------------------------------------------
# the analysis (sites with placeholders; finish_remap() places the table and resolves the pointers)

CONST = {  # MON_DATA_* per engine, read from the expansion source at the hack's version (and checked on the code)
    "expansion-1.9": {"species": 18, "exp": 32, "level": 62, "ev": range(33, 39), "lvoff": 84},
    "expansion-1.15": {"species": 18, "exp": 32, "level": 64, "ev": range(33, 39), "lvoff": 84},
    "elite-redux": {"species": 11, "exp": 25, "level": 56, "ev": range(26, 32), "lvoff": 60},
    # lane K1: SoulGold adds one data field after HELD_ITEM (its own builder's SetMonData ids): EVs 34-39, LEVEL 65
    "soulgold": {"species": 18, "exp": 32, "level": 65, "ev": range(34, 40), "lvoff": 80},
}
ENGINE_OF = {"heart-and-soul": "expansion-1.15", "soulgold-gba": "soulgold", "lazarus": "expansion-1.9",
             "seaglass": "expansion-1.9", "elite-redux": "elite-redux"}


def func_bounds(rom, o, back=0x800, fwd=0x800):
    st = None
    for k in range(o, max(0, o - back), -2):
        if (thumb.hw(rom, k) & 0xFF00) == 0xB500:
            st = k
            break
    en = None
    for k in range(o, o + fwd, 2):
        h = thumb.hw(rom, k)
        if (h & 0xFF00) == 0xBD00 or (h & 0xFF87) == 0x4700:
            en = k
            # keep going past a pop {..} / bx r1 pair only if the next is not a push or literal pool
            nx = thumb.hw(rom, k + 2)
            if (nx & 0xFF00) == 0xB500 or k + 2 - o > 0x200:
                break
    return st, en


def bl_targets_r1(rom, lo, hi, r1):
    out = []
    for k in range(lo, hi, 2):
        if (thumb.hw(rom, k) & 0xF800) == 0xF000 and (thumb.hw(rom, k + 2) & 0xF800) == 0xF800:
            if any(thumb.hw(rom, j) == (0x2100 | r1) for j in range(k - 10, k, 2)):
                out.append(thumb.bl_target(rom, k))
    return out


def analyse_remap(h, rom, rs):
    import scan
    key = h["key"]
    er = key == "elite-redux"
    C = CONST[ENGINE_OF[key]]
    notes, unresolved, sites = [], [], []
    t, rows = find_table(rom, er)
    nrows = 8 if er else 6
    refs = [r for r in table_refs(rom, t) if r[1] < nrows * 404]
    users = [u for p, k, us in refs for u in us]
    for p, k, us in refs:
        if not us:
            if k % 4:
                notes.append("word 0x%X points into the experience table at +%d (unaligned, no LDR uses it): data, left as is" % (p, k))
                continue
            unresolved.append("LEVEL255: table word 0x%X (+%d) has no LDR user" % (p, k))
            continue
        if k % 4:
            notes.append("word 0x%X (+%d into the experience table, unaligned) is loaded by LDR but is no table address: left as is" % (p, k))
            continue
        nk = {400: 1020}.get(k, k)
        if k >= 404 and k != 400:
            unresolved.append("LEVEL255: table word 0x%X points to +%d (past row 0)" % (p, k))
        sites.append(dict(site(p, rom[p:p + 4], b"TABLEPTR", "LEVEL255",
                               "experience table pointer +%d -> new table +%d%s" % (k, nk, " (table[curve][MAX_LEVEL] -> [255], TOP)" if k == 400 else ""),
                               "table-pointer"), tableptr=nk))
    # species growth bytes
    base, off, votes = species_table(rom, refs)
    sizes = species_stride_code(rom, refs, base, off, C["species"])
    if not sizes:
        raise HackError("species entry size not found in the code")
    stride = sizes.most_common(1)[0][0]
    count, ptroffs = species_count(rom, base, off, stride)
    rsz = None
    for nm in ("gSpeciesInfo", "gBaseStats"):
        s = (rs or {}).get(nm) or {}
        if s.get("addr") and (int(s["addr"], 16) - GBA) == base and s.get("ref") in (h.get("profile"),) + (("elite-redux-2.65b2",) if er else ()):
            rsz = s.get("size")
    if rsz:
        if rsz % stride:
            raise HackError("species table size %d is not a multiple of %d" % (rsz, stride))
        if rsz // stride != count:
            notes.append("species count by shape %d, by the hack's own build %d: the build's count is used" % (count, rsz // stride))
        count = rsz // stride
    gvals = [rom[base + i * stride + off] for i in range(count)]
    if any(v > 5 for v in gvals):
        raise HackError("species growth byte > 5 inside the table")
    after = [rom[base + (count + i) * stride + off] for i in range(3)]
    notes.append("species table 0x%08X: %d entries of %d bytes, growthRate at +%d (by the code of %d table readers; "
                 "pointer fields %s); the next 3 'entries' would hold %s" % (GBA + base, count, stride, off, sum(sizes.values()),
                                                                             ptroffs[:6], after))
    for i in range(count):
        o = base + i * stride + off
        sites.append(site(o, rom[o:o + 1], bytes([rom[o] * REMAP]), "LEVEL255",
                          "species %d growthRate %d -> %d (remap x4: 404 table entries per curve)" % (i, rom[o], rom[o] * REMAP), "species-table"))
    # dex growth-rate display
    dx = dex_switch2(rom)
    if len(dx) == 1:
        k, ls, jt = dx[0]
        hh = thumb.hw(rom, k)
        sites.append(site(k, rom[k:k + 2], struct.pack("<H", (hh & 0xFF00) | (5 * REMAP)), "LEVEL255",
                          "dex growth-rate display: switch bound cmp #5 -> #20 (remapped growth rate)", "shape:dex-growth-switch"))
        hl = thumb.hw(rom, ls)
        sites.append(site(ls, rom[ls:ls + 2], struct.pack("<H", hl & ~(0x1F << 6)), "LEVEL255",
                          "dex growth-rate display: jump-table index lsls #2 -> #0 (the value is already 4 x growth)", "shape:dex-growth-switch"))
    else:
        unresolved.append("LEVEL255: dex growth-rate switch: %d candidates" % len(dx))
    # getters
    getters = set(bl_targets_r1(rom, min(users) if False else 0, 0, 0))
    for u in users:
        st, en = func_bounds(rom, u)
        if st is not None:
            getters.update(bl_targets_r1(rom, st, (en or u) + 2, C["exp"]))
    for nm in ("GetMonData", "GetMonData2", "GetMonData3", "GetBoxMonData", "GetBoxMonData2", "GetBoxMonData3"):
        s = scan.sym_off(rs, nm) if rs else None
        if s:
            getters.add(s[0])
    getters = sorted(g for g in getters if g is not None)
    notes.append("GetMonData/GetBoxMonData at %s (BL targets called with MON_DATA_EXP next to the table readers, plus refsym)"
                 % ", ".join("0x%08X" % (GBA + g) for g in getters))
    # level-from-exp loops: CMP rL,#101 ; BEQ/BNE near a +4 table pointer user
    loops = 0
    for p, k, us in refs:
        if k != 4:
            continue
        for u in us:
            for j in range(u - 0x40, u + 0x40, 2):
                c = thumb.cmp_imm(thumb.hw(rom, j))
                if c and c[1] == 101 and (thumb.hw(rom, j + 2) & 0xFE00) == 0xD000:
                    sites.append(site(j, rom[j:j + 2], struct.pack("<H", cmp_retarget(thumb.hw(rom, j), 0)), "LEVEL255",
                                      "level from exp: loop bound cmp #101 -> #0 (the 0xFFFFFFFF entry at level 256 ends the loop)",
                                      "table-user idiom:GetLevelFrom*Exp"))
                    loops += 1
                    # the 'return MAX_LEVEL' at the branch target (now unreachable): 100 -> 255
                    b = thumb.hw(rom, j + 2)
                    tgt = j + 2 + 4 + ((b & 0xFF) - (256 if b & 0x80 else 0)) * 2
                    m = thumb.movs_imm(thumb.hw(rom, tgt))
                    if (b & 0xFF00) == 0xD000 and m and m[1] == 100:
                        sites.append(site(tgt, rom[tgt:tgt + 2], struct.pack("<H", (thumb.hw(rom, tgt) & 0xFF00) | 255), "LEVEL255",
                                          "level from exp: 'return MAX_LEVEL' 100 -> 255", "table-user idiom:GetLevelFrom*Exp"))
    if loops != 2:
        unresolved.append("LEVEL255: %d level-from-exp loops found (expected 2)" % loops)
    # TryIncrementMonLevel: the +400 clamp, the u8 next level and the level cap
    clamps = 0
    capf = set()
    for p, k, us in refs:
        if k != 0:
            continue
        for u in us:
            for j in range(u - 0x10, u + 0x20, 2):
                a1 = thumb.hw(rom, j)
                if (a1 & 0xF800) != 0x3000:
                    continue
                ra = (a1 >> 8) & 7
                a2 = thumb.hw(rom, j + 2)
                if not ((a1 & 0xFF, a2) in ((145, 0x3000 | (ra << 8) | 255), (255, 0x3000 | (ra << 8) | 145))):
                    continue
                ld = None
                for q in range(j + 4, j + 12, 2):
                    hq = thumb.hw(rom, q)
                    if (hq & 0xFFF8) == (0x6800 | (ra << 3)):
                        ld = q
                        break
                    if (hq & 0xF800) == 0x6800 or ((hq & 7) == ra and (hq & 0xE000) in (0x0000, 0x2000)) or (hq & 0xF000) == 0xD000:
                        break
                if ld is None:
                    unresolved.append("LEVEL255: +400 clamp at 0x%X without its load" % j)
                    continue
                rb = thumb.hw(rom, ld) & 7
                sites.append(site(j, rom[j:j + 4], struct.pack("<HH", 0x2000 | (ra << 8) | 0xF4, (ra << 3) | ra | (13 << 6)), "LEVEL255",
                                  "TryIncrementMonLevel: table[curve][MAX_LEVEL] (+400) -> the constant TOP (movs #244 ; lsls #13 = 0x1E8000)",
                                  "table-user idiom:+400 clamp"))
                sites.append(site(ld, rom[ld:ld + 2], struct.pack("<H", 0x1C00 | (ra << 3) | rb), "LEVEL255",
                                  "TryIncrementMonLevel: ldr r%d,[r%d] -> movs r%d,r%d (the value is TOP)" % (rb, ra, rb, ra),
                                  "table-user idiom:+400 clamp"))
                clamps += 1
                # in this function: BL cap ; CMP rN,r0 ; BHI, and rN = (x+1) with lsls/lsrs #24
                st, en = func_bounds(rom, j)
                for q in range(st, (en or j + 0x80), 2):
                    hq = thumb.hw(rom, q)
                    viacap = (hq & 0xFFF8) == 0x4280 and (thumb.hw(rom, q + 2) & 0xFF00) == 0xD800 and (thumb.hw(rom, q - 4) & 0xF800) == 0xF000
                    viaimm = (hq & 0xF8FF) == 0x2864 and (thumb.hw(rom, q + 2) & 0xFF00) == 0xD800
                    if viacap or viaimm:
                        rn = hq & 7 if viacap else (hq >> 8) & 7
                        if viacap:
                            capf.add(thumb.bl_target(rom, q - 4))
                        else:
                            sites.append(site(q, rom[q:q + 2], struct.pack("<H", cmp_retarget(hq, 255)), "LEVEL255",
                                              "TryIncrementMonLevel: next level > MAX_LEVEL (cmp #100 -> #255)", "table-user idiom:next-level bound"))
                            capf.add(None)
                        for z in range(st, q, 2):
                            if thumb.hw(rom, z) == (0x0600 | (rn << 3) | rn) and thumb.hw(rom, z + 4) == (0x0E00 | (rn << 3) | rn) or \
                               thumb.hw(rom, z) == (0x0600 | (rn << 3) | rn) and thumb.hw(rom, z + 2) == (0x0E00 | (rn << 3) | rn):
                                z2 = z + 2 if thumb.hw(rom, z + 2) == (0x0E00 | (rn << 3) | rn) else z + 4
                                sites.append(site(z, rom[z:z + 2], struct.pack("<H", 0x0400 | (rn << 3) | rn), "LEVEL255",
                                                  "TryIncrementMonLevel: next level kept as 16 bits (lsls #24 -> #16), so 255 + 1 = 256 is refused by the cap",
                                                  "table-user idiom:next-level u8"))
                                sites.append(site(z2, rom[z2:z2 + 2], struct.pack("<H", 0x0C00 | (rn << 3) | rn), "LEVEL255",
                                                  "TryIncrementMonLevel: next level kept as 16 bits (lsrs #24 -> #16)", "table-user idiom:next-level u8"))
                                break
                        else:
                            unresolved.append("LEVEL255: TryIncrementMonLevel next-level u8 wrap not found")
                        break
    if clamps != 1:
        unresolved.append("LEVEL255: %d TryIncrementMonLevel +400 clamps (expected 1)" % clamps)
    if clamps and not capf:
        unresolved.append("LEVEL255: TryIncrementMonLevel level bound not found")
    for cf in [c for c in capf if c is not None]:
        st, en = cf, func_bounds(rom, cf + 2)[1]
        m100 = [q for q in range(cf, (en or cf + 4) + 2, 2) if thumb.hw(rom, q) == 0x2064]
        if not m100:
            unresolved.append("LEVEL255: level-cap function 0x%X has no movs r0,#100" % cf)
        for q in m100:
            sites.append(site(q, rom[q:q + 2], struct.pack("<H", 0x20FF), "LEVEL255",
                              "level-cap function: uncapped maximum 100 -> 255 (the hack's own caps stay)", "callee of TryIncrementMonLevel"))
    # level-100 checks inside the experience-table readers (exp bar, summary next-level...): CMP rX,#99/#100 whose
    # register was just loaded by LDRB (a level byte: summary->level, struct level), no call in between
    for u in users:
        st, en = func_range(rom, u)
        if st is None or en is None:
            continue
        for j in range(st, en, 2):
            c = thumb.cmp_imm(thumb.hw(rom, j))
            if not c or c[1] not in (100, 99):
                continue
            okld = False
            for q in range(j - 2, j - 8, -2):
                hq = thumb.hw(rom, q)
                if (hq & 0xF800) == 0xF800 or (hq & 0xF800) == 0xF000:
                    break
                if ((hq & 0xF800) == 0x7800 or (hq & 0xFE00) == 0x5C00) and (hq & 7) == c[0]:
                    okld = True
                    break
            if okld and not any(s_["off"] <= j < s_["off"] + len(s_["post"]) for s_ in sites):
                sites.append(site(j, rom[j:j + 2], struct.pack("<H", cmp_retarget(thumb.hw(rom, j), 255 if c[1] == 100 else 254)), "LEVEL255",
                                  "level byte check inside an experience-table reader (cmp #%d -> #%d)" % (c[1], 255 if c[1] == 100 else 254),
                                  "table-user idiom:level-byte-check"))
    return t, rows, nrows, sites, notes, unresolved, getters, C, (base, off, stride, count)


def level_checks_tracked(rom, getters, data_level, maxes=(100, 99), fwd=48):
    """GetMonData/GetBoxMonData(mon, MON_DATA_LEVEL) followed by CMP Rn,#100/#99 on the result, tracking it through
    register copies (low and high), u8/u16 zero-extensions and stack slots, across calls when it sits in r4-r11,
    until a return, an unconditional branch or every copy is overwritten."""
    calls = thumb.calls_to(rom, getters)
    out = []
    for ret, (t, kind, start) in sorted(calls.items()):
        if not any(thumb.hw(rom, k) == (0x2100 | data_level) for k in range(max(0, start - 16), start, 2)):
            continue
        live, slots = {0}, set()
        k = ret
        while k < ret + 2 * fwd:
            h = thumb.hw(rom, k)
            if (h & 0xF800) == 0xF000 and (thumb.hw(rom, k + 2) & 0xF800) == 0xF800:
                live -= {0, 1, 2, 3}
                k += 4
                if not live and not slots:
                    break
                continue
            if (h & 0xFF00) == 0xBD00 or (h & 0xFF87) == 0x4700 or (h & 0xF800) == 0xE000:
                break
            c = thumb.cmp_imm(h)
            if c and c[0] in live and c[1] in maxes:
                out.append({"off": k, "imm": c[1], "reg": c[0], "call": ret - 4})
                k += 2
                continue
            def setr(rd, src_live):
                if src_live:
                    live.add(rd)
                else:
                    live.discard(rd)
            if (h & 0xF000) == 0x0000 and (h & 0xF800) != 0x1800:  # lsls/lsrs imm
                setr(h & 7, ((h >> 3) & 7) in live)
            elif (h & 0xFFC0) == 0x1C00:  # adds rd,rm,#0
                setr(h & 7, ((h >> 3) & 7) in live)
            elif (h & 0xFF00) == 0x4600:  # mov (hi)
                setr((h & 7) | ((h >> 4) & 8), ((h >> 3) & 15) in live)
            elif (h & 0xF800) == 0x9000:  # str rX,[sp,#imm]
                sl = h & 0xFF
                if ((h >> 8) & 7) in live:
                    slots.add(sl)
                else:
                    slots.discard(sl)
            elif (h & 0xF800) == 0x9800:  # ldr rX,[sp,#imm]
                setr((h >> 8) & 7, (h & 0xFF) in slots)
            else:
                rd = None
                if (h & 0xE000) == 0x0000 or (h & 0xFC00) == 0x4000:
                    rd = h & 7
                elif (h & 0xE000) == 0x2000 and (h & 0xF800) != 0x2800:
                    rd = (h >> 8) & 7
                elif (h & 0xF800) == 0x4800:
                    rd = (h >> 8) & 7
                elif (h & 0xF000) in (0x6000, 0x7000, 0x8000) and (h & 0x0800):
                    rd = h & 7
                elif (h & 0xF000) == 0x5000 and ((h & 0x0800) or (h & 0x0E00) == 0x0600):
                    rd = h & 7
                elif (h & 0xF800) == 0xA000 or (h & 0xF800) == 0xA800:
                    rd = (h >> 8) & 7
                if rd is not None:
                    live.discard(rd)
                if (h & 0xFF00) == 0x4400 and ((h & 7) | ((h >> 4) & 8)) in live:  # add hi
                    live.discard((h & 7) | ((h >> 4) & 8))
            if not live and not slots:
                break
            k += 2
    return out


def struct_level_checks(rom, maxes=(100, 99), level_off=84):
    """MOVS rA,#84 ; LDRB rB,[rX,rA] ; CMP rB,#100/#99 (struct Pokemon .level, modern gcc register offset;
    Elite Redux keeps .level at +60)."""
    import numpy as np
    a = np.frombuffer(rom[:len(rom) // 2 * 2], dtype="<u2")
    out = []
    for k in np.nonzero((a & 0xF8FF) == (0x2000 | level_off))[0] * 2:
        k = int(k)
        ra = (thumb.hw(rom, k) >> 8) & 7
        for j in range(k + 2, k + 10, 2):
            h = thumb.hw(rom, j)
            if (h & 0xFE00) == 0x5C00 and ((h >> 6) & 7) == ra:
                rb = h & 7
                for q in range(j + 2, j + 10, 2):
                    c = thumb.cmp_imm(thumb.hw(rom, q))
                    if c and c[0] == rb and c[1] in maxes:
                        out.append({"off": q, "imm": c[1]})
                        break
                    hq = thumb.hw(rom, q)
                    if (hq & 0xF000) == 0xD000 or (hq & 0xF800) == 0xF000:
                        break
                break
    return out


def func_range(rom, o, lim=0x1400):
    st = next((k for k in range(o, max(0, o - lim), -2) if (thumb.hw(rom, k) & 0xFF00) == 0xB500), None)
    en = next((k for k in range(o + 2, o + lim, 2) if (thumb.hw(rom, k) & 0xFF00) == 0xB500), None)
    return st, en


def ev_sites_remap(rom, getters, evcount, ev_fields, ribbon_ranges, have):
    """EV total 510 -> 1536 in every function that reads EVs (GetMonEVCount, or GetMonData with an EV field), and
    in the tiny 'return 510' cap function those functions call (expansion GetCurrentEVCap with no cap set)."""
    import scan
    pts = scan.ev_read_calls(rom, getters, evcount, ev_fields)
    funcs = set()
    for p in pts:
        st, en = func_range(rom, p)
        if st is not None and en is not None:
            funcs.add((st, en))
    out = []

    def free(k, n):
        return not any(k < t["off"] + len(t["post"]) and t["off"] < k + n for t in have + out)

    def in_ribbon(k):
        return any(a <= k < b for a, b in ribbon_ranges)

    for st, en in sorted(funcs):
        if in_ribbon(st):
            continue
        for x in scan.ev_idioms_all(rom, [st], radius=en - st):
            if x["off"] < st or x["off"] >= en and x["len"] == 2:
                pass
            if free(x["off"], x["len"]):
                out.append(site(x["off"], rom[x["off"]:x["off"] + x["len"]], x["post"], "EVTOTAL",
                                "EV total in an EV function: " + x["kind"], "semantic:ev-function-idiom"))
        # tiny cap functions called from here
        for k in range(st, en, 2):
            if (thumb.hw(rom, k) & 0xF800) == 0xF000 and (thumb.hw(rom, k + 2) & 0xF800) == 0xF800:
                t = thumb.bl_target(rom, k)
                if t is not None and 0 <= t < len(rom) - 6 and rom[t:t + 6] == bytes.fromhex("ff2040007047") and free(t, 4):
                    out.append(site(t, rom[t:t + 4], bytes.fromhex("c020c000"), "EVTOTAL",
                                    "EV cap function 'return 510' -> 1536 (the hack's EV cap with no cap set)", "callee:ev-cap-function"))
    # literal-pool sites may lie past `en`; ev_idioms_all reports the literal's own offset, which is fine
    return out, pts, funcs


def idioms_510(rom, lo, hi):
    """every 510/509 idiom in [lo, hi): movs #255 .. lsls #1 (gap <= 3), movs #254 ; adds #255,
    adds rX,#255 ; adds rX,#255 (rX zero before), and LDR literals 0x1FE/0x1FD."""
    out = {}
    for k in range(lo, hi, 2):
        h = thumb.hw(rom, k)
        m = thumb.movs_imm(h)
        if m and m[1] == 255:
            j = thumb.movs_lsls_pair(rom, k, 255, 1)
            if j is not None:
                out[k] = (2, struct.pack("<H", (h & 0xFF00) | 192), "510 (movs #255 .. lsls #1) -> 1536: movs")
                out[j] = (2, struct.pack("<H", (thumb.hw(rom, j) & ~(0x1F << 6)) | (3 << 6)), "510 (movs #255 .. lsls #1) -> 1536: lsls")
        elif m and m[1] == 254 and thumb.hw(rom, k + 2) == (0x3000 | (m[0] << 8) | 0xFF):
            out[k] = (4, struct.pack("<HH", 0x2000 | (m[0] << 8) | 192, (m[0] << 3) | m[0] | (3 << 6)), "509 (movs #254 ; adds #255) -> 1536")
        elif (h & 0xF8FF) == 0x30FF and thumb.hw(rom, k + 2) == h and thumb.hw(rom, k - 2) != h:
            r = (h >> 8) & 7
            # rX known zero: a 'cmp rX,#0 ; bne/beq' or 'movs rX,#0' within the 8 halfwords before
            z = any(thumb.hw(rom, q) in (0x2800 | (r << 8), 0x2000 | (r << 8)) for q in range(k - 16, k, 2))
            if z:
                out[k] = (4, struct.pack("<HH", 0x2000 | (r << 8) | 192, (r << 3) | r | (3 << 6)), "510 (adds #255 ; adds #255 from zero) -> 1536")
        else:
            L = thumb.ldr_lit(rom, k)
            if L and L[1] + 4 <= len(rom):
                v = struct.unpack_from("<I", rom, L[1])[0]
                nv = {0x1FD: 0x5FF, 0x1FE: 0x600}.get(v)
                if nv:
                    out[L[1]] = (4, struct.pack("<I", nv), "literal 0x%X -> 0x%X" % (v, nv))
    return out


def ev_functions(rom, getters, ev_fields, per_stat=(252, 251, 255, 254)):
    """functions that call a getter and hold a per-stat EV constant (cmp/movs #252/#251/#255/#254) near a 510 idiom."""
    import numpy as np
    a = np.frombuffer(rom[:len(rom) // 2 * 2], dtype="<u2")
    cand = np.nonzero(((a & 0xF8FF) == 0x20FF) | ((a & 0xF8FF) == 0x20FE) | ((a & 0xF8FF) == 0x30FF))[0] * 2
    calls = thumb.calls_to(rom, getters)
    callpos = np.array(sorted(s for r, (t, kd, s) in calls.items()))
    res = {}
    for k in cand:
        k = int(k)
        st, en = func_range(rom, k)
        if st is None or en is None or (st, en) in res:
            continue
        i = np.searchsorted(callpos, st)
        if i >= len(callpos) or callpos[i] >= en:
            continue
        ps = [q for q in range(st, en, 2) if (thumb.cmp_imm(thumb.hw(rom, q)) or (None, None))[1] in per_stat]
        evf = [q for q in range(st, en, 2) if (thumb.hw(rom, q) & 0xFF00) in (0x2100, 0x3100) and (thumb.hw(rom, q) & 0xFF) in ev_fields]
        if ps:
            res[(st, en)] = (len(ps), len(evf))
    return res


RIBBON_NAMES = ("AreLeadMonEVsMaxedOut", "Special_AreLeadMonEVsMaxedOut", "ScrSpecial_AreLeadMonEVsMaxedOut")


def analyse_full(h, rom, others):
    """LEVEL255 + EVTOTAL sites for a remap engine. Returns (sites, table, notes, unresolved, skip) like r8b.analyse."""
    import scan
    rs = scan.refsym(h)
    t, rows, nrows, sites, notes, unresolved, getters, C, sp = analyse_remap(h, rom, rs)
    # level checks after GetMonData(LEVEL), struct level checks, the Day Care loop (callers of TryIncrementMonLevel)
    def free(k, n=2):
        return not any(k < s["off"] + len(s["post"]) and s["off"] < k + n for s in sites)
    nlev = 0
    hits = {d: len(level_checks_tracked(rom, getters, d)) for d in range(C["level"] - 2, C["level"] + 4)}
    dl = max(hits, key=lambda d: (hits[d], d == C["level"]))
    if dl != C["level"]:
        notes.append("MON_DATA_LEVEL in this hack is %d (the code's most common level read before a 100 check), not the "
                     "engine version's %d: the hack added data fields; %d is used" % (dl, C["level"], dl))
    C = dict(C, level=dl)
    for x in level_checks_tracked(rom, getters, C["level"]):
        if free(x["off"]):
            hw_ = thumb.hw(rom, x["off"])
            sites.append(site(x["off"], rom[x["off"]:x["off"] + 2], struct.pack("<H", cmp_retarget(hw_, 255 if x["imm"] == 100 else 254)),
                              "LEVEL255", "maximum-level check after GetMonData(MON_DATA_LEVEL) (cmp #%d -> #%d)" % (x["imm"], 255 if x["imm"] == 100 else 254),
                              "semantic:getmondata-level (tracked)"))
            nlev += 1
    lvo = timl_level_offset(rom, sites)
    if lvo is not None and lvo != C["lvoff"]:
        notes.append("struct Pokemon .level is at +%d in this hack (read by TryIncrementMonLevel), not +%d" % (lvo, C["lvoff"]))
        C = dict(C, lvoff=lvo)
    for x in struct_level_checks(rom, level_off=C["lvoff"]):
        if free(x["off"]):
            hw_ = thumb.hw(rom, x["off"])
            sites.append(site(x["off"], rom[x["off"]:x["off"] + 2], struct.pack("<H", cmp_retarget(hw_, 255 if x["imm"] == 100 else 254)),
                              "LEVEL255", "maximum-level check on struct Pokemon .level (+84) (cmp #%d -> #%d)" % (x["imm"], 255 if x["imm"] == 100 else 254),
                              "semantic:struct-level"))
            nlev += 1
    if h["key"] == "elite-redux":
        # Elite Redux's own level caps (GetLevelCap): three u8 tables by difficulty, 10 entries by badge count; the last
        # entry (all badges, after the Champion) is its uncapped 100 -> 255; the badge caps stay
        for tb in (bytes([20, 28, 44, 55, 65, 80, 90, 100, 100, 100]), bytes([18, 25, 40, 50, 55, 70, 85, 92, 95, 100]),
                   bytes([16, 23, 36, 45, 50, 55, 60, 70, 80, 100])):
            q = rom.find(tb)
            if q < 0 or rom.find(tb, q + 1) >= 0:
                unresolved.append("LEVEL255: Elite Redux level-cap table %s not found once" % list(tb))
                continue
            sites.append(site(q + 9, rom[q + 9:q + 10], b"\xff", "LEVEL255",
                              "Elite Redux level caps %s...: the last (post-Champion) cap 100 -> 255" % list(tb[:3]), "content:level-cap-table"))
        # its callers' clamps 'if (levelcap >= MAX_LEVEL) levelcap = MAX_LEVEL' and 'level < cap' guards
        capfuncs = set()
        for tb in (bytes([20, 28, 44, 55, 65, 80, 90, 100, 100, 100]),):
            q = rom.find(tb)
            for w in frfam.all_word_refs(rom, GBA + q):
                for u in frfam.ldr_users(rom, w):
                    a_, b_ = func_range(rom, u)
                    if a_ is not None:
                        # the entry may sit a few loads before the push (gcc schedules literal loads first)
                        for c_ in range(a_ - 8, a_ + 2, 2):
                            if thumb.calls_to(rom, [c_]):
                                capfuncs.add(c_)
                                break
        notes.append("Elite Redux level-cap readers at %s" % ", ".join("0x%08X" % (GBA + c) for c in sorted(capfuncs)))
        for x in level_checks_tracked_any(rom, sorted(capfuncs)):
            if free(x["off"]):
                hw_ = thumb.hw(rom, x["off"])
                sites.append(site(x["off"], rom[x["off"]:x["off"] + 2], struct.pack("<H", cmp_retarget(hw_, 255 if x["imm"] == 100 else 254)),
                                  "LEVEL255", "check of the level cap against MAX_LEVEL (cmp #%d -> #%d)" % (x["imm"], 255 if x["imm"] == 100 else 254),
                                  "semantic:level-cap result"))
                nlev += 1
    if nlev < 3:
        unresolved.append("LEVEL255: only %d level-100 checks after a level read" % nlev)
    tim = [s for s in sites if "TryIncrementMonLevel: table" in s["what"]]
    dc = 0
    if tim:
        st, _ = func_bounds(rom, tim[0]["off"])
        for ret, (tg, kind, start) in thumb.calls_to(rom, [st]).items():
            for q in range(start - 0x10, start, 2):
                m = thumb.movs_imm(thumb.hw(rom, q))
                if m and m[1] == 100 and free(q):
                    sites.append(site(q, rom[q:q + 2], struct.pack("<H", (thumb.hw(rom, q) & 0xFF00) | 255), "LEVEL255",
                                      "Day Care: level-up loop count MAX_LEVEL 100 -> 255 (movs before the TryIncrementMonLevel call)",
                                      "caller idiom:ApplyDaycareExperience"))
                    dc += 1
            for q in range(start - 0x30, start + 0x30, 2):
                c = thumb.cmp_imm(thumb.hw(rom, q))
                if c and c[1] in (99, 100) and free(q):
                    sites.append(site(q, rom[q:q + 2], struct.pack("<H", cmp_retarget(thumb.hw(rom, q), 254 if c[1] == 99 else 255)), "LEVEL255",
                                      "Day Care: level-up loop bound (cmp #%d)" % c[1], "caller idiom:ApplyDaycareExperience"))
                    dc += 1
        notes.append("TryIncrementMonLevel at 0x%08X; %d caller(s); Day Care loop sites: %d" % (GBA + st, len(thumb.calls_to(rom, [st])), dc))
        if dc == 0:
            unresolved.append("LEVEL255: Day Care level-up loop bound not found")
    # EVTOTAL
    ribbon = []
    for n in RIBBON_NAMES:
        s = scan.sym_off(rs, n) if rs else None
        if s:
            ribbon.append((s[0], s[0] + (s[1] or 0x40)))
    evc = [x for x in (scan.sym_off(rs, "GetMonEVCount") if rs else None,) if x]
    evcount = [x[0] for x in evc]
    pts = scan.ev_read_calls(rom, getters, evcount, C["ev"])
    funcs = set(ev_functions(rom, getters, C["ev"]).keys())
    for p in pts:
        a, b = func_range(rom, p)
        if a is not None and b is not None:
            funcs.add((a, b))
    if not ribbon:
        # the Effort Ribbon special: a short function that calls GetMonEVCount and compares with 510
        for r, (tg, kind, start) in thumb.calls_to(rom, evcount).items():
            a, b = func_range(rom, start)
            if a is not None and b is not None and b - a < 0x60:
                ribbon.append((a, b))
    evs = []
    skipped510 = []
    for a, b in sorted(funcs):
        if any(x <= a < y for x, y in ribbon):
            continue
        for o, (n, post, kind) in sorted(idioms_510(rom, a, b).items()):
            if struct_field_compare(rom, o, n) or any(o2 < o <= o2 + 8 for o2 in skipped510):
                if struct_field_compare(rom, o, n):
                    skipped510.append(o)
                    notes.append("0x%08X: a 510 compared with a struct halfword (ldrh), not an EV total: left as is" % (GBA + o))
                continue
            if free(o, n) and not any(o < s["off"] + len(s["post"]) and s["off"] < o + n for s in evs):
                evs.append(site(o, rom[o:o + n], post, "EVTOTAL", "EV total in an EV function (0x%08X): %s" % (GBA + a, kind),
                                "semantic:ev-function-idiom"))
    # the u8 clamp '(510 - total) as u8' = movs rX,#2 ; negs rX,rX ; subs ... after a 510 site in the same function
    for e in list(evs):
        for q in range(e["off"], e["off"] + 0x60, 2):
            hq = thumb.hw(rom, q)
            m = thumb.movs_imm(hq)
            if m and m[1] == 2 and thumb.hw(rom, q + 2) == (0x4240 | (m[0] << 3) | m[0]) and free(q) and \
                    not any(q == x["off"] for x in evs):
                evs.append(site(q, rom[q:q + 2], struct.pack("<H", 0x2000 | (m[0] << 8)), "EVTOTAL",
                                "u8 clamp (510 - total) -> (1536 - total): movs #2 -> movs #0 before negs", "semantic:ev-u8-clamp"))
    # the tiny 'return 510' EV cap function
    import numpy as np
    p = rom.find(bytes.fromhex("ff2040007047"))
    while p != -1:
        if p % 2 == 0:
            cl = thumb.calls_to(rom, [p])
            if cl and all(any(a <= s_ < b for a, b in funcs) or near_per_stat(rom, s_) for r, (tg, kind, s_) in cl.items()):
                evs.append(site(p, rom[p:p + 4], bytes.fromhex("c020c000"), "EVTOTAL",
                                "EV cap function 'return 510' -> 1536 (called from %s)" % ", ".join("0x%08X" % (GBA + s_) for r, (tg, kd, s_) in cl.items()),
                                "callee:ev-cap-function"))
        p = rom.find(bytes.fromhex("ff2040007047"), p + 1)
    if ribbon:
        notes.append("Effort Ribbon check left as retail: %s" % ", ".join("0x%08X" % (GBA + a) for a, b in ribbon))
    if not evs:
        unresolved.append("EVTOTAL: no EV total site found")
    notes.append("EV functions with 510 sites: %s" % sorted({s["what"].split("(")[1].split(")")[0] for s in evs if "EV function" in s["what"]}))
    sites += evs
    if h["key"] == "soulgold-gba":
        # lane K1: the trainer party builder's level clamp (CreateNPCTrainerPartyFromTrainer, level-scaling path):
        # adds r2,r3,#0 ; cmp r3,#100 ; bls +2 ; movs r2,#100 -> 255 in both places
        q = 0x8CE0A
        if rom[q - 2:q + 6] != bytes.fromhex("1a1c642b00d96422"):
            unresolved.append("LEVEL255: SoulGold party builder clamp at 0x%08X not as read" % (GBA + q))
        else:
            sites.append(site(q, rom[q:q + 2], struct.pack("<H", 0x2BFF), "LEVEL255",
                              "trainer party builder: level clamp cmp r3,#100 -> #255", "read from SoulGold's own code (lane K1)"))
            sites.append(site(q + 4, rom[q + 4:q + 6], struct.pack("<H", 0x22FF), "LEVEL255",
                              "trainer party builder: level clamp movs r2,#100 -> #255", "read from SoulGold's own code (lane K1)"))
    table = {"old": t, "remap": REMAP, "rows": rows, "nrows": nrows, "er": h["key"] == "elite-redux",
             "species": {"base": "0x%08X" % (GBA + sp[0]), "growthOffset": sp[1], "entrySize": sp[2], "count": sp[3]}}
    notes.append("21-bit experience field: levels 101-255 keep each curve's shape scaled so that level 255 needs %d exp "
                 "(the field holds at most %d)" % (TOP, FIELD_MAX))
    return sites, table, notes, unresolved, {}


def finish_remap(rom, others, sites, table, find_cave):
    er = table["er"]
    words = [0xFFFFFFFF] * NWORDS
    lv = []
    for g in range(6):
        row = curve_ext(g, table["rows"][g], er)
        for n in range(256):
            words[REMAP * g * 101 + n] = row[n]
        lv.append(row)
    newtab = struct.pack("<%dI" % NWORDS, *words)
    cave = find_cave([rom] + others, len(newtab) + 0x400)
    if cave is None:
        raise HackError("no free cave")
    for s in sites:
        if s.get("tableptr") is not None:
            s["post"] = struct.pack("<I", GBA + cave + s.pop("tableptr"))
    sites.append(site(cave, b"\xff" * len(newtab), newtab, "LEVEL255",
                      "extended experience table: 24 rows x 101 words, curve g at entries 404g..404g+403 (levels 0-255, then 0xFFFFFFFF)",
                      "cave (0xFF run free in the hack and its Un-Nerf build, no ROM word points into it)"))
    table.pop("rows", None)
    table.update({"cave": cave, "len": len(newtab), "sha1": __import__("hashlib").sha1(newtab).hexdigest(),
                  "lv101": [lv[g][101] for g in range(6)], "lv255": [lv[g][255] for g in range(6)],
                  "layout": "entry index = growthRate(remapped, 4g) * 101 + level"})
    return sites


def struct_field_compare(rom, o, n):
    """the register holding 510 is compared with a value just loaded by LDRH (a struct halfword, not an EV total)."""
    h = thumb.hw(rom, o)
    m = thumb.movs_imm(h)
    if not m:
        return False
    r = m[0]
    for q in range(o, o + 12, 2):
        hq = thumb.hw(rom, q)
        if (hq & 0xFFC0) == 0x4280 and (((hq >> 3) & 7) == r or (hq & 7) == r):
            other = (hq & 7) if ((hq >> 3) & 7) == r else ((hq >> 3) & 7)
            for z in range(q - 2, q - 10, -2):
                hz = thumb.hw(rom, z)
                if (hz & 0xF800) == 0x8800 and (hz & 7) == other:
                    return True
            return False
    return False


def near_per_stat(rom, o, win=0x300):
    """a per-stat EV compare (cmp #252/#255) within win bytes after o (the caller of an EV cap function)."""
    return any((thumb.cmp_imm(thumb.hw(rom, q)) or (0, 0))[1] in (252, 255) for q in range(o, o + win, 2))


def level_checks_tracked_any(rom, funcs, maxes=(100, 99)):
    """CMP Rn,#100/#99 on the result of a call to any of funcs (tracked like level_checks_tracked)."""
    import collections
    saved = {}
    out = []
    calls = thumb.calls_to(rom, funcs)
    for ret, (t, kind, start) in calls.items():
        live = {0}
        for k in range(ret, ret + 0x40, 2):
            h = thumb.hw(rom, k)
            if (h & 0xF800) == 0xF000 or (h & 0xFF00) == 0xBD00 or (h & 0xFF87) == 0x4700 or (h & 0xF800) == 0xE000:
                break
            c = thumb.cmp_imm(h)
            if c and c[0] in live and c[1] in maxes:
                out.append({"off": k, "imm": c[1]})
                continue
            if (h & 0xF000) == 0x0000 and (h & 0xF800) != 0x1800 or (h & 0xFFC0) == 0x1C00:
                if ((h >> 3) & 7) in live:
                    live.add(h & 7)
                else:
                    live.discard(h & 7)
    return out


def timl_level_offset(rom, sites):
    """the .level offset TryIncrementMonLevel reads: MOVS rA,#off ... LDRB rL,[rX,rA] ... ADDS rL,#1."""
    tim = [s_ for s_ in sites if "TryIncrementMonLevel: table" in s_["what"]]
    if not tim:
        return None
    st, _ = func_bounds(rom, tim[0]["off"])
    for k in range(st, tim[0]["off"], 2):
        h = thumb.hw(rom, k)
        if (h & 0xFE00) == 0x5C00:
            ra, rl = (h >> 6) & 7, h & 7
            for q in range(k - 2, st - 2, -2):
                m = thumb.movs_imm(thumb.hw(rom, q))
                if m and m[0] == ra:
                    if any(thumb.hw(rom, z) == (0x3001 | (rl << 8)) for z in range(k + 2, tim[0]["off"] + 8, 2)):
                        return m[1]
                    break
    return None
