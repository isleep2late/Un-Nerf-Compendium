#!/usr/bin/env python3
import argparse
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
G4LIB = os.path.join(HERE, "..", "..", "..", "nds-gen4-5", "builders", "postgame", "blocks7-gen4", "tools")

DPPT_LEADERS = dict(roark=246, gardenia=315, maylene=317, crasher_wake=316, fantina=318, byron=250, candice=319,
                    volkner=320, aaron=261, bertha=262, flint=263, lucian=264, champion=267)
GAMES = {
    "ADAE": ("dp", "poketool/trainer/trdata.narc", "poketool/trainer/trpoke.narc", DPPT_LEADERS),
    "APAE": ("dp", "poketool/trainer/trdata.narc", "poketool/trainer/trpoke.narc", DPPT_LEADERS),
    "CPUE": ("pt", "poketool/trainer/trdata.narc", "poketool/trainer/trpoke.narc", DPPT_LEADERS),
    "IPKE": ("hg", "a/0/5/5", "a/0/5/6", None),
    "IPGE": ("hg", "a/0/5/5", "a/0/5/6", None),
}
HG_LEADERS = dict(falkner=20, bugsy=21, whitney=30, morty=31, pryce=32, jasmine=33, chuck=34, clair=35,
                  will=245, koga=247, bruno=418, karen=246, champion=244, lt_surge=255, sabrina=258,
                  misty=254, erika=256, janine=257, brock=253, blaine=259, blue=261, red=260)
G = None


def u32(b, o):
    return struct.unpack_from("<I", b, o)[0]


def mon_bytes(fmt, m, level):
    sp = m["species"]["id"] | (m["species"].get("form", 0) << 10)
    item = m["item"]["id"] if m.get("item") else 0
    mv = [x["id"] for x in m["moves"]][:4]
    mv += [0] * (4 - len(mv))
    if fmt == "dp":
        return struct.pack("<HHHH4H", 255, level, sp, item, *mv)
    if fmt == "pt":
        return struct.pack("<HHHH4HH", 255, level, sp, item, *mv, 0)
    slot = (m.get("ability_natural") or {}).get("slot", 0)
    return struct.pack("<BBHHH4HH", 255, (min(slot, 1) + 1) << 4, level, sp, item, *mv, 0)


def game(d):
    code = bytes(d[0xC:0x10]).decode("ascii", "replace")
    if code not in GAMES:
        raise SystemExit("game code %r is not D/P/Pt/HG/SS (USA)" % code)
    fmt, trd, trp, leaders = GAMES[code]
    return fmt, G.fnt_id(d, trd), G.fnt_id(d, trp), leaders or HG_LEADERS


def rom_end(d):
    ends = [G.used_end(d), u32(d, 0x80)]
    for o, s in ((0x20, 0x2C), (0x30, 0x3C), (0x40, 0x44), (0x48, 0x4C), (0x50, 0x54), (0x58, 0x5C)):
        if u32(d, o):
            ends.append(u32(d, o) + u32(d, s))
    if u32(d, 0x68):
        ends.append(u32(d, 0x68) + 0xA00)
    return (max(ends) + 0x1FF) & ~0x1FF


def put(d, fid, blob):
    s, e = G.file_range(d, fid)
    if len(blob) <= e - s:
        d[s:e] = blob + b"\xff" * (e - s - len(blob))
        struct.pack_into("<II", d, u32(d, 0x48) + 8 * fid, s, s + len(blob))
        return
    at = rom_end(d)
    if at + len(blob) > len(d):
        d.extend(b"\xff" * (at + len(blob) - len(d)))
    G.move_file(d, fid, blob, at)
    if at + len(blob) > u32(d, 0x80):
        struct.pack_into("<I", d, 0x80, at + len(blob))


def write(d, doc, level):
    fmt, ftd, ftp, leaders = game(d)
    trd = G.Narc(G.read_file(d, ftd))
    trp = G.Narc(G.read_file(d, ftp))
    plan = []
    for L in doc["leaders"]:
        tid = leaders.get(L["key"])
        if tid is None:
            raise SystemExit("no trainer id for %s" % L["key"])
        td = bytearray(trd.files[tid])
        td[0] = 3
        td[3] = len(L["team"])
        trd.files[tid] = bytes(td)
        trp.files[tid] = b"".join(mon_bytes(fmt, m, level) for m in L["team"])
        plan.append((L["key"], tid))
    put(d, ftd, trd.build())
    put(d, ftp, trp.build())
    G.fix_header_crc(d)
    return plan


def verify(d, doc, level):
    fmt, ftd, ftp, leaders = game(d)
    trd = G.Narc(G.read_file(d, ftd))
    trp = G.Narc(G.read_file(d, ftp))
    size = 16 if fmt == "dp" else 18
    bad = 0
    for L in doc["leaders"]:
        tid = leaders[L["key"]]
        want = b"".join(mon_bytes(fmt, m, level) for m in L["team"])
        td, tp = trd.files[tid], trp.files[tid]
        ok = td[0] == 3 and td[3] == len(L["team"]) and tp == want
        got = [struct.unpack_from("<H", tp, size * i + 4)[0] & 0x3FF for i in range(len(tp) // size)]
        bad += not ok
        print("%-12s trainer %4d %s %s" % (L["key"], tid, "OK " if ok else "BAD", got))
    return bad


def main():
    global G
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("teams")
    ap.add_argument("--out")
    ap.add_argument("--level", type=int, default=255)
    ap.add_argument("--g4lib", default=G4LIB)
    ap.add_argument("--verify-only", action="store_true")
    a = ap.parse_args()
    sys.path.insert(0, a.g4lib)
    import g4lib
    G = g4lib
    doc = json.load(open(a.teams))
    d = bytearray(open(a.rom, "rb").read())
    if not a.verify_only:
        for row in write(d, doc, a.level):
            print("wrote %s trainer %d" % row)
        open(a.out, "wb").write(d)
    sys.exit(1 if verify(d, doc, a.level) else 0)


if __name__ == "__main__":
    main()
