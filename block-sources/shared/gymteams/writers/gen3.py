#!/usr/bin/env python3
import argparse
import json
import struct
import sys

CH = {}
for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
    CH[c] = 0xBB + i
for i, c in enumerate("abcdefghijklmnopqrstuvwxyz"):
    CH[c] = 0xD5 + i
CH.update({" ": 0x00, ".": 0xAD, "&": 0x2D, "-": 0xAE})
TSIZE = 40
MSIZE = 16


def enc(s):
    return bytes(CH[c] for c in s if c in CH)


def name_variants(L):
    n = L["name"].split(" (")[0]
    out = {n.upper(), n}
    if "&" in n or " and " in n:
        out |= {n.replace(" and ", " & ").upper(), n.replace(" & ", "&").upper()}
    out.add(n.split()[0].upper())
    return [enc(x) + b"\xff" for x in out if x]


def find_table(rom, leaders):
    votes = {}
    for L in leaders:
        tid = L["trainer_ref"]["value"]
        for nv in name_variants(L):
            p = rom.find(nv)
            while p >= 0:
                base = p - 4 - TSIZE * tid
                if base > 0:
                    votes[base] = votes.get(base, 0) + 1
                p = rom.find(nv, p + 1)
    if not votes:
        raise SystemExit("gTrainers not found")
    base, n = max(votes.items(), key=lambda kv: kv[1])
    if n < 4:
        raise SystemExit("gTrainers: only %d leaders agree" % n)
    return base


def free_space(rom, need):
    end = len(rom)
    while end > 0 and rom[end - 1] == 0xFF:
        end -= 1
    lo = (end + 0x100) & ~0xFF
    p = (len(rom) - need) & ~0xFF
    if p < lo:
        raise SystemExit("no free space for %d bytes" % need)
    return p


def mon_bytes(m, level):
    mv = [x["id"] for x in m["moves"]][:4]
    mv += [0] * (4 - len(mv))
    item = m["item"]["id"] if m.get("item") else 0
    return struct.pack("<HBBHH4H", 255, level, 0, m["species"]["id"], item, *mv)


def parties(doc, tier):
    for L in doc["leaders"]:
        if tier is None:
            yield L, L["team"]
        else:
            t = L["teams"][min(tier, len(L["teams"])) - 1]
            yield L, t["party"]


def extra_ids(game, L):
    if L["key"] == "champion" and game in ("firered", "leafgreen"):
        v = L["trainer_ref"]["value"]
        return [v, v + 1, v + 2]
    return [L["trainer_ref"]["value"]]


def write(rom, doc, level, tier=None):
    rom = bytearray(rom)
    base = find_table(rom, doc["leaders"])
    blobs = []
    for L, party in parties(doc, tier):
        blob = b"".join(mon_bytes(m, level) for m in party if not m.get("disguise"))
        blobs.append((L, party, blob))
    need = sum(len(b) for _, _, b in blobs)
    p = free_space(rom, need + 16)
    plan = []
    for L, party, blob in blobs:
        rom[p:p + len(blob)] = blob
        for tid in extra_ids(doc["game"], L):
            o = base + TSIZE * tid
            rom[o] = 3
            rom[o + 32] = len(blob) // MSIZE
            struct.pack_into("<I", rom, o + 36, 0x08000000 + p)
            plan.append((L["key"], tid, p, len(blob) // MSIZE))
        p += len(blob)
    return bytes(rom), base, plan


def read_party(rom, base, tid):
    o = base + TSIZE * tid
    flags, size, ptr = rom[o], rom[o + 32], struct.unpack_from("<I", rom, o + 36)[0] - 0x08000000
    step = {0: 8, 1: 16, 2: 8, 3: 16}[flags]
    out = []
    for i in range(size):
        q = ptr + step * i
        iv, lvl, sp = struct.unpack_from("<HBxH", rom, q)
        item, mv = 0, []
        if flags == 3:
            item = struct.unpack_from("<H", rom, q + 6)[0]
            mv = list(struct.unpack_from("<4H", rom, q + 8))
        out.append({"iv": iv, "level": lvl, "species": sp, "item": item, "moves": mv})
    return out


def verify(rom, doc, level, tier=None):
    base = find_table(rom, doc["leaders"])
    bad = 0
    for L, party in parties(doc, tier):
        want = [m for m in party if not m.get("disguise")]
        for tid in extra_ids(doc["game"], L):
            got = read_party(rom, base, tid)
            ok = len(got) == len(want) and all(
                g["species"] == m["species"]["id"] and g["level"] == level and g["iv"] == 255 and
                g["item"] == (m["item"]["id"] if m.get("item") else 0) and
                g["moves"][:len(m["moves"])] == [x["id"] for x in m["moves"]][:4] for g, m in zip(got, want))
            bad += not ok
            print("%-12s trainer %4d %s %s" % (L["key"], tid, "OK " if ok else "BAD", [g["species"] for g in got]))
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("teams")
    ap.add_argument("--out")
    ap.add_argument("--level", type=int, default=255)
    ap.add_argument("--tier", type=int)
    ap.add_argument("--verify-only", action="store_true")
    a = ap.parse_args()
    doc = json.load(open(a.teams))
    rom = open(a.rom, "rb").read()
    if not a.verify_only:
        rom, base, plan = write(rom, doc, a.level, a.tier)
        print("gTrainers at 0x%X" % base)
        for row in plan:
            print("wrote %s trainer %d party at 0x%X size %d" % row)
        open(a.out, "wb").write(rom)
    sys.exit(1 if verify(rom, doc, a.level, a.tier) else 0)


if __name__ == "__main__":
    main()
