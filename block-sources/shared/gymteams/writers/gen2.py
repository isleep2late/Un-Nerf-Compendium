#!/usr/bin/env python3
import argparse
import json
import sys

STEP = {0: 2, 1: 6, 2: 3, 3: 7}


def enc(s):
    out = bytearray()
    for c in s.upper():
        if "A" <= c <= "Z":
            out.append(0x80 + ord(c) - 65)
        elif c == ".":
            out.append(0xE8)
        elif c == " ":
            out.append(0x7F)
    return bytes(out)


def find_table(rom, leaders):
    for L in leaders:
        key = enc(L["name"].split(" (")[0]) + b"\x50"
        p = rom.find(key)
        while p >= 0:
            bank = p // 0x4000
            ptr = (p % 0x4000 + 0x4000).to_bytes(2, "little")
            q = rom.find(ptr, bank * 0x4000, bank * 0x4000 + 0x4000)
            while q >= 0:
                tbl = q - 2 * (L["trainer_ref"]["value"] - 1)
                if check_table(rom, tbl, bank, leaders) >= 4:
                    return tbl, bank
                q = rom.find(ptr, q + 1, bank * 0x4000 + 0x4000)
            p = rom.find(key, p + 1)
    raise SystemExit("TrainerGroups not found")


def group_ptrs(rom, tbl, bank):
    out = []
    for i in range(80):
        v = rom[tbl + 2 * i] | rom[tbl + 2 * i + 1] << 8
        if not 0x4000 <= v < 0x8000:
            break
        out.append(bank * 0x4000 + v - 0x4000)
    return out


def check_table(rom, tbl, bank, leaders):
    if tbl < bank * 0x4000:
        return 0
    ptrs = group_ptrs(rom, tbl, bank)
    n = 0
    for L in leaders:
        c = L["trainer_ref"]["value"]
        if c - 1 < len(ptrs) and rom.startswith(enc(L["name"].split(" (")[0]) + b"\x50", ptrs[c - 1]):
            n += 1
    return n


def parse_party(rom, p):
    s = p
    while rom[p] != 0x50:
        p += 1
    name = rom[s:p + 1]
    p += 1
    kind = rom[p]
    p += 1
    mons = []
    while rom[p] != 0xFF:
        mons.append(rom[p:p + STEP[kind]])
        p += STEP[kind]
    return {"name": bytes(name), "kind": kind, "mons": mons, "end": p + 1}


def group_parties(rom, start, stop):
    out, p = [], start
    while p < stop:
        pp = parse_party(rom, p)
        out.append(pp)
        p = pp["end"]
        if len(out) > 64:
            break
    return out


def bank_free(rom, bank):
    lo, hi = bank * 0x4000, bank * 0x4000 + 0x4000
    e = hi
    while e > lo and rom[e - 1] in (0, 0xFF):
        e -= 1
    return e + 16, hi


def party_bytes(name, team, level):
    b = bytearray(name) + bytes([3])
    for m in team:
        if m.get("disguise"):
            continue
        mv = [x["id"] for x in m["moves"]][:4]
        mv += [0] * (4 - len(mv))
        b += bytes([level, m["species"]["id"], m["item"]["id"] if m.get("item") else 0] + mv)
    return bytes(b + b"\xff")


def write(rom, doc, level):
    rom = bytearray(rom)
    tbl, bank = find_table(rom, doc["leaders"])
    ptrs = group_ptrs(rom, tbl, bank)
    lo, hi = bank_free(rom, bank)
    plan = []
    for L in doc["leaders"]:
        c = L["trainer_ref"]["value"]
        start = ptrs[c - 1]
        later = [x for x in ptrs if x > start]
        stop = min(later) if later else start + 1
        old = group_parties(rom, start, stop)
        blob = party_bytes(old[0]["name"], L["team"], level)
        rest = bytes(rom[old[0]["end"]:old[-1]["end"]])
        new = blob + rest
        if lo + len(new) > hi:
            raise SystemExit("bank %02X full at %s" % (bank, L["key"]))
        rom[lo:lo + len(new)] = new
        v = lo % 0x4000 + 0x4000
        rom[tbl + 2 * (c - 1)] = v & 0xFF
        rom[tbl + 2 * (c - 1) + 1] = v >> 8
        plan.append((L["key"], c, lo, len(new)))
        lo += len(new)
    return bytes(rom), tbl, plan, hi - lo


def verify(rom, doc, level):
    tbl, bank = find_table(rom, doc["leaders"])
    ptrs = group_ptrs(rom, tbl, bank)
    bad = 0
    for L in doc["leaders"]:
        pp = parse_party(rom, ptrs[L["trainer_ref"]["value"] - 1])
        want = [m for m in L["team"] if not m.get("disguise")]
        ok = pp["kind"] == 3 and len(pp["mons"]) == len(want) and all(
            g[0] == level and g[1] == m["species"]["id"] and g[2] == (m["item"]["id"] if m.get("item") else 0)
            and list(g[3:3 + len(m["moves"])]) == [x["id"] for x in m["moves"]][:4] for g, m in zip(pp["mons"], want))
        bad += not ok
        print("%-12s class %2d %s %s" % (L["key"], L["trainer_ref"]["value"], "OK " if ok else "BAD",
                                         [g[1] for g in pp["mons"]]))
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("teams")
    ap.add_argument("--out")
    ap.add_argument("--level", type=int, default=254)
    ap.add_argument("--verify-only", action="store_true")
    a = ap.parse_args()
    if not 1 <= a.level <= 254:
        raise SystemExit("Gen 2 party lists end at byte 0xFF: level must be 1-254")
    doc = json.load(open(a.teams))
    rom = open(a.rom, "rb").read()
    if not a.verify_only:
        rom, tbl, plan, left = write(rom, doc, a.level)
        print("TrainerGroups at 0x%X, bank space left %d" % (tbl, left))
        for row in plan:
            print("wrote %s class %d group at 0x%X size %d" % row)
        open(a.out, "wb").write(rom)
    sys.exit(1 if verify(rom, doc, a.level) else 0)


if __name__ == "__main__":
    main()
