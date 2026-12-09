#!/usr/bin/env python3
import argparse
import hashlib
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nds import Rom, narc_pack, narc_unpack, crc16
import blz

GAMES = {
    "white2": {"code": b"IRDO", "own": 22, "other": 23, "narc": "a/1/2/7", "field_ov": 36,
               "create": 0x021A0E00, "callsite": 0x021A1C5C, "keepform": 0x021A137C, "debug": 0x021B2168,
               "setparam": 0x0201CD48, "getparam": 0x0201CD24, "met": 0x02035990,
               "captures": [(166, 0x0219D0BC), (330, 0x0219D066)]},
    "black2": {"code": b"IREO", "own": 23, "other": 22, "narc": "a/1/2/7", "field_ov": 36,
               "create": 0x021A0DC0, "callsite": 0x021A1C1C, "keepform": 0x021A133C, "debug": 0x021B2130,
               "setparam": 0x0201CD1C, "getparam": 0x0201CCF8, "met": 0x02035964,
               "captures": [(166, 0x0219D07C), (330, 0x0219D026)]},
    "white": {"code": b"IRAO", "own": 20, "other": 21, "narc": "a/1/2/6", "field_ov": 21,
              "create": 0x021A96D8, "callsite": 0x021AA4F8, "keepform": 0x021A9B7E, "debug": 0x021B9794,
              "setparam": 0x02017E5C, "getparam": 0x02017E38, "met": 0x0202F1A8,
              "captures": [(92, 0x021B97BA), (227, 0x021B9760)]},
    "black": {"code": b"IRBO", "own": 21, "other": 20, "narc": "a/1/2/6", "field_ov": 21,
              "create": 0x021A96B8, "callsite": 0x021AA4D8, "keepform": 0x021A9B5E, "debug": 0x021B977C,
              "setparam": 0x02017E40, "getparam": 0x02017E1C, "met": 0x0202F190,
              "captures": [(92, 0x021B979A), (227, 0x021B9740)]},
}
OTHER = {"white2": "black2", "black2": "white2", "white": "black", "black": "white"}
DEBUG_FN = bytes.fromhex("38b5051c2888002805d169680e4a0020fff7eeff38bd012815d16968686a0968fff71cf86968041c686a4968fff716f8051c0648211c0022fff7daff0448024a291cfff7d5ff38bd")
MCAVE_OFF = 0x8C
MCAVE_END = 0xC8
SWARMS = {
    "black": [(16, 314, 15, 20), (19, 312, 15, 20), (22, 261, 15, 20), (24, 46, 15, 20)],
    "white": [(16, 313, 15, 20), (19, 311, 15, 20), (22, 228, 15, 20), (24, 285, 15, 20)],
    "black2": [(16, 314, 40, 45), (19, 312, 40, 45), (125, 122, 40, 45), (127, 166, 40, 45)],
    "white2": [(16, 313, 40, 45), (19, 311, 40, 45), (125, 185, 40, 45), (127, 168, 40, 45)],
}
STATICS = {"black": [644, 642], "white": [643, 641], "black2": [380, 643], "white2": [381, 644]}
MARK = 0x10
GROUPS = [range(0, 12), range(12, 24), range(24, 36), range(36, 41), range(41, 46), range(46, 51), range(51, 56)]
GROTTO = {"black2": 1, "white2": 0}
GNAMES = ["grass", "dark_grass", "special", "surf", "surf_special", "fish", "fish_special"]


def bl(src, dst):
    off = dst - (src + 4)
    assert -0x400000 <= off < 0x400000
    off &= 0x7FFFFF
    return struct.pack("<HH", 0xF000 | (off >> 12), 0xF800 | ((off >> 1) & 0x7FF))


def bl_dest(buf, p, addr):
    h1, h2 = struct.unpack_from("<HH", buf, p)
    assert h1 >> 11 == 0x1E and h2 >> 11 == 0x1F
    off = ((h1 & 0x7FF) << 12) | ((h2 & 0x7FF) << 1)
    return addr + 4 + (off - 0x800000 if off & 0x400000 else off)


def thumb(base, items):
    c = bytearray()
    labels = {}
    pos = 0
    for it in items:
        if isinstance(it, str):
            labels[it] = pos
        else:
            pos += 4 if it[0] == "bl" else 2
    for it in items:
        if isinstance(it, str):
            continue
        if it[0] == "bl":
            c += bl(base + len(c), it[1])
        elif it[0] == "b":
            d = (labels[it[1]] - (len(c) + 4)) >> 1
            assert 0 <= d < 1024
            c += struct.pack("<H", 0xE000 | d)
        elif it[0] == "beq" or it[0] == "bne":
            d = (labels[it[1]] - (len(c) + 4)) >> 1
            assert 0 <= d < 128
            c += struct.pack("<H", (0xD000 if it[0] == "beq" else 0xD100) | d)
        else:
            c += struct.pack("<H", it[0])
    return bytes(c)


def wild_wrapper(g, cave):
    return thumb(cave, [(0xB530,), (0x1C04,), (0x2500,), (0x7953,), (0x2B10,), (0xDB02,), (0x3B10,), (0x7153,), (0x2501,),
                        ("bl", g["create"]), (0x2D00,), (0xD004,), (0x1C20,), (0x2177,), (0x2200 | g["other"],),
                        ("bl", g["setparam"]), (0xBD30,)])


def met_wrapper(g, cave, ext=None):
    if ext is None:
        return thumb(cave, [(0xB5F0,), (0xB082,), (0x1C04,), (0x1C0D,), (0x1C16,), (0x1C1F,), (0x9807,), (0x9000,),
                            (0x1C20,), (0x2177,), (0x2200,), ("bl", g["getparam"]), (0x9001,),
                            (0x1C20,), (0x1C29,), (0x1C32,), (0x1C3B,), ("bl", g["met"]),
                            (0x9A01,), (0x2A00 | g["other"],), ("bne", "done"),
                            (0x1C20,), (0x2177,), ("bl", g["setparam"]), "done", (0xB002,), (0xBDF0,)])
    return thumb(cave, [(0xB5F0,), (0xB082,), (0x1C04,), (0x1C0D,), (0x1C16,), (0x1C1F,), (0x9807,), (0x9000,),
                        (0x1C20,), (0x2177,), (0x2200,), ("bl", g["getparam"]), (0x9001,),
                        (0x1C20,), (0x1C29,), (0x1C32,), (0x1C3B,), ("bl", g["met"]),
                        (0x1C20,), (0x9901,), ("bl", ext), (0xB002,), (0xBDF0,)])


def static_ext(g, cave, species):
    items = [(0xB530,), (0x1C04,), (0x2900 | g["other"],), ("beq", "set"),
             (0x2105,), (0x2200,), ("bl", g["getparam"])]
    for sp in species:
        items += [(0x2100 | (sp >> 2),), (0x0089,), (0x3100 | (sp & 3),), (0x4288,), ("beq", "set")]
    items += [("b", "done"), "set", (0x1C20,), (0x2177,), (0x2200 | g["other"],), ("bl", g["setparam"]),
              "done", (0xBD30,)]
    return thumb(cave, items)


def stub_free(win):
    return not any(win[i + 1] == 0xDF and win[i + 2:i + 4] == b"\x70\x47" for i in range(0, len(win) - 3, 2))


def ext_window(secure, size):
    for off in range(0xD0, 0x800 - size - 16, 4):
        if stub_free(secure[off - 8:off + size + 8]):
            return off
    raise SystemExit("no free window for the static-origin code")


def ov_entry(rom, n):
    o = struct.unpack_from("<I", rom.data, 0x50)[0] + n * 32
    return o, list(struct.unpack_from("<8I", rom.data, o))


def ov_read(rom, n):
    o, e = ov_entry(rom, n)
    s, t = rom.span(e[6])
    raw = bytes(rom.data[s:t])
    if e[7] & 0x01000000:
        raw = blz.decompress(raw)
    assert len(raw) == e[2], (n, len(raw), e[2])
    return bytearray(raw), e[1]


def ov_write(rom, n, raw):
    o, e = ov_entry(rom, n)
    c = blz.compress(bytes(raw)) if e[7] & 0x01000000 else None
    if c is None:
        rom.write_fid(e[6], bytes(raw))
        e[7] &= 0x02000000
    else:
        assert blz.decompress(c) == bytes(raw)
        rom.write_fid(e[6], c)
        e[7] = (e[7] & 0x03000000) | len(c)
    struct.pack_into("<8I", rom.data, o, *e)


def put(raw, base, addr, old, new):
    p = addr - base
    assert bytes(raw[p:p + len(old)]) == old, (hex(addr), bytes(raw[p:p + len(old)]).hex(), old.hex())
    raw[p:p + len(new)] = new


def form_counts(rom):
    pers = narc_unpack(rom.read("a/0/1/6"))
    return [p[0x20] if len(p) > 0x20 else 1 for p in pers]


def slot(f, base, i):
    return list(struct.unpack_from("<HBB", f, base + 8 + 4 * i))


def locations(rom, nfiles):
    z = narc_unpack(rom.read("a/0/1/2"))[0]
    loc = {}
    for i in range(len(z) // 48):
        e = z[i * 48:i * 48 + 48]
        f = struct.unpack_from("<H", e, 0x14)[0] & 0x1FFF
        if f < nfiles:
            loc.setdefault(f, set()).add(e[0x1A])
    return {k: sorted(v) for k, v in loc.items()}


def norm(s, fc):
    sp, fm = s[0] & 0x7FF, s[0] >> 11
    if fm != 0x1F and fm >= fc[sp]:
        fm = 0
    return [sp | (fm << 11), s[1], s[2]]


def merge(other, own, fc):
    placed, unplaced, out = [], [], []
    assert len(other) == len(own)
    for z, (bf, wf) in enumerate(zip(other, own)):
        assert len(bf) == len(wf) and len(wf) % 232 == 0, z
        nf = bytearray(wf)
        for blk in range(0, len(wf), 232):
            for g, rng in enumerate(GROUPS):
                ws = {i: norm(slot(wf, blk, i), fc) for i in rng}
                bs = {i: norm(slot(bf, blk, i), fc) for i in rng}
                if all(ws[i][0] == 0 for i in rng):
                    continue
                wsp = [ws[k][0] for k in rng]
                need = []
                for i in rng:
                    if bs[i][0] and bs[i][0] not in wsp and bs[i][0] not in [n[1][0] for n in need]:
                        need.append((i, bs[i]))
                count = {}
                for i in rng:
                    count[ws[i][0]] = count.get(ws[i][0], 0) + 1
                free = [i for i in rng if bs[i][0] == ws[i][0] and count[ws[i][0]] > 1] + \
                       [i for i in reversed(rng) if bs[i][0] != ws[i][0] and count[ws[i][0]] > 1]
                for i, b in need:
                    sp, fm = b[0] & 0x7FF, b[0] >> 11
                    assert fm < 0x0F
                    rec = {"file": z, "season": blk // 232, "group": GNAMES[g], "other_slot": i,
                           "species": sp, "form": fm, "levels": [b[1], b[2]]}
                    pick = next((j for j in free if count[ws[j][0]] > 1), None)
                    if pick is None:
                        unplaced.append(rec)
                        continue
                    free.remove(pick)
                    count[ws[pick][0]] -= 1
                    struct.pack_into("<HBB", nf, blk + 8 + 4 * pick, sp | ((fm | MARK) << 11), b[1], b[2])
                    rec["own_slot"] = pick
                    rec["replaced"] = ws[pick][0] & 0x7FF
                    placed.append(rec)
        out.append(bytes(nf))
    for z, (wf, nf) in enumerate(zip(own, out)):
        for blk in range(0, len(wf), 232):
            for rng in GROUPS:
                before = {norm(slot(wf, blk, i), fc)[0] for i in rng if slot(wf, blk, i)[0]}
                after = {norm(slot(nf, blk, i), fc)[0] for i in rng if slot(nf, blk, i)[0] and not (slot(nf, blk, i)[0] >> 11) & MARK}
                assert before == after, (z, blk)
    return out, placed, unplaced


def place_swarms(files, loc, fc, swarms):
    placed, unplaced = [], []
    for where, sp, lo, hi in swarms:
        done = False
        for z in sorted(loc):
            if where not in loc[z] or done:
                continue
            f = bytearray(files[z])
            got = []
            for blk in range(0, len(f), 232):
                rng = GROUPS[0]
                ws = {i: slot(f, blk, i) for i in rng}
                if all(ws[i][0] == 0 for i in rng):
                    continue
                count = {}
                for i in rng:
                    if not (ws[i][0] >> 11) & MARK:
                        k = norm(ws[i], fc)[0]
                        count[k] = count.get(k, 0) + 1
                pick = next((i for i in rng if ws[i][0] and not (ws[i][0] >> 11) & MARK
                             and count[norm(ws[i], fc)[0]] > 1), None)
                if pick is None:
                    continue
                got.append({"file": z, "season": blk // 232, "group": "grass", "own_slot": pick, "species": sp,
                            "form": 0, "levels": [lo, hi], "replaced": ws[pick][0] & 0x7FF, "met": loc[z],
                            "from": "swarm"})
                struct.pack_into("<HBB", f, blk + 8 + 4 * pick, sp | (MARK << 11), lo, hi)
            if got:
                files[z] = bytes(f)
                placed += got
                done = True
        if not done:
            unplaced.append({"species": sp, "met": [where], "from": "swarm"})
    return placed, unplaced


def place_grotto(files, mine):
    other = 1 - mine
    placed = []
    out = []
    for h, f in enumerate(files):
        nf = bytearray(f)
        own_sp = {struct.unpack_from("<H", f, mine * 78 + ra * 26 + 2 * k)[0] for ra in range(3) for k in range(4)}
        for ra in range(3):
            ob, mb = other * 78 + ra * 26, mine * 78 + ra * 26
            need = []
            for k in range(4):
                sp = struct.unpack_from("<H", f, ob + 2 * k)[0]
                if sp and sp not in own_sp and sp not in [n[1] for n in need]:
                    need.append((k, sp))
            cur = [struct.unpack_from("<H", nf, mb + 2 * k)[0] for k in range(4)]
            for k, sp in need:
                pick = next((j for j in (3, 2, 1, 0) if cur.count(cur[j]) > 1), None)
                if pick is None:
                    continue
                rec = {"hollow": h, "rarity": ra, "group": pick, "species": sp, "replaced": cur[pick],
                       "levels": [f[ob + 12 + k], f[ob + 8 + k]], "met": [143], "from": "grotto"}
                cur[pick] = sp
                struct.pack_into("<H", nf, mb + 2 * pick, sp)
                for fld in (8, 12, 16, 20):
                    nf[mb + fld + pick] = f[ob + fld + k]
                placed.append(rec)
            assert set(cur) >= {struct.unpack_from("<H", f, mb + 2 * k)[0] for k in range(4)}
        out.append(bytes(nf))
    return out, placed


def build(game, own_clean, other_clean, base, out, report, with_statics=True):
    g = GAMES[game]
    rom = Rom(base)
    assert bytes(rom.data[0x0C:0x10]) == g["code"]
    clean = Rom(own_clean)
    oth = Rom(other_clean)
    assert bytes(clean.data[0x0C:0x10]) == g["code"] and bytes(oth.data[0x0C:0x10]) == GAMES[OTHER[game]]["code"]
    own_enc = narc_unpack(clean.read(g["narc"]))
    assert narc_unpack(rom.read(g["narc"])) == own_enc
    fc = form_counts(rom)
    files, placed, unplaced = merge(narc_unpack(oth.read(g["narc"])), own_enc, fc)
    loc = locations(clean, len(files))
    oloc = locations(oth, len(files))
    for p in placed + unplaced:
        p["met"] = loc.get(p["file"], [])
        assert p["met"] == oloc.get(p["file"], []), p
    sw_placed, sw_unplaced = place_swarms(files, loc, fc, SWARMS[game] if with_statics else [])
    placed += sw_placed
    unplaced += sw_unplaced
    rom.write(g["narc"], narc_pack(files))
    grotto = []
    if with_statics and game in GROTTO:
        assert narc_unpack(rom.read("a/2/7/3")) == narc_unpack(clean.read("a/2/7/3"))
        gfiles, grotto = place_grotto(narc_unpack(clean.read("a/2/7/3")), GROTTO[game])
        rom.write("a/2/7/3", narc_pack(gfiles))
        placed += grotto

    raw, base_addr = ov_read(rom, g["field_ov"])
    cave = g["debug"] + 4
    put(raw, base_addr, g["debug"], DEBUG_FN, bytes.fromhex("7047c046") + DEBUG_FN[4:])
    w = wild_wrapper(g, cave)
    assert cave + len(w) <= g["debug"] + len(DEBUG_FN)
    raw[cave - base_addr:cave - base_addr + len(w)] = w
    put(raw, base_addr, g["callsite"], bl(g["callsite"], g["create"]), bl(g["callsite"], cave))
    kf = g["keepform"] - 0x18
    p = kf - base_addr
    old = bytes(raw[p:p + 0x20])
    rnd = bl_dest(old, 0xC, kf + 0xC)
    want = bytes.fromhex("0006000e0904c90e1f2903d1") + bl(kf + 0xC, rnd) + bytes.fromhex("6071f8bd814201db6671f8bd6171f8bd")
    new = bytes.fromhex("0904c90e1f2903d1") + bl(kf + 0x8, rnd) + bytes.fromhex("6071f8bd814202db0e09764231406171f8bdc046")
    assert len(new) == 0x20
    put(raw, base_addr, kf, want, new)
    ov_write(rom, g["field_ov"], raw)

    a9off, a9entry, a9ram, _ = struct.unpack_from("<IIII", rom.data, 0x20)
    assert a9ram == 0x02004000 and a9entry == 0x02004800
    mcave = a9ram + MCAVE_OFF
    c9 = struct.unpack_from("<I", clean.data, 0x20)[0]
    statics = (STATICS[game] + sorted({p["species"] for p in grotto})) if with_statics else []
    ext = None
    e = b""
    if statics:
        size = len(static_ext(g, a9ram + 0x100, statics))
        eoff = ext_window(bytes(clean.data[c9:c9 + 0x800]), size)
        ext = a9ram + eoff
        e = static_ext(g, ext, statics)
        assert rom.data[a9off + eoff:a9off + eoff + len(e)] == clean.data[c9 + eoff:c9 + eoff + len(e)]
        rom.data[a9off + eoff:a9off + eoff + len(e)] = e
    m = met_wrapper(g, mcave, ext)
    assert MCAVE_OFF + len(m) <= MCAVE_END
    win = bytes(clean.data[c9 + MCAVE_OFF - 2:c9 + MCAVE_END + 4])
    assert not any(win[i + 1] == 0xDF and win[i + 2:i + 4] == b"\x70\x47" for i in range(0, len(win) - 3, 2))
    assert rom.data[a9off + MCAVE_OFF:a9off + MCAVE_END] == clean.data[c9 + MCAVE_OFF:c9 + MCAVE_END]
    assert rom.data[a9off:a9off + 8] == bytes.fromhex("ffdeffe7ffdeffe7")
    rom.data[a9off + MCAVE_OFF:a9off + MCAVE_OFF + len(m)] = m

    for n, site in g["captures"]:
        raw, base_addr = ov_read(rom, n)
        put(raw, base_addr, site, bl(site, g["met"]), bl(site, mcave))
        ov_write(rom, n, raw)

    struct.pack_into("<H", rom.data, 0x15E, crc16(rom.data[:0x15E]))
    rom.save(out)
    sha = hashlib.sha1(rom.data).hexdigest()
    species = sorted({p["species"] for p in placed})
    lost = sorted({p["species"] for p in unplaced} - set(species))
    json.dump({"game": game, "sha1": sha, "size": len(rom.data), "origin": g["other"], "species": species,
               "unplaced_species": lost, "wild_wrapper": {"addr": hex(cave), "bytes": w.hex()},
               "met_wrapper": {"addr": hex(mcave), "bytes": m.hex()},
               "static_origin": {"species": statics, "addr": hex(ext) if ext else None, "bytes": e.hex()}, "placed": placed, "unplaced": unplaced},
              open(report, "w"), indent=1)
    print(game, sha, "placed", len(placed), "species", len(species), "unplaced", len(unplaced), "species never placed", lost)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("game", choices=sorted(GAMES))
    ap.add_argument("own_clean")
    ap.add_argument("other_clean")
    ap.add_argument("base")
    ap.add_argument("out")
    ap.add_argument("report")
    ap.add_argument("--no-statics", action="store_true")
    a = ap.parse_args()
    build(a.game, a.own_clean, a.other_clean, a.base, a.out, a.report, not a.no_statics)


if __name__ == "__main__":
    main()
