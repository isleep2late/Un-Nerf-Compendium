import re, sys, os, glob, json
from common import *
k, tx, ti = sys.argv[1], sys.argv[2], int(sys.argv[3])
names = decode_text(Garc(read(k, tx)).get(ti))
res = {}
for fn in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scan", "dis", sys.argv[4] if len(sys.argv)>4 else k, "*.txt"))):
    L = open(fn).read().split("\n")
    # wrapper procs
    wr = set(); cur = None
    for ln in L:
        m = re.match(r"([0-9A-F]{5}): (\S+)", ln)
        if not m: continue
        if m.group(2) == "PROC": cur = m.group(1)
        if "_CallTrainerBattleCore" in ln and cur: wr.add(cur)
    for i, ln in enumerate(L):
        m = re.search(r"CALL\s+-> ([0-9A-F]{5})", ln)
        if m and m.group(1) in wr:
            ps = []
            for j in range(i - 1, max(0, i - 12), -1):
                mm = re.search(r"PUSH\.P\.C\s+(-?\d+)|PUSH\.C\s+(-?\d+)", L[j])
                if not mm: break
                ps.append(int(mm.group(1) or mm.group(2)))
            if len(ps) >= 2:
                tid = ps[1]
                res.setdefault(tid, []).append(os.path.basename(fn)[:3] + "@" + ln[:5])
for tid in sorted(res):
    nm = names[tid] if 0 <= tid < len(names) else "?"
    print(tid, nm, res[tid][:6])
