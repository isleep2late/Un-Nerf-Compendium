"""UNTESTED DRAFT. Lane H3: event-script and trainer-table readers for Emerald-based hacks (legacy trainerbattle
format, pokeemerald through expansion 1.9). Everything is found in the plain hack ROM by content."""
import re
import struct

import g3text

GBA = 0x08000000
TB_NPTR = {0: 2, 1: 3, 2: 3, 3: 1, 4: 3, 5: 2, 6: 4, 7: 3, 8: 4}


def trainerbattles(rom):
    """Every legacy-format trainerbattle command: {off,type,tid,len,ptrs}."""
    out = []
    for m in re.finditer(rb"\x5c[\x00-\x08]", rom):
        off = m.start()
        t = rom[off + 1]
        if t in (5, 7):
            continue
        n = TB_NPTR[t]
        if off + 6 + 4 * n > len(rom):
            continue
        tid, lid = struct.unpack_from("<HH", rom, off + 2)
        if tid == 0 or tid > 4000 or lid > 0x100:
            continue
        ptrs = struct.unpack_from("<%dI" % n, rom, off + 6)
        if not all(GBA <= p < GBA + len(rom) for p in ptrs):
            continue
        out.append({"off": off, "type": t, "tid": tid, "len": 6 + 4 * n, "ptrs": ptrs})
    return out


def event_ptr(tb):
    """The script that runs after the battle is won: types 1/2 ptr3, 6/8 ptr4; 0/3/4 continue after the command."""
    t = tb["type"]
    if t in (1, 2):
        return tb["ptrs"][2]
    if t in (6, 8):
        return tb["ptrs"][3]
    return GBA + tb["off"] + tb["len"]


def walk(rom, start, depth=2, window=0x180):
    """Byte-pattern walk: the window after start plus the windows of call/goto targets met in it (depth levels).
    Returns (setflags, giveitems) with offsets."""
    seen = set()
    flags, items = [], []

    def go(a, d):
        o = a - GBA
        if o in seen or not 0 <= o < len(rom):
            return
        seen.add(o)
        w = rom[o:o + window]
        end = w.find(b"\x02")  # 'end' ... a heuristic stop: first 'end'/'return' byte at a command boundary is unknown
        for m in re.finditer(rb"\x29(..)", w, re.S):
            flags.append((struct.unpack("<H", m.group(1))[0], o + m.start()))
        for m in re.finditer(rb"\x1a\x00\x80(..)\x1a\x01\x80(..)\x09\x00", w, re.S):
            items.append((struct.unpack("<H", m.group(1))[0], struct.unpack("<H", m.group(2))[0], o + m.start()))
        if d > 0:
            for m in re.finditer(rb"[\x04\x05](....)", w, re.S):
                p = struct.unpack("<I", m.group(1))[0]
                if GBA <= p < GBA + len(rom) and (p - GBA) not in seen:
                    go(p, d - 1)
        del end
    go(start, depth)
    return flags, items


def bagfull_after(rom, off):
    """After a giveitem (setorcopyvar x2 + callstd 0): compare VAR_RESULT, 0 ; goto_if 1 -> ptr. Returns ptr or None."""
    o = off + 12
    w = rom[o:o + 14]
    m = re.match(rb"\x21\x0d\x80\x00\x00\x06\x01(....)", w, re.S)
    if m:
        return struct.unpack("<I", m.group(1))[0]
    return None


# ------------------------------------------------------------------ trainer table, located by the scripts' trainer ids
NAME = re.compile(rb"[\xbb-\xee][\xbb-\xee\x00\xad\xae\xb4\xa1-\xaa]{0,10}\xff")
LAYOUTS = {  # (record size, name offset, class offset, party ptr offset, party size offset, mon stride/species offset)
    "legacy40": (40, 4, 1, 0x24, 0x20),
    "e16": (32, 0x13, 0x10, 0x04, 0x1F),
    "e19": (36, 0x13, 0x10, 0x04, 0x20),
}


def locate_trainers(rom, tids, layouts=("legacy40", "e16", "e19")):
    """The trainer table base: the layout and base at which the most script trainer ids decode as names."""
    names = set(m.start() for m in NAME.finditer(rom))
    tids = sorted(set(tids))
    best = (0, None, None)
    probe = tids[len(tids) // 2]
    for lay in layouts:
        S, N = LAYOUTS[lay][0], LAYOUTS[lay][1]
        for p in names:
            b = p - N - S * probe
            if b < 0 or b % 4:
                continue
            hit = sum(1 for t in tids if (b + S * t + N) in names)
            if hit > best[0]:
                best = (hit, lay, b)
    return best


def trainer(rom, lay, base, tid):
    S, N, C, P, Z = LAYOUTS[lay]
    o = base + S * tid
    rec = {"tid": tid, "name": g3text.dec(rom, o + N, 12), "class": rom[o + C]}
    if lay == "legacy40":
        rec["flags"] = rom[o]
    rec["party_ptr"] = struct.unpack_from("<I", rom, o + P)[0]
    rec["party_size"] = rom[o + Z]
    return rec


def party_species(rom, lay, rec):
    p = rec["party_ptr"] - GBA
    n = rec["party_size"]
    if not (0 <= p < len(rom)) or not 0 < n <= 6:
        return []
    if lay == "legacy40":
        stride = {0: 8, 1: 16, 2: 8, 3: 16}[rec["flags"] & 3]
        return [struct.unpack_from("<H", rom, p + stride * i + 4)[0] for i in range(n)]
    # expansion TrainerMon: nickname*, ev*, iv u32, moves[4], species
    return [struct.unpack_from("<H", rom, p + 32 * i + 20)[0] for i in range(n)]


def class_names(rom, n_needed=60):
    """Trainer class name table: 13-byte names (legacy) or {name[13], money, ball} records; found by the run of
    names that holds 'LEADER'/'Leader' and 'ELITE FOUR'/'Elite Four'."""
    out = {}
    for lead, e4 in (("LEADER", "ELITE FOUR"), ("Leader", "Elite Four")):
        a = rom.find(g3text.enc(lead))
        while a >= 0:
            for S in (13, 16, 20):
                for k in range(-3, 4):
                    q = a + S * k
                    if g3text.dec(rom, q, 13) == e4 and rom.find(g3text.enc(e4), q, q + 14) == q:
                        base = a - S * 32 if True else 0
                        out[(S, a, k)] = base
            a = rom.find(g3text.enc(lead), a + 1)
    return out
