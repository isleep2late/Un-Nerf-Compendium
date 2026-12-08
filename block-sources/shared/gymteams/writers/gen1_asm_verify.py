#!/usr/bin/env python3
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen1_asm import rows, PARTY, HERE
import json


def sym(path, name):
    for line in open(path):
        m = re.match(r"([0-9a-f]{2}):([0-9a-f]{4}) (\S+)$", line.strip())
        if m and m.group(3) == name:
            return int(m.group(1), 16), int(m.group(2), 16)
    raise SystemExit("no symbol " + name)


def main():
    rom = open(sys.argv[1], "rb").read()
    symf, game = sys.argv[2], sys.argv[3]
    bank, addr = sym(symf, "UncGymTeams")
    off = lambda a: bank * 0x4000 + a - 0x4000
    d = json.load(open(os.path.join(HERE, "data", game, "gym.json")))
    p = off(addr)
    table = []
    while rom[p]:
        table.append((rom[p], rom[p + 1], rom[p + 2] | rom[p + 3] << 8))
        p += 4
    bad = 0
    for L, (opp, party, ptr) in zip(d["leaders"], table):
        want = rows(L["team"])
        q = off(ptr)
        got = [list(rom[q + 8 * i:q + 8 * i + 8]) for i in range(6)]
        ok = got == [b for b, _ in want] and party == PARTY.get(L["key"], 1)
        bad += not ok
        print("%-10s opp $%02x party %d %s %s" % (L["key"], opp, party, "OK " if ok else "BAD", [n for _, n in want]))
    if len(table) != len(d["leaders"]):
        bad += 1
        print("table has %d rows, json %d" % (len(table), len(d["leaders"])))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
