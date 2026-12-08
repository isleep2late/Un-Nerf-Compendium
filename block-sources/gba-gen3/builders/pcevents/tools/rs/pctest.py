import sys, os, struct, json, shutil, subprocess, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from emu import *

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GIFTGEN = os.path.join(W, "giftgen-bin", "GiftGen.dll")
VARS = [0x40F0, 0x40F1, 0x40F2, 0x40F3, 0x40F4, 0x40F5, 0x40F6, 0x40F7]
NBITS = 16 * len(VARS)
OLDALE = (0, 10)
PC1F = (2, 2)
PC2F = (2, 3)
RES = RAM['gSpecialVar_Result']
VISIT = 0x0203FF00


class T:
    def __init__(self, rom, sav, state=None):
        tmp = os.path.join(W, "emu", "run.sav")
        shutil.copy(sav, tmp)
        self.e = Emu(rom, tmp)
        if state:
            self.e.load(open(state, "rb").read())
        self.scr = find_scratch(self.e)

    def free(self):
        e = self.e
        return e.u8(SCRIPT_STATUS) == 2 and e.u32(RAM['gMain'] + 4) == CB2_OVERWORLD and not (e.u8(RAM['gPaletteFade'] + 7) & 0x80)

    def script(self, b, frames=900):
        inject(self.e, b + RELEASE_END, self.scr)
        for i in range(frames):
            self.e.run(1, 0)
            if i > 4 and self.free():
                return i
        return -1

    def map(self):
        g, n = self.e.rd(sb1(self.e) + 4, 2)
        return g, n

    def bits(self):
        p = sb1(self.e) + VARS_OFS
        v = 0
        for k, var in enumerate(VARS):
            v |= self.e.u16(p + (var - 0x4000) * 2) << (16 * k)
        return v

    def set_bits(self, v):
        p = sb1(self.e) + VARS_OFS
        for k, var in enumerate(VARS):
            self.e.wr(p + (var - 0x4000) * 2, struct.pack("<H", (v >> (16 * k)) & 0xFFFF))

    def count(self):
        return self.e.u8(RAM['gPlayerPartyCount'])

    def walk(self, key, target, limit=400):
        for i in range(limit):
            self.e.run(1, key)
            if self.map() == target:
                return i
        return -1

    def settle(self, limit=1200):
        saw_script = False
        for i in range(limit):
            k = A if (i // 8) % 2 == 0 and i > 30 else 0
            self.e.run(1, k)
            if self.e.u8(SCRIPT_STATUS) != 2:
                saw_script = True
            if i > 60 and self.free():
                return i, saw_script
        return -1, saw_script

    def outside(self):
        return self.script(warp(0, 10, 6, 17))

    def enter(self):
        self.res_before = self.e.u16(RES)
        self.e.wr(RES, struct.pack("<H", 0xBEEF))
        c0, b0 = self.count(), self.bits()
        w = self.walk(UP, PC1F)
        self.e.run(5, 0)
        s, saw = self.settle()
        return {"walkFrames": w, "settle": s, "scriptRan": saw, "result": self.e.u16(RES), "countBefore": c0,
                "countAfter": self.count(), "bitsBefore": b0, "bitsAfter": self.bits(),
                "new": [i for i in range(NBITS) if (self.bits() >> i) & 1 and not (b0 >> i) & 1]}

    def leave(self):
        w = self.walk(DOWN, OLDALE)
        self.e.run(60, 0)
        for _ in range(200):
            if self.free():
                break
            self.e.run(1, 0)
        return w

    def slot(self, i):
        return self.e.rd(RAM['gPlayerParty'] + 100 * i, 100)

    def player(self):
        p = sb2(self.e)
        return self.e.rd(p, 8), self.e.u8(p + 8), self.e.rd(p + 10, 4)


def pkhex(hexes):
    p = subprocess.run(["dotnet", GIFTGEN, "check"] + hexes, capture_output=True, text=True,
                       env=dict(os.environ, DOTNET_ROOT="/home/gyarados/.dotnet",
                                PATH="/home/gyarados/.dotnet:" + os.environ["PATH"], DOTNET_CLI_TELEMETRY_OPTOUT="1"))
    return p.returncode, [json.loads(l) for l in p.stdout.splitlines() if l.startswith("{")]
