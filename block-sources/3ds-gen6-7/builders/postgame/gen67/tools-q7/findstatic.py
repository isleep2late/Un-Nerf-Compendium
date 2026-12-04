#!/usr/bin/env python3
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from flagscan import DIS

LINE = re.compile(r"^([0-9A-F]+): (\S+)\s*(.*?)(?:\s+; (\S+))?$")
KEEP = ("FlagGet", "FlagSet", "FlagReset", "WorkGet", "WorkSet", "ItemAdd", "ItemAddCheck", "GlobalCall", "ReserveScript")


def procs(path):
    cur = None
    out = []
    for line in open(path):
        m = LINE.match(line.rstrip("\n"))
        if not m:
            if line.startswith("=="):
                cur = None
            continue
        addr, op, arg, nat = m.groups()
        if op == "PROC" or cur is None:
            cur = dict(start=addr, lines=[], sect=line)
            out.append(cur)
        cur["lines"].append((addr, op, arg, nat))
    return out


def summarize(p, want):
    hit = False
    ev = []
    prev = []
    for addr, op, arg, nat in p["lines"]:
        if op in ("PUSH.P.C", "PUSH.C"):
            v = int(arg)
            prev.append(v)
            if v in want:
                hit = True
            continue
        if op == "SYSREQ.N":
            if nat in KEEP:
                ev.append("%s(%s)" % (nat, ",".join(str(x) for x in reversed(prev[-2:] if nat in ("WorkSet", "ItemAdd", "ItemAddCheck") else prev[-1:]))))
            elif nat and ("attle" in nat or "Poke" in nat or "IsWin" in nat or "Capture" in nat):
                ev.append("%s(%s)" % (nat, ",".join(str(x) for x in reversed(prev[-6:]))))
        prev = []
    return hit, ev


def main():
    fam = sys.argv[1]
    want = {int(x) for x in sys.argv[2].split(",")}
    need = sys.argv[3] if len(sys.argv) > 3 else None
    for d in DIS[fam]:
        for path in sorted(glob.glob(os.path.join(WORK, d, "*.txt"))):
            for p in procs(path):
                hit, ev = summarize(p, want)
                if hit and ev and (need is None or any(need in e for e in ev)):
                    print("%s:%s %s" % (os.path.relpath(path, WORK)[9:], p["start"], " ".join(ev))[:600])


if __name__ == "__main__":
    main()
