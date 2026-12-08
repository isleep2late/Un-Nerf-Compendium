import json
import sys
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a12/work/tools")
from run1 import Run
import mgx

CHARS = {0x50: "@", 0x7f: " ", 0xe3: "-"}
for i in range(26):
    CHARS[0x80 + i] = chr(65 + i)
for i in range(10):
    CHARS[0xf6 + i] = str(i)

SP = {0x15: "MEW", 0x2B: "HITMONLEE", 0x2C: "HITMONCHAN", 0x2F: "PSYDUCK", 0x5A: "KABUTO", 0x62: "OMANYTE",
      0x66: "EEVEE", 0x99: "BULBASAUR", 0xB0: "CHARMANDER", 0xB1: "SQUIRTLE"}
MV = {"POUND": 1, "COMET_PUNCH": 4, "SCRATCH": 10, "DOUBLE_KICK": 24, "TACKLE": 33, "TAIL_WHIP": 39,
      "GROWL": 45, "WATER_GUN": 55, "MEDITATE": 96, "AGILITY": 97, "HARDEN": 106, "WITHDRAW": 110, "AMNESIA": 133}
PPV = {1: 35, 4: 15, 10: 35, 24: 30, 33: 35, 39: 30, 45: 40, 55: 25, 96: 40, 97: 30, 106: 30, 110: 40, 133: 20}
TOUR_OT = {"MARIO", "NAL", "YOSHIRA", "YOSHIRB", "YOSHIBA", "YOSHIBB", "EUROPE", "SWEDEN", "NORWAY", "FINLAND",
           "DENMARK", "AUSTRIA", "LINKE", "LINKW", "LUIGE", "LUIGW", "LUIGIC", "YOSHIC", "UK"}
STAD = {"BULBASAUR": (5, ["TACKLE", "GROWL"]), "CHARMANDER": (5, ["SCRATCH", "GROWL"]),
        "SQUIRTLE": (5, ["TACKLE", "TAIL_WHIP"]), "PSYDUCK": (15, ["SCRATCH", "AMNESIA"]),
        "HITMONLEE": (20, ["DOUBLE_KICK", "MEDITATE"]), "HITMONCHAN": (20, ["COMET_PUNCH", "AGILITY"]),
        "EEVEE": (25, ["TACKLE", "TAIL_WHIP"]), "OMANYTE": (20, ["WATER_GUN", "WITHDRAW"]),
        "KABUTO": (20, ["SCRATCH", "HARDEN"])}

TOWNS = [1, 2, 3, 4, 5, 6, 7, 8, 10]


class G:
    def __init__(self, sym):
        self.s = {}
        for line in open(sym):
            p = line.split()
            if len(p) == 2 and ":" in p[0]:
                self.s[p[1]] = int(p[0].split(":")[1], 16)

    def __getitem__(self, k):
        return self.s[k]


def text(b):
    out = ""
    for c in b:
        if c == 0x50:
            break
        out += CHARS.get(c, "?")
    return out


class P:
    def __init__(self, rom, sym, sav, work, flagoff=8):
        self.g = G(sym)
        self.r = Run(rom, sav, work)
        self.flags = self.g["wGameProgressFlagsEnd"] + flagoff
        self.boot()

    def boot(self):
        r = self.r
        r.wait(400)
        for _ in range(6):
            r.keys("S", 4, 60)
            r.wait(60)
        for _ in range(3):
            r.keys("A", 4, 200)
        r.wait(200)

    def pos(self):
        return self.r.r8(self.g["wYCoord"]), self.r.r8(self.g["wXCoord"])

    def mapid(self):
        return self.r.r8(self.g["wCurMap"])

    def fly(self, town):
        r = self.r
        r.wr(self.g["wDestinationMap"], [town])
        f = self.g["wStatusFlags6"]
        r.wr(f, [r.r8(f) | 0x0c])
        r.wait(320)
        for _ in range(4):
            m = self.mapid()
            r.e.step(mgx.UP, 40)
            r.wait(120)
            if self.mapid() != m:
                break

    def go(self, y, x, tries=80):
        r = self.r
        row = 5
        for _ in range(tries):
            cy, cx = self.pos()
            if (cy, cx) == (y, x):
                return True
            if cy > row:
                k = mgx.UP
            elif cx != x and cy != row:
                k = mgx.DOWN if cy < row else mgx.UP
            elif cx != x:
                k = mgx.RIGHT if cx < x else mgx.LEFT
            else:
                k = mgx.UP if cy > y else mgx.DOWN
            r.e.step(k, 16)
            r.wait(30)
            if self.pos() == (cy, cx) and k in (mgx.RIGHT, mgx.LEFT):
                row = 4 if row == 5 else 5
        return self.pos() == (y, x)

    def talk_npc(self):
        r = self.r
        ok = self.go(4, 11)
        r.e.step(mgx.RIGHT, 4)
        r.wait(20)
        for _ in range(7):
            r.keys("A", 4, 60)
        r.keys("B", 4, 60)
        for _ in range(4):
            r.keys("B", 4, 60)
        r.wait(60)
        return ok

    def leave(self):
        r = self.r
        self.go(6, 4)
        for _ in range(3):
            r.e.step(mgx.DOWN, 16)
            r.wait(60)

    def party(self):
        r = self.r
        n = r.r8(self.g["wPartyCount"])
        out = []
        for i in range(n):
            b = r.rd(self.g["wPartyMons"] + i * 0x2c, 0x2c)
            ot = r.rd(self.g["wPartyMonOT"] + i * 11, 11)
            out.append(dict(sp=SP.get(b[0], "#%d" % b[0]), lvl=b[0x21], ot=text(ot), otid=(b[0x0c] << 8) | b[0x0d],
                            moves=[m for m in b[8:12]], pp=list(b[0x1d:0x21]), dvs="%04x" % ((b[0x1b] << 8) | b[0x1c]), raw=bytes(b).hex(), catch=b[7], hp=(b[1] << 8) | b[2], maxhp=(b[0x22] << 8) | b[0x23], otraw=bytes(ot).hex()))
        return out

    def bits(self):
        return int.from_bytes(self.r.rd(self.flags, 3), "little")


def check_template(m):
    errs = []
    if m["sp"] == "MEW":
        if m["lvl"] != 5:
            errs.append("level")
        if m["ot"] not in TOUR_OT:
            errs.append("OT %s not a tour OT" % m["ot"])
        want = [1, 0, 0, 0]
        if m["dvs"] != "a1c5":
            errs.append("DVs %s != a1c5" % m["dvs"])
        if m["maxhp"] != 25:
            errs.append("max HP %d != 25 for DVs a1c5" % m["maxhp"])
        if m["catch"] != 45:
            errs.append("catch %d" % m["catch"])
    elif m["sp"] in STAD:
        lv, mv = STAD[m["sp"]]
        if m["lvl"] != lv:
            errs.append("level %d != %d" % (m["lvl"], lv))
        if m["ot"] != "STADIUM":
            errs.append("OT %s" % m["ot"])
        if m["otid"] != 2000:
            errs.append("ID %d" % m["otid"])
        want = [MV[x] for x in mv] + [0] * (4 - len(mv))
        if m["catch"] != 168:
            errs.append("catch %d != 168" % m["catch"])
    else:
        return ["species %s not an event" % m["sp"]]
    if m["moves"] != want:
        errs.append("moves %s != %s" % (m["moves"], want))
    if m["hp"] != m["maxhp"] or m["maxhp"] == 0:
        errs.append("hp %d/%d" % (m["hp"], m["maxhp"]))
    if m["pp"] != [PPV.get(x, 0) for x in want]:
        errs.append("pp %s" % m["pp"])
    return errs
