import sys
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a12/work/tools")
from run1 import boot, Run
from mgx import UP

S6 = 0xd732
DEST = 0xd71a


def fly_in(r, town):
    r.wr(DEST, [town])
    r.wr(S6, [r.r8(S6) | 0x0c])
    r.wait(300)
    r.e.step(UP, 60)
    r.wait(150)


if __name__ == "__main__":
    r = boot(sys.argv[1], sys.argv[2], sys.argv[3])
    fly_in(r, int(sys.argv[4]))
    print("map", r.r8(0xd35e), "y", r.r8(0xd361), "x", r.r8(0xd362))
    r.shot("center")
