import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
MGDB = os.path.join(REPO, "PKHaX", "PKHeX.Core", "Resources", "legality", "mgdb")
WC = 0x108
FULL = 0x310
VERSION_BIT = {"S": 1, "M": 2, "US": 4, "UM": 8}
ORIGIN_OK = {"S": (0, 30, 31), "M": (0, 30, 31), "US": (0, 30, 31, 32, 33), "UM": (0, 30, 31, 32, 33)}
ENGLISH = 2
BITS = 2048


def load():
    out = []
    full = open(os.path.join(MGDB, "wc7full.pkl"), "rb").read()
    for o in range(0, len(full), FULL):
        r = full[o:o + FULL]
        out.append(dict(card=bytearray(r[FULL - WC:]), versions=r[0], language=r[0x1FF], source="wc7full#%d" % (o // FULL)))
    plain = open(os.path.join(MGDB, "wc7.pkl"), "rb").read()
    for o in range(0, len(plain), WC):
        out.append(dict(card=bytearray(plain[o:o + WC]), versions=0, language=0, source="wc7#%d" % (o // WC)))
    return out


def card_id(c):
    return struct.unpack_from("<H", c, 0)[0]


def wanted(e, game):
    c = e["card"]
    if c[0x51] != 0:
        return False
    cid = card_id(c)
    if cid == 0:
        return False
    if cid == 2046:
        ok = game in ("S", "M")
    else:
        ok = e["versions"] == 0 or bool(e["versions"] & VERSION_BIT[game])
    if not ok:
        return False
    if c[0x6C] not in ORIGIN_OK[game]:
        return False
    fixed = c[0x85]
    if e["language"] not in (0, ENGLISH) and fixed == 0:
        return False
    return True


def select(game):
    rows = [e for e in load() if wanted(e, game)]
    seen = set()
    uniq = []
    for e in rows:
        k = bytes(e["card"])
        if k in seen:
            continue
        seen.add(k)
        uniq.append(e)
    used = set()
    for e in uniq:
        cid = card_id(e["card"])
        if cid < BITS and cid not in used:
            e["bit"] = cid
            used.add(cid)
        else:
            e["bit"] = None
    real = {card_id(e["card"]) for e in load()}
    free = [b for b in range(BITS - 1, 0, -1) if b not in real and b not in used]
    for e in uniq:
        if e["bit"] is None:
            e["bit"] = free.pop(0)
            used.add(e["bit"])
    if len({e["bit"] for e in uniq}) != len(uniq):
        raise SystemExit("received bits are not unique")
    return uniq


def table(game):
    rows = select(game)
    head = struct.pack("<I", len(rows))
    bits = b"".join(struct.pack("<H", e["bit"]) for e in rows)
    while (len(head) + len(bits)) % 4:
        bits += b"\0"
    cards_off = len(head) + len(bits)
    body = bytearray()
    for e in rows:
        c = bytearray(e["card"])
        c[0x52] &= 0xFD
        body += c
    return head + bits + bytes(body), cards_off, rows


if __name__ == "__main__":
    for g in ("S", "M"):
        t, off, rows = table(g)
        print(g, len(rows), "cards", hex(len(t)), "bytes, cards at", hex(off), "eggs", sum(1 for e in rows if e["card"][0xD1] == 1),
              "own bit", sum(1 for e in rows if e["bit"] != card_id(e["card"])))
