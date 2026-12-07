import sys

MEW = [
    ("0012", "MARIO", True),
    ("0015", "NAL", False),
    ("0017", "YOSHIRA", False),
    ("0018", "YOSHIBA", False),
    ("0019", "EUROPE", False),
    ("0020", "AUSTRIA", False),
    ("0022", "LINKE", False),
    ("0023", "LUIGIC", False),
    ("0024", "UK", False),
    ("0025", "YOSHIBB", False),
    ("0027", "EUROPE", True),
    ("0029", "EUROPE", False),
    ("0030", "FINLAND", False),
]
PP = {"POUND": 35, "TACKLE": 35, "GROWL": 40, "SCRATCH": 35, "TAIL_WHIP": 30, "COMET_PUNCH": 15,
      "AGILITY": 30, "DOUBLE_KICK": 30, "MEDITATE": 40, "HARDEN": 30, "WATER_GUN": 25,
      "WITHDRAW": 40, "AMNESIA": 20}
STADIUM = [
    ("0035", "BULBASAUR", 5, ["TACKLE", "GROWL"]),
    ("0036", "CHARMANDER", 5, ["SCRATCH", "GROWL"]),
    ("0037", "EEVEE", 25, ["TACKLE", "TAIL_WHIP"]),
    ("0038", "HITMONCHAN", 20, ["COMET_PUNCH", "AGILITY"]),
    ("0039", "HITMONLEE", 20, ["DOUBLE_KICK", "MEDITATE"]),
    ("0040", "KABUTO", 20, ["SCRATCH", "HARDEN"]),
    ("0043", "OMANYTE", 20, ["WATER_GUN", "WITHDRAW"]),
    ("0045", "PSYDUCK", 15, ["SCRATCH", "AMNESIA"]),
    ("0046", "SQUIRTLE", 5, ["TACKLE", "TAIL_WHIP"]),
]


def row(species, level, rand, tid, moves, ot, dvs, catch):
    m = moves + ["NO_MOVE"] * (4 - len(moves))
    p = [str(PP.get(x, 0)) for x in m]
    dvr = 1 if dvs is None else 0
    dv = dvs or 0
    return ["\tdb %s, %d, %d, HIGH(%d), LOW(%d)" % (species, level, rand, tid, tid),
            "\tdb %d, HIGH($%04x), LOW($%04x), %d" % (dvr, dv, dv, catch),
            "\tdb " + ", ".join(m),
            "\tdb " + ", ".join(p),
            "\tdw %s" % ot]


def main(yellow):
    out = ["UncEvTable:"]
    ots = []
    n = 0
    for key, ot, rb_only in MEW:
        sp = "0" if (yellow and rb_only) else "MEW"
        out += row(sp, 5, 1, 0, ["POUND"], "UncEvOT%d" % n, 0xA1C5, 0)
        ots.append(ot)
        n += 1
    for key, sp, lv, mv in STADIUM:
        out += row(sp, lv, 0, 2000, mv, "UncEvOT%d" % n, None, 168)
        ots.append("STADIUM")
        n += 1
    out.append("UncEvTableEnd:")
    out.append("DEF UNC_EV_COUNT EQU %d" % n)
    out.append("")
    for i, ot in enumerate(ots):
        pad = 11 - len(ot) - 1
        out.append("UncEvOT%d:" % i)
        out.append("\tdb \"%s@\"" % ot + (", " + ", ".join(["\"@\""] * pad) if pad else ""))
    print("\n".join(out))


main(len(sys.argv) > 1 and sys.argv[1] == "yellow")
