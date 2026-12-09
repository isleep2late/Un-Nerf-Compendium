#!/usr/bin/env python3
import argparse
import json
import sys

NCLASS = 47
GYM_PARTY = {"giovanni": 3}


def u16(r, o):
    return r[o] | r[o + 1] << 8


def find_table(rom):
    hits = []
    for bank in range(1, len(rom) // 0x4000):
        lo = bank * 0x4000
        for t in range(lo, lo + 0x4000 - 2 * NCLASS):
            first = u16(rom, t)
            if first != (t + 2 * NCLASS) % 0x4000 + 0x4000:
                continue
            ptrs = [u16(rom, t + 2 * i) for i in range(NCLASS)]
            up = sum(ptrs[i] <= ptrs[i + 1] for i in range(NCLASS - 1))
            if all(0x4000 <= p < 0x8000 for p in ptrs) and up >= NCLASS - 1 - 16:
                hits.append((up, t, bank))
    hits.sort(reverse=True)
    if len(hits) > 1 and hits[0][0] == hits[1][0]:
        raise SystemExit("TrainerDataPointers: %d equal candidates" % len(hits))
    if not hits:
        raise SystemExit("TrainerDataPointers not found")
    return hits[0][1], hits[0][2]


def class_start(rom, tbl, bank, c):
    return bank * 0x4000 + u16(rom, tbl + 2 * (c - 1)) - 0x4000


def parse_party(rom, p):
    s = p
    if rom[p] == 0xFF:
        p += 1
        mons = []
        while rom[p]:
            mons.append((rom[p], rom[p + 1]))
            p += 2
    else:
        lvl = rom[p]
        p += 1
        mons = []
        while rom[p]:
            mons.append((lvl, rom[p]))
            p += 1
    return mons, s, p + 1


def class_parties(rom, tbl, bank, c, count):
    p = class_start(rom, tbl, bank, c)
    out = []
    for _ in range(count):
        mons, s, e = parse_party(rom, p)
        out.append((mons, bytes(rom[s:e])))
        p = e
    return out


def bank_free(rom, bank):
    lo, hi = bank * 0x4000, bank * 0x4000 + 0x4000
    e = hi
    while e > lo and rom[e - 1] in (0, 0xFF):
        e -= 1
    return e + 16, hi


def real_id(m):
    return m["disguise"]["base"]["id"] if m.get("disguise") else m["species"]["id"]


def team_bytes(team, level):
    b = bytearray([0xFF])
    for m in team:
        b += bytes([level, real_id(m)])
    return bytes(b + b"\x00")


def targets(L):
    if L["key"] == "champion":
        return 3, [1, 2, 3]
    n = GYM_PARTY.get(L["key"], 1)
    return n, [n]


def write(rom, doc, level):
    rom = bytearray(rom)
    tbl, bank = find_table(rom)
    lo, hi = bank_free(rom, bank)
    plan = []
    for L in doc["leaders"]:
        c = L["trainer_ref"]["value"]
        count, idx = targets(L)
        old = class_parties(rom, tbl, bank, c, count)
        new = b"".join(team_bytes(L["team"], level) if i + 1 in idx else raw for i, (_, raw) in enumerate(old))
        if lo + len(new) > hi:
            raise SystemExit("bank %02X full at %s" % (bank, L["key"]))
        rom[lo:lo + len(new)] = new
        v = lo % 0x4000 + 0x4000
        if c < NCLASS and u16(rom, tbl + 2 * c) == u16(rom, tbl + 2 * (c - 1)):
            raise SystemExit("class %d shares its start with the next class" % c)
        rom[tbl + 2 * (c - 1)] = v & 0xFF
        rom[tbl + 2 * (c - 1) + 1] = v >> 8
        plan.append((L["key"], c, lo, len(new)))
        lo += len(new)
    return bytes(rom), tbl, plan, hi - lo


def verify(rom, doc, level):
    tbl, bank = find_table(rom)
    bad = 0
    for L in doc["leaders"]:
        count, idx = targets(L)
        parties = class_parties(rom, tbl, bank, L["trainer_ref"]["value"], count)
        want = [(level, real_id(m)) for m in L["team"]]
        ok = all(parties[i - 1][0] == want for i in idx)
        bad += not ok
        print("%-10s class %2d parties %s %s %s" % (L["key"], L["trainer_ref"]["value"], idx, "OK " if ok else "BAD",
                                                  [s for _, s in parties[idx[0] - 1][0]]))
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("teams")
    ap.add_argument("--out")
    ap.add_argument("--level", type=int, default=255)
    ap.add_argument("--verify-only", action="store_true")
    a = ap.parse_args()
    doc = json.load(open(a.teams))
    rom = open(a.rom, "rb").read()
    if not a.verify_only:
        rom, tbl, plan, left = write(rom, doc, a.level)
        print("TrainerDataPointers at 0x%X, bank space left %d" % (tbl, left))
        for row in plan:
            print("wrote %s class %d at 0x%X size %d" % row)
        open(a.out, "wb").write(rom)
    sys.exit(1 if verify(rom, doc, a.level) else 0)


if __name__ == "__main__":
    main()
