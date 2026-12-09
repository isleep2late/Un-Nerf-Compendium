#!/usr/bin/env python3
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PSYCHIC = 0x18
PARTY = {"giovanni": 3, "champion": 0}


def rows(team):
    out = []
    for m in team:
        if m.get("disguise"):
            sp = m["disguise"]["base"]["id"]
            ty = [PSYCHIC, PSYCHIC]
        else:
            sp = m["species"]["id"]
            ty = [t["id"] for t in m["types"]]
            ty = (ty * 2)[:2]
        mv = ([x["id"] for x in m["moves"]] + [0] * 4)[:4]
        b = [sp] + ty + mv + [0]
        assert all(0 <= x <= 255 for x in b)
        out.append((b, m["species"]["name"]))
    return out


def block(game, label):
    d = json.load(open(os.path.join(HERE, "data", game, "gym.json")))
    lines = ["%s:" % label]
    for L in d["leaders"]:
        lines.append("\tdb OPP_%s, %d" % (L["trainer_ref"]["constant"], PARTY.get(L["key"], 1)))
        lines.append("\tdw %s_%s" % (label, L["key"]))
    lines.append("\tdb 0")
    for L in d["leaders"]:
        assert len(L["team"]) == 6
        lines.append("%s_%s:" % (label, L["key"]))
        for b, nm in rows(L["team"]):
            lines.append("\tdb " + ", ".join("$%02x" % x for x in b) + " ; " + nm)
    return lines


def main():
    out = sys.argv[1]
    pairs = [a.split("=") for a in sys.argv[2:]]
    lines = []
    if len(pairs) == 1:
        lines += block(pairs[0][1], "UncGymTeams")
    else:
        for i, (define, game) in enumerate(pairs):
            lines.append(("IF" if i == 0 else "ELIF") + " DEF(%s)" % define)
            lines += block(game, "UncGymTeams")
        lines.append("ENDC")
    open(out, "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
