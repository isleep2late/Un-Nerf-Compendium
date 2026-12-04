#!/usr/bin/env python3
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import findstatic as F

RESULT = "a966c089"


def main():
    fam = sys.argv[1]
    width = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    for d in F.DIS[fam]:
        for path in sorted(glob.glob(os.path.join(F.WORK, d, "*.txt"))):
            for p in F.procs(path):
                L = p["lines"]
                ids = []
                for k, (addr, op, arg, nat) in enumerate(L):
                    if op == "SYSREQ.N" and nat == RESULT:
                        j = k - 1
                        while j >= 0 and L[j][1] != "CALL":
                            j -= 1
                        if j >= 2 and L[j - 2][1] in ("PUSH.P.C", "PUSH.C"):
                            ids.append(L[j - 2][2])
                        else:
                            ids.append("?")
                if ids:
                    _, ev = F.summarize(p, set())
                    ev = [e for e in ev if e.startswith("Flag") or e.startswith("Work")]
                    print(("%s:%s enc %s | %s" % (os.path.relpath(path, F.WORK)[13:], p["start"], ",".join(ids), " ".join(ev)))[:width])


if __name__ == "__main__":
    main()
