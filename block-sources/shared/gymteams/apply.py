#!/usr/bin/env python3
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WRITER = {}
for g in ("red", "blue", "yellow", "aka", "midori", "ao", "pikachujp"):
    WRITER[g] = "gen1"
for g in ("gold", "silver", "crystal"):
    WRITER[g] = "gen2"
for g in ("ruby", "sapphire", "emerald", "firered", "leafgreen"):
    WRITER[g] = "gen3"
for g in ("diamond", "pearl", "platinum", "heartgold", "soulsilver"):
    WRITER[g] = "gen4"
for g in ("black", "white", "black2", "white2"):
    WRITER[g] = "gen5"


def main():
    if len(sys.argv) < 4 or sys.argv[1] not in WRITER:
        raise SystemExit("usage: apply.py <%s> <built default ROM> <out ROM> [writer options]" % "|".join(WRITER))
    game, rom, out = sys.argv[1:4]
    w = os.path.join(HERE, "writers", WRITER[game] + ".py")
    teams = os.path.join(HERE, "data", game, "gym.json")
    sys.exit(subprocess.call([sys.executable, w, rom, teams, "--out", out] + sys.argv[4:]))


if __name__ == "__main__":
    main()
