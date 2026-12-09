import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cards6
with open(sys.argv[1], "w") as f:
    for g in ("X", "Y"):
        for c, flag, raw in cards6.select(g):
            f.write("%s\t%d\t%s\n" % (g, flag, raw.hex()))
