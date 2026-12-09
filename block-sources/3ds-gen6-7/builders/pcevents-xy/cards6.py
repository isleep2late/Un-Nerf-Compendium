#!/usr/bin/env python3
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
MGDB = os.path.join(REPO, "PKHaX", "PKHeX.Core", "Resources", "legality", "mgdb")
WC = 0x108
FULL = 0x310
FULL_AT = 0x208
MAX_MOVE_XY = 617
MAX_ITEM_XY = 717
ENGLISH = 2
VERBIT = {"X": 1, "Y": 2}
VERID = {"X": 24, "Y": 25}


def u16(b, o):
    return struct.unpack_from("<H", b, o)[0]


class Card:
    def __init__(self, raw, rver, rlang, src):
        self.raw, self.rver, self.rlang, self.src = bytes(raw), rver, rlang, src
        b = self.raw
        self.id = u16(b, 0)
        self.title = b[2:0x4C].decode("utf-16-le").split("\0")[0]
        self.type = b[0x51]
        self.origin = b[0x6C]
        self.item = u16(b, 0x78)
        self.moves = tuple(u16(b, 0x7A + 2 * i) for i in range(4))
        self.species = u16(b, 0x82)
        self.form = b[0x84]
        self.lang = b[0x85]
        self.gender = b[0xA1]
        self.shiny = b[0xA3]
        self.level = b[0xD0]
        self.egg = b[0xD1]
        self.relearn = tuple(u16(b, 0xD8 + 2 * i) for i in range(4))
        self.ot = b[0xB6:0xD0].decode("utf-16-le").split("\0")[0]

    def key(self):
        return (self.id, self.species, self.form, self.egg, self.moves, self.gender, self.shiny, self.level)

    def rank(self):
        if self.rlang == ENGLISH:
            return 0
        if self.lang == ENGLISH:
            return 1
        if self.lang == 0:
            t = self.title + self.ot
            return 2 if all(ord(ch) < 0x80 for ch in t) else 3 if all(ord(ch) < 0x250 for ch in t) else 4
        return 5


def load():
    out = []
    d = open(os.path.join(MGDB, "wc6full.pkl"), "rb").read()
    for i in range(0, len(d), FULL):
        r = d[i:i + FULL]
        out.append(Card(r[FULL_AT:FULL_AT + WC], r[0], r[0x1FF], "wc6full#%d" % (i // FULL)))
    d = open(os.path.join(MGDB, "wc6.pkl"), "rb").read()
    for i in range(0, len(d), WC):
        out.append(Card(d[i:i + WC], 0, 0, "wc6#%d" % (i // WC)))
    return out


def receivable(c, game):
    if c.type != 0 or c.species == 0 or c.species > 721 or c.id >= 2048 or not c.title:
        return False
    if c.rver and not c.rver & VERBIT[game]:
        return False
    if c.origin and c.origin not in (24, 25):
        return False
    if c.rlang not in (0, ENGLISH):
        return False
    if c.item > MAX_ITEM_XY or max(c.moves + c.relearn) > MAX_MOVE_XY:
        return False
    return True


def select(game):
    best = {}
    for c in load():
        if not receivable(c, game):
            continue
        k = c.key()
        if k not in best or c.rank() < best[k].rank():
            best[k] = c
    cards = sorted(best.values(), key=lambda c: (c.id, c.species, c.form, c.src))
    used = set(c.id for c in load())
    free = iter(i for i in range(2047, 0, -1) if i not in used)
    n = {}
    for c in cards:
        n[c.id] = n.get(c.id, 0) + 1
    rows = []
    for c in cards:
        flag = c.id if n[c.id] == 1 else next(free)
        raw = bytearray(c.raw)
        raw[0x52] &= 0xFD
        rows.append((c, flag, bytes(raw)))
    return rows


def table(game):
    rows = select(game)
    out = bytearray(struct.pack("<I", len(rows)))
    for c, flag, raw in rows:
        out += struct.pack("<H", flag)
    while len(out) % 4:
        out += b"\0"
    for c, flag, raw in rows:
        out += raw
    return bytes(out), rows


def listing(game):
    lines = ["flag\tcard_id\tspecies\tform\tlevel\tegg\tot\tcard_language\ttitle\tsource"]
    for c, flag, raw in select(game):
        lines.append("%d\t%d\t%d\t%d\t%d\t%d\t%s\t%d\t%s\t%s" % (flag, c.id, c.species, c.form, c.level, c.egg, c.ot, c.lang, c.title, c.src))
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    for g in ("X", "Y"):
        t, rows = table(g)
        print(g, len(rows), len(t), len(set(r[1] for r in rows)), sum(1 for r in rows if r[1] != r[0].id))
    if len(sys.argv) > 1:
        sys.stdout.write(listing(sys.argv[1]))
