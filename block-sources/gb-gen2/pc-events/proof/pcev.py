#!/usr/bin/env python3
import os
import shutil
import sys

os.environ.setdefault("HU_LIBMGX", "/home/gyarados/AI/is2l-cloud/v104-bless/natives/linux-x64/mgx/libmgx.so")
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/v104-bless/hack-unnerf/tools")
import mgx

KEY = {"A": mgx.A, "B": mgx.B, "S": mgx.START, "U": mgx.UP, "D": mgx.DOWN, "L": mgx.LEFT, "R": mgx.RIGHT}
CENTERS = {"violet": (10, 10), "goldenrod_c": (11, 20), "goldenrod_g": (11, 9), "indigo": (16, 2), "cherrygrove": (26, 5), "celadon": (21, 17)}
CHARS = {0x7F: " ", 0x50: "@"}
for i in range(26):
    CHARS[0x80 + i] = chr(65 + i)
    CHARS[0xA0 + i] = chr(97 + i)


def syms(path):
    out = {}
    for line in open(path):
        p = line.split()
        if len(p) == 2 and ":" in p[0]:
            out[p[1]] = int(p[0].split(":")[1], 16)
    return out


def text(bs):
    s = ""
    for b in bs:
        if b == 0x50:
            break
        s += CHARS.get(b, "?")
    return s


class Game:
    def __init__(self, rom, sym, work, sav=None):
        os.makedirs(work, exist_ok=True)
        self.work = work
        self.rom = os.path.join(work, "rom.gbc")
        if not os.path.exists(self.rom) or open(self.rom, "rb").read() != open(rom, "rb").read():
            shutil.copyfile(rom, self.rom)
        self.s = syms(sym)
        self.sav = os.path.join(work, "run.sav")
        if sav:
            shutil.copyfile(sav, self.sav)
        elif os.path.exists(self.sav):
            os.unlink(self.sav)
        self.e = mgx.Emu(self.rom, self.sav)
        self.n = 0

    def a(self, name):
        return self.s[name]

    def keys(self, seq, hold=6, gap=24):
        for k in seq:
            self.e.step(KEY[k], hold)
            self.e.step(0, gap)

    def walk(self, seq):
        for k in seq:
            self.e.step(KEY[k], 16)
            self.e.step(0, 20)

    def wait(self, n):
        self.e.step(0, n)

    def shot(self, name):
        self.n += 1
        p = os.path.join(self.work, "%02d-%s.png" % (self.n, name))
        self.e.shot(p)
        return p

    def rd(self, a, n):
        return bytes(self.e.read(a, n))

    def r8(self, a):
        return self.e.read(a, 1)[0]

    def wr(self, a, data):
        self.e.write(a, bytes(data))

    def screen_text(self):
        t = self.rd(self.a("wTilemap"), 360)
        return "\n".join(text(t[r * 20:(r + 1) * 20]).replace("@", " ") for r in range(18))

    def new_game(self):
        self.wait(600)
        self.keys("SSA", gap=150)
        for _ in range(90):
            self.keys("SA", gap=20)
        self.keys("BBBBBBBB", gap=40)

    def continue_game(self):
        self.wait(600)
        self.keys("SS", gap=200)
        self.keys("A", gap=200)
        self.keys("AA", gap=200)
        self.wait(120)

    def put_party(self, species_list):
        size = 0x30
        n = len(species_list)
        self.wr(self.a("wPartyCount"), [n] + list(species_list) + [0xFF])
        for i, sp in enumerate(species_list):
            mon = bytearray(size)
            mon[0] = sp
            mon[2] = 33
            mon[6:8] = self.rd(self.a("wPlayerID"), 2)
            mon[8:11] = (1000).to_bytes(3, "big")
            mon[0x15:0x17] = b"\x55\x55"
            mon[0x17] = 35
            mon[0x1B] = 70
            mon[0x1F] = 10
            for k in range(6):
                mon[0x22 + 2 * k:0x24 + 2 * k] = (30).to_bytes(2, "big")
            self.wr(self.a("wPartyMon1") + i * size, mon)
            self.wr(self.a("wPartyMonOTs") + i * 11, self.rd(self.a("wPlayerName"), 11))
            self.wr(self.a("wPartyMonNicknames") + i * 11, [0x85, 0x80, 0x91, 0x50] + [0x50] * 7)

    def place(self, center, x=6, y=5):
        g, m = CENTERS[center]
        self.wr(self.a("wMapGroup"), [g])
        self.wr(self.a("wMapNumber"), [m])
        self.wr(self.a("wYCoord"), [y])
        self.wr(self.a("wXCoord"), [x])

    def warp(self, center, x=6, y=5):
        self.place(center, x, y)
        self.wr(self.a("wDefaultSpawnpoint"), [0xFF])
        self.wr(self.a("hMapEntryMethod"), [0xF1])
        self.wr(self.a("wMapStatus"), [1])
        self.wait(480)

    def start_menu_save(self):
        before = bytes(self.e.savedata())[:0x8000]
        self.keys("S", gap=60)
        for _ in range(8):
            if "SAVE" in self.cursor_line():
                break
            self.keys("D", gap=20)
        if "SAVE" not in self.cursor_line():
            self.shot("no-save-row")
            raise SystemExit("SAVE row not found in the START menu")
        self.keys("A", gap=200)
        for _ in range(12):
            t = self.screen_text()
            if "saved" in t or bytes(self.e.savedata())[:0x8000] != before and "save" not in t.lower() and "PLAYER" not in t:
                break
            self.keys("A", gap=150)
        self.wait(200)
        if bytes(self.e.savedata())[:0x8000] == before:
            self.shot("save-failed")
            raise SystemExit("the game did not write the save")
        self.keys("BB", gap=60)

    def cursor_line(self):
        t = self.rd(self.a("wTilemap"), 360)
        for r in range(18):
            row = t[r * 20:(r + 1) * 20]
            for c in range(19):
                if row[c] == 0xED:
                    return text(row[c + 1:])
        return ""

    def reopen(self, work):
        data = self.e.savedata()
        self.e.close()
        os.makedirs(work, exist_ok=True)
        p = os.path.join(work, "in.sav")
        open(p, "wb").write(data)
        return p

    def given_bits(self):
        b = self.rd(self.a("wUNCPCEventGiven"), 18)
        return [i for i in range(144) if b[i // 8] >> (i % 8) & 1]

    def talk(self, tag, presses="BBBBBBBBBBBBBB"):
        self.keys("U", hold=3, gap=30)
        self.keys("A", gap=90)
        seen = []
        for i, k in enumerate(presses):
            seen.append(self.screen_text())
            self.shot("%s-%d" % (tag, i))
            self.keys(k, gap=90)
        self.wait(120)
        seen.append(self.screen_text())
        return seen

    def party(self):
        n = self.r8(self.a("wPartyCount"))
        out = []
        for i in range(n):
            m = self.rd(self.a("wPartyMon1") + i * 0x30, 0x30)
            ot = text(self.rd(self.a("wPartyMonOTs") + i * 11, 11))
            out.append({"slot": i, "list": self.r8(self.a("wPartySpecies") + i), "species": m[0], "item": m[1], "moves": list(m[2:6]), "id": int.from_bytes(m[6:8], "big"), "dvs": m[0x15:0x17].hex(), "pp": list(m[0x17:0x1B]), "happiness": m[0x1B], "caught": m[0x1D:0x1F].hex(), "level": m[0x1F], "hp": int.from_bytes(m[0x22:0x24], "big"), "maxhp": int.from_bytes(m[0x24:0x26], "big"), "ot": ot})
        return out

    def close(self):
        self.e.close()
