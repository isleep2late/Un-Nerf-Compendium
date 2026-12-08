import os, re, sys

B = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.join(B, "mod")
CONST = os.path.join(MOD, "constants", "unnerf_constants.asm")
text = open(sys.argv[1], errors="replace").read()
blocks = re.split(r"\n(?=error|warning|FATAL)", text)
found = {}
for blk in blocks:
    m = re.search(r"size (\d+)", blk)
    if not m:
        continue
    locs = re.findall(r"([\w/]+\.asm)\((\d+)\)", blk)
    for f, ln in locs:
        p = os.path.join(MOD, f)
        if not os.path.exists(p):
            continue
        lines = open(p).read().split("\n")
        src = lines[int(ln) - 1]
        c = re.search(r"(UNNERF_BANK\w+_SIZE)", src)
        if c:
            found[c.group(1)] = int(m.group(1))
            break
if not found:
    print("fixsizes: nothing to fix")
    sys.exit(1)
s = open(CONST).read()
for k, v in found.items():
    s2 = re.sub(r"(DEF %s EQU )\d+" % k, r"\g<1>%d" % v, s)
    assert s2 != s or ("DEF %s EQU %d" % (k, v)) in s, k
    s = s2
    print("fixsizes:", k, v)
open(CONST, "w").write(s)
