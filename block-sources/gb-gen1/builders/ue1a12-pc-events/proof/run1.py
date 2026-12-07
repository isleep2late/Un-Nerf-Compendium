import os, sys
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/results-logs/v104/bless/unc6/cgb/tools")
from gbtest import Run


def boot(rom, sav, work):
    r = Run(rom, sav, work)
    r.wait(400)
    for _ in range(6):
        r.keys("S", 4, 60)
        r.wait(60)
    r.keys("A", 4, 120)
    r.keys("A", 4, 200)
    r.keys("A", 4, 200)
    r.wait(200)
    return r


if __name__ == "__main__":
    r = boot(sys.argv[1], sys.argv[2], sys.argv[3])
    print("map", r.r8(0xd35e), "y", r.r8(0xd361), "x", r.r8(0xd362), "party", r.r8(0xd163))
    r.shot("loaded")
