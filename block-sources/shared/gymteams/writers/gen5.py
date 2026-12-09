#!/usr/bin/env python3
import argparse
import json
import os
import struct
import sys

BUILDERS = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen5/bcaps"
TRD = {"bw1": ("a/0/9/2", "a/0/9/3"), "bw2": ("a/0/9/1", "a/0/9/2")}
NAMES = {"bw1": 190, "bw2": 382}
CODES = {"IRB": "bw1", "IRA": "bw1", "IRE": "bw2", "IRD": "bw2"}
G5 = None


def text_decode(blob):
    n = struct.unpack_from("<H", blob, 2)[0]
    base = struct.unpack_from("<I", blob, 0xC)[0]
    out = []
    for i in range(n):
        off, cnt, _ = struct.unpack_from("<IHH", blob, base + 4 + 8 * i)
        key = (0x7C89 + i * 0x2983) & 0xFFFF
        cs = []
        for j in range(cnt):
            cs.append(struct.unpack_from("<H", blob, base + off + 2 * j)[0] ^ key)
            key = ((key << 3) | (key >> 13)) & 0xFFFF
        out.append(plain(cs))
    return out


def plain(cs):
    if cs and cs[0] == 0xF100:
        bits = nb = 0
        o = []
        for w in cs[1:]:
            bits |= w << nb
            nb += 16
            while nb >= 9:
                c = bits & 0x1FF
                bits >>= 9
                nb -= 9
                if c == 0x1FF:
                    return "".join(chr(x) for x in o)
                o.append(c)
        return "".join(chr(x) for x in o)
    return "".join(chr(c) for c in cs if c != 0xFFFF)


def scripted(S, tid):
    pat = struct.pack("<HH", 0x85, tid)
    return any(pat in m for m in S)


def leader_ids(rom, fam, L, names, T, S):
    nm = L["name"].split(" (")[0]
    cand = [i for i, x in enumerate(names) if x == nm and i < len(T)]
    first = [i for i in cand if scripted(S, i)]
    if not first:
        raise SystemExit("no battle script for %s" % nm)
    cls = T[first[0]][1]
    return [i for i in cand if T[i][1] == cls and scripted(S, i)]


def mon_bytes(m, level):
    slot = (m.get("ability_natural") or {}).get("slot", 0)
    mv = [x["id"] for x in m["moves"]][:4]
    mv += [0] * (4 - len(mv))
    return struct.pack("<BBBBHHH4H", 255, (min(slot, 2) + 1) << 4, level, 0, m["species"]["id"],
                       m["species"].get("form", 0), m["item"]["id"] if m.get("item") else 0, *mv)


def load(romb):
    rom = G5.Rom(bytearray(romb))
    fam = CODES[bytes(rom.d[0xC:0xF]).decode()]
    T, tf, tv = G5.narc_parse(rom.file(TRD[fam][0]))
    P, pf, pv = G5.narc_parse(rom.file(TRD[fam][1]))
    X, _, _ = G5.narc_parse(rom.file("a/0/0/2"))
    S, _, _ = G5.narc_parse(rom.file(G5_SCRIPTS[fam]))
    names = text_decode(X[NAMES[fam]])
    return rom, fam, [bytearray(t) for t in T], (tf, tv), [bytes(p) for p in P], (pf, pv), names, S


G5_SCRIPTS = {"bw1": "a/0/5/7", "bw2": "a/0/5/6"}


def write(romb, doc, level):
    rom, fam, T, tmeta, P, pmeta, names, S = load(romb)
    plan = []
    for L in doc["leaders"]:
        for tid in leader_ids(rom, fam, L, names, T, S):
            T[tid][0] = 3
            T[tid][3] = len(L["team"])
            P[tid] = b"".join(mon_bytes(m, level) for m in L["team"])
            plan.append((L["key"], tid))
    rom.replace_file(TRD[fam][0], G5.narc_build([bytes(t) for t in T], *tmeta))
    rom.replace_file(TRD[fam][1], G5.narc_build(P, *pmeta))
    return bytes(rom.d), plan


def verify(romb, doc, level):
    rom, fam, T, _, P, _, names, S = load(romb)
    bad = 0
    for L in doc["leaders"]:
        for tid in leader_ids(rom, fam, L, names, T, S):
            want = b"".join(mon_bytes(m, level) for m in L["team"])
            ok = T[tid][0] == 3 and T[tid][3] == len(L["team"]) and P[tid] == want
            got = [struct.unpack_from("<H", P[tid], 18 * i + 4)[0] for i in range(len(P[tid]) // 18)]
            bad += not ok
            print("%-10s trainer %4d %s %s" % (L["key"], tid, "OK " if ok else "BAD", got))
    return bad


def main():
    global G5
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("teams")
    ap.add_argument("--out")
    ap.add_argument("--level", type=int, default=255)
    ap.add_argument("--builders", default=BUILDERS)
    ap.add_argument("--verify-only", action="store_true")
    a = ap.parse_args()
    sys.path.insert(0, a.builders)
    import gen5_postgame
    G5 = gen5_postgame
    doc = json.load(open(a.teams))
    rom = open(a.rom, "rb").read()
    if not a.verify_only:
        rom, plan = write(rom, doc, a.level)
        for row in plan:
            print("wrote %s trainer %d" % row)
        open(a.out, "wb").write(rom)
    sys.exit(1 if verify(rom, doc, a.level) else 0)


if __name__ == "__main__":
    main()
