import sys, glob, os
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen67/caps-c5/tools")
import sig
W = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen67/"
ref = open(W + "code-clean/X.code.bin", "rb").read()
off = int(sys.argv[1], 16) - 0x100000
b, a = int(sys.argv[2]), int(sys.argv[3])
s = sig.make(ref, off, b, a)
for g in sys.argv[4:]:
    tg = [W + "code-clean/%s.code.bin" % g] + sorted(glob.glob(W + "caps-c5/romfs/%s/*.cro" % g))
    for t in tg:
        d = open(t, "rb").read()
        h = sig.find(d, s)
        if h: print(g, os.path.basename(t), [hex(x + (0x100000 if t.endswith(".bin") else 0)) for x in h])
