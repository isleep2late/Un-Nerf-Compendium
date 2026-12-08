import os, sys
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/results-logs/v104/bless/unc6/cgb/tools")
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a12/work/tools")
from gbtest import Run
from proof1 import G
rom, sym, sav, work = sys.argv[1:5]
g = G(sym)
if os.path.exists(sav):
    os.remove(sav)
r = Run(rom, sav, work)
r.wait(3000)
r.keys("S", 4, 200)
r.keys("A", 4, 200)
for i in range(int(os.environ.get("N","60"))):
    r.keys("D", 4, 10)
    r.keys("A", 4, 30)
    m = r.r8(g["wCurMap"])
    if i % 10 == 0:
        r.shot("s%d" % i)
        print(i, "map", m, "y", r.r8(g["wYCoord"]), "x", r.r8(g["wXCoord"]), "party", r.r8(g["wPartyCount"]), flush=True)
r.shot("end")
for _ in range(10):
    r.keys("B", 4, 30)
r.keys("S", 4, 60)
for _ in range(int(os.environ.get("SAVE_DOWN", "2"))):
    r.keys("D", 4, 20)
r.shot("menu")
r.keys("A", 4, 120)
r.wait(60)
r.shot("ask")
r.keys("A", 4, 120)
r.wait(400)
r.shot("saved")
r.keys("B", 4, 60)
open(sav + ".out", "wb").write(r.e.savedata())
print("saved")
