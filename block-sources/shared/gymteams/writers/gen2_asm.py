#!/usr/bin/env python3
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def rows(team):
    out = []
    for m in team:
        sp = m["disguise"]["base"]["id"] if m.get("disguise") else m["species"]["id"]
        it = m["item"]["id"] if m.get("item") else 0
        mv = ([x["id"] for x in m["moves"]] + [0] * 4)[:4]
        b = [sp, it] + mv
        assert all(0 <= x <= 255 for x in b) and 0 < sp < 252
        out.append((b, m["species"]["name"]))
    return out


def block(game):
    d = json.load(open(os.path.join(HERE, "data", game, "gym.json")))
    lines = ["UNCGymTeams:"]
    for L in d["leaders"]:
        lines.append("\tdb %s, 1" % L["trainer_ref"]["constant"])
        lines.append("\tdw UNCGymTeams_%s" % L["key"])
    lines.append("\tdb 0")
    for L in d["leaders"]:
        assert len(L["team"]) == 6
        lines.append("UNCGymTeams_%s:" % L["key"])
        for b, nm in rows(L["team"]):
            lines.append("\tdb " + ", ".join("$%02x" % x for x in b) + " ; " + nm)
    return lines


def main():
    out = sys.argv[1]
    pairs = [a.split("=") for a in sys.argv[2:]]
    lines = []
    if len(pairs) == 1:
        lines += block(pairs[0][1])
    else:
        for i, (define, game) in enumerate(pairs):
            lines.append(("IF" if i == 0 else "ELIF") + " DEF(%s)" % define)
            lines += block(game)
        lines.append("ENDC")
    open(out, "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
