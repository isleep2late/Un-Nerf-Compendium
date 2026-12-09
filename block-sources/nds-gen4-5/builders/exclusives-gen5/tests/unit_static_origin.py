import os, struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_SP, UC_ARM_REG_LR
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import exclusives5 as X

MON, RET, CAVE = 0x02300000, 0x02310000, 0x020040EC
bad = 0
for game, g in X.GAMES.items():
    code = X.static_ext(g, CAVE, (X.STATICS[game] + ([12] if game == "black2" else [15] if game == "white2" else [])))
    for species in list((X.STATICS[game] + ([12] if game == "black2" else [15] if game == "white2" else []))) + [1, 25, 380, 381, 641, 642, 643, 644, 646, 12, 15]:
        for old in (g["own"], g["other"]):
            u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
            u.mem_map(0x02000000, 0x400000)
            u.mem_write(CAVE, code)
            u.mem_write(g["getparam"], struct.pack("<HH", 0x6800, 0x4770))
            u.mem_write(g["setparam"], struct.pack("<HH", 0x6042, 0x4770))
            u.mem_write(RET, struct.pack("<H", 0xE7FE))
            u.mem_write(MON, struct.pack("<II", species, old))
            u.reg_write(UC_ARM_REG_R0, MON)
            u.reg_write(UC_ARM_REG_R1, old)
            u.reg_write(UC_ARM_REG_SP, 0x02380000)
            u.reg_write(UC_ARM_REG_LR, RET | 1)
            u.emu_start(CAVE | 1, RET, count=200)
            got = struct.unpack("<I", u.mem_read(MON + 4, 4))[0]
            want = g["other"] if (old == g["other"] or species in (X.STATICS[game] + ([12] if game == "black2" else [15] if game == "white2" else []))) else old
            if got != want:
                bad += 1
                print("FAIL", game, species, old, got, want)
print("static origin unit:", "ok" if not bad else "%d failures" % bad)
sys.exit(1 if bad else 0)
