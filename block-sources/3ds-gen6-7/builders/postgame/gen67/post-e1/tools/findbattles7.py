import re, sys, os, glob
from common import *
k, tx, ti, d = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
names = decode_text(Garc(read(k, tx)).get(ti))
want = set(sys.argv[5].split(","))
res = {}
for fn in sorted(glob.glob(os.path.join(d, "*.txt"))):
    L = open(fn).read().split("\n")
    procs = {}; cur = None; body = {}
    for ln in L:
        m = re.match(r"([0-9A-F]{5}): (\S+)", ln)
        if not m:
            if ln.startswith("=="): cur = None
            continue
        if m.group(2) == "PROC": cur = m.group(1); body[cur] = []
        if cur: body[cur].append(ln)
    core = {p for p, b in body.items() if any("fd1cf919" in x for x in b)}
    # wrappers: procs that CALL a core/wrapper proc (one or two levels)
    W = set(core)
    for _ in range(3):
        for p, b in body.items():
            if any(re.search(r"CALL\s+-> (%s)$" % "|".join(W), x) for x in b) and len(b) < 30: W.add(p)
    for i, ln in enumerate(L):
        m = re.search(r"CALL\s+-> ([0-9A-F]{5})$", ln)
        if m and m.group(1) in W:
            for j in range(i - 1, max(0, i - 12), -1):
                mm = re.search(r"PUSH\.P\.C\s+(-?\d+)$", L[j])
                if not mm: break
                v = int(mm.group(1))
                if 0 <= v < len(names) and names[v] in want:
                    res.setdefault((v, names[v]), []).append(os.path.basename(fn)[:-4] + "@" + ln[:5] + "/" + m.group(1))
for (v, n), s in sorted(res.items()): print(v, n, s[:6])
