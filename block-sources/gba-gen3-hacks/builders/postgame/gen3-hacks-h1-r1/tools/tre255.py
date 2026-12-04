"""Lane R1 (quant14): LEVEL255 for Team Rocket Edition Johto (expansion-legacy, agbcc; u32 experience). The hack raises
its own maximum to 150 with a 151-level experience table (8 curves, stride 604). With LEVEL255 on, the table becomes 8
curves x 256 levels (stride 1024) and every 150/149 bound of the level code becomes 255/254; with the block off, the hack's
own 150 stays. Sites are found by idiom and counted (never by fixed address):
  table: Medium Fast 0,1,8,27.. with Erratic level 2 = 15 at +604+8; every aligned pointer to it; no pointer into it
  stride: MOVS Rx,#151 ; LSLS Rx,Rx,#2 next to a table load -> MOVS Rx,#128 ; LSLS Rx,Rx,#3
  max index: MOVS Rx,#150 ; LSLS Rx,Rx,#2 next to a table load -> MOVS Rx,#255 ; LSLS Rx,Rx,#2
  level-from-exp loops: ADDS Rx,#1 ; CMP Rx,#150 ; BGT next to a table load -> CMP Rx,#255
  TryIncrementMonLevel: LDRB Rx (the u8 next level) ; CMP Rx,#150 ; BHI next to a table load -> CMP Rx,#0 ; BEQ
  GetMonData(MON_DATA_LEVEL) results: MOVS R1,#56 ; BL GetMonData ; CMP R0,#150/#149 -> #255/#254
  Day Care loop: BL TryIncrementMonLevel ... CMP Rx,#149 ; BLE -> CMP Rx,#254
  summary: LDRB Rx,[Ry,#5] (level) ; CMP Rx,#149 ; BHI next to a table load -> CMP Rx,#254"""
import struct

import thumb
from caps_hack import site
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "gen3-caps"))

GBA = 0x08000000
OLD_N = 151
NEW_N = 256
CURVES = 8
EXPECT = {"pointer": 19, "stride": 18, "maxidx": 1, "loop": 2, "tryinc": 1, "getlevel": 8, "daycare": 1, "summary": 2}


class TreError(Exception):
    pass


def find_table(rom):
    row = struct.pack("<20I", *[n ** 3 for n in range(2, 22)])
    out = []
    p = rom.find(row)
    while p != -1:
        t = p - 8
        if t % 4 == 0 and struct.unpack_from("<2I", rom, t) == (0, 1) and struct.unpack_from("<I", rom, t + 4 * OLD_N + 8)[0] == 15:
            out.append(t)
        p = rom.find(row, p + 1)
    if len(out) != 1:
        raise TreError("experience table: %d candidates with stride %d" % (len(out), 4 * OLD_N))
    return out[0]


def ldr_users(rom, p, back=1024):
    out = []
    for k in range(max(0, p - back), p, 2):
        x = thumb.ldr_lit(rom, k)
        if x and x[1] == p:
            out.append(k)
    return out


def _pair(rom, k, imm, shift):
    m = thumb.movs_imm(thumb.hw(rom, k))
    if not m or m[1] != imm:
        return None
    for j in range(k + 2, k + 8, 2):
        l = thumb.lsls_imm(thumb.hw(rom, j))
        if l and l[0] == m[0] and l[1] == m[0] and l[2] == shift:
            return j
    return None


def level_sites(rom):
    T = find_table(rom)
    vals = struct.unpack_from("<%dI" % (OLD_N * CURVES), rom, T)
    ptrs = [o for o in range(0, len(rom) - 3, 4) if struct.unpack_from("<I", rom, o)[0] == GBA + T]
    inside = [o for o in range(0, 0x5A0000, 4) if GBA + T < struct.unpack_from("<I", rom, o)[0] < GBA + T + 4 * OLD_N * CURVES
              and any(ldr_users(rom, o))]
    if inside:
        raise TreError("code literals pointing inside the experience table: %s" % [hex(o) for o in inside[:5]])
    users = sorted(u for p in ptrs for u in ldr_users(rom, p))
    S, n = [], {k: 0 for k in EXPECT}
    taken = set()

    def put(k, post, what, kind):
        pre = rom[k:k + len(post)]
        if k in taken:
            return
        taken.add(k)
        S.append(site(k, pre, post, "LEVEL255", what, "tre255:" + kind))

    for p in ptrs:
        S.append(dict(site(p, rom[p:p + 4], b"TABLEPTR", "LEVEL255", "experience table pointer -> extended table (8 curves x 256 levels)",
                           "tre255:table-pointer"), tableptr=True))
        n["pointer"] += 1
    window = sorted({k for u in users for k in range(max(0, u - 0x60) & ~1, u + 0x60, 2)})
    for k in window:
        if k in taken:
            continue
        h = thumb.hw(rom, k)
        j = _pair(rom, k, OLD_N, 2)
        if j is not None:
            put(k, struct.pack("<H", (h & 0xFF00) | 128), "curve stride 604 -> 1024 bytes (movs)", "stride")
            put(j, struct.pack("<H", (thumb.hw(rom, j) & ~(0x1F << 6)) | (3 << 6)), "curve stride 604 -> 1024 bytes (lsls)", "stride")
            n["stride"] += 1
            continue
        j = _pair(rom, k, OLD_N - 1, 2)
        if j is not None:
            put(k, struct.pack("<H", (h & 0xFF00) | 255), "table[curve][MAX_LEVEL] index 150 -> 255 (movs; the lsls #2 stays)", "maxidx")
            n["maxidx"] += 1
            continue
        c = thumb.cmp_imm(h)
        if not c:
            continue
        b = thumb.hw(rom, k + 2)
        prev = thumb.hw(rom, k - 2)
        if c[1] == 150 and (b & 0xFF00) == 0xDC00 and (prev & 0xF800) == 0x3000 and (prev & 0xFF) == 1 and ((prev >> 8) & 7) == c[0]:
            put(k, struct.pack("<H", (h & 0xFF00) | 255), "level from experience: loop bound 150 -> 255", "loop")
            n["loop"] += 1
        elif c[1] == 150 and (b & 0xFF00) == 0xD800 and (prev & 0xF800) == 0x7800 and (prev & 7) == c[0]:
            put(k, struct.pack("<H", (h & 0xFF00) | 0), "Day Care level-up: next level > 150 -> next level wrapped to 0 (cmp)", "tryinc")
            put(k + 2, struct.pack("<H", (b & 0xF0FF)), "Day Care level-up: bhi -> beq (refuse past 255)", "tryinc")
            n["tryinc"] += 1
        elif c[1] == 149 and (b & 0xFF00) == 0xD800 and any((thumb.hw(rom, q) & 0xF800) == 0x7800 and ((thumb.hw(rom, q) >> 6) & 0x1F) == 5
                                                             and (thumb.hw(rom, q) & 7) == c[0] for q in range(k - 8, k, 2)):
            put(k, struct.pack("<H", (h & 0xFF00) | 254), "summary: experience to the next level below the maximum level (cmp #149 -> #254)", "summary")
            n["summary"] += 1
    tryincs = [s for s in S if s["via"] == "tre255:tryinc"]
    if not tryincs:
        raise TreError("TryIncrementMonLevel not found")
    k = tryincs[0]["off"]
    while thumb.hw(rom, k) & 0xFF00 != 0xB500:
        k -= 2
    f_tryinc = k
    getters = set()
    for q in range(f_tryinc, tryincs[0]["off"], 2):
        t = thumb.bl_target(rom, q)
        if t is not None and thumb.movs_imm(thumb.hw(rom, q - 4)) == (1, 56):
            getters.add(t)
    for q in range(0, 0x5A0000, 2):
        t = thumb.bl_target(rom, q)
        if t is None:
            continue
        if t in getters and any(thumb.movs_imm(thumb.hw(rom, r)) == (1, 56) for r in range(q - 8, q, 2)):
            for r in range(q + 4, q + 12, 2):
                c = thumb.cmp_imm(thumb.hw(rom, r))
                if c and c[0] == 0 and c[1] in (150, 149):
                    new = 255 if c[1] == 150 else 254
                    put(r, struct.pack("<H", (thumb.hw(rom, r) & 0xFF00) | new),
                        "maximum-level check after GetMonData(MON_DATA_LEVEL) (cmp #%d -> #%d)" % (c[1], new), "getlevel")
                    n["getlevel"] += 1
                    break
        elif t == f_tryinc:
            for r in range(q + 4, q + 0x40, 2):
                c = thumb.cmp_imm(thumb.hw(rom, r))
                if c and c[1] == 149 and (thumb.hw(rom, r + 2) & 0xFF00) == 0xDD00:
                    put(r, struct.pack("<H", (thumb.hw(rom, r) & 0xFF00) | 254), "Day Care: level-up loop count 149 -> 254", "daycare")
                    n["daycare"] += 1
                    break
    if n != EXPECT:
        raise TreError("site counts %s, expected %s" % (n, EXPECT))
    return S, {"old": T, "tre": True, "vals": vals, "getters": ["0x%08X" % (GBA + g) for g in sorted(getters)],
               "TryIncrementMonLevel": "0x%08X" % (GBA + f_tryinc), "counts": n}


def build_table(table):
    import caps
    vals = table["vals"]
    rows = []
    for g in range(CURVES):
        old = list(vals[OLD_N * g:OLD_N * g + OLD_N])
        shape = g if g < 6 else 0
        if g >= 6 and old != list(vals[0:OLD_N]):
            raise TreError("curve %d is not a copy of Medium Fast" % g)
        f150 = caps.exp_formula(shape, OLD_N - 1)
        row = old[:]
        for lv in range(OLD_N, NEW_N):
            row.append(max(row[-1] + 1, old[-1] * caps.exp_formula(shape, lv) // f150))
        if max(row) >= 1 << 32:
            raise TreError("curve %d past u32" % g)
        rows.append(row)
    return struct.pack("<%dI" % (CURVES * NEW_N + 1), *(sum(rows, []) + [0])), rows
