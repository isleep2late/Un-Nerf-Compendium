#!/usr/bin/env python3
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gen67_defs as D

DIS = {
    "xy": ["romfs-q5/dis/X", "romfs-q5/dis/X-g"],
    "oras": ["romfs-q5/dis/OR", "romfs-q5/dis/OR-g"],
    "sm": ["romfs-q5/dis/S", "romfs-q5/dis/S-g", "romfs-q5/dis/S84-g"],
    "usum": ["romfs-q6/dis/US", "romfs-q6/dis/US-g", "romfs-q6/dis/US12-g"],
}
PUSH = re.compile(r"^[0-9A-F]+: PUSH(?:\.P)?\.C\s+(-?\d+)$")
SYS = re.compile(r"^[0-9A-F]+: SYSREQ\.N\s+\d+ (\d+)\s+; (\S+)")
FLAGNAT = ("FlagGet", "FlagSet", "FlagReset")
WORKNAT = ("WorkGet", "WorkSet")


def scan(fam):
    flags = {}
    works = {}
    consts = set()
    for d in DIS[fam]:
        for p in sorted(glob.glob(os.path.join(WORK, d, "*.txt"))):
            prev = []
            name = os.path.relpath(p, WORK)
            for line in open(p):
                line = line.rstrip("\n")
                m = PUSH.match(line)
                if m:
                    prev.append(int(m.group(1)))
                    consts.add(int(m.group(1)))
                    continue
                m = SYS.match(line)
                if m and prev:
                    nat = m.group(2)
                    if nat in FLAGNAT:
                        flags.setdefault(prev[-1], {}).setdefault(nat, set()).add(name)
                    elif nat in WORKNAT:
                        v = prev[-2] if nat == "WorkSet" and len(prev) > 1 else None
                        works.setdefault(prev[-1], {}).setdefault(nat, set()).add((name, v))
                if not line.startswith("data"):
                    prev = [] if not m else []
    return flags, works, consts


def labels(fam):
    out = {}
    p = os.path.join(D.PKHAX, D.SRC_FLAGS[fam])
    for line in open(p, encoding="utf-8-sig"):
        parts = line.rstrip("\n").split("\t")
        if parts and parts[0].strip().isdigit():
            out[int(parts[0])] = parts[-1]
    return out


def main():
    od = os.path.join(WORK, "romfs-q6", "scan")
    os.makedirs(od, exist_ok=True)
    for fam in DIS:
        flags, works, consts = scan(fam)
        lab = labels(fam)
        j = dict(flags={str(k): {n: sorted(v) for n, v in d.items()} for k, d in sorted(flags.items())},
                 works={str(k): {n: sorted([list(x) for x in v], key=str) for n, v in d.items()} for k, d in sorted(works.items())},
                 labelled=sorted(lab), consts_in_flag_range=sorted(c for c in consts if 0 <= c < 8192))
        json.dump(j, open(os.path.join(od, fam + ".json"), "w"), indent=0)
        print(fam, "script flags", len(flags), "works", len(works), "labels", len(lab))


if __name__ == "__main__":
    main()
