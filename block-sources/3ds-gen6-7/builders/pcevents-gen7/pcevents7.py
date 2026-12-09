#!/usr/bin/env python3
import argparse, hashlib, json, os, struct, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDERS = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(os.path.dirname(BUILDERS)))
sys.path.insert(0, os.path.join(BUILDERS, "postgame", "gen67", "tools-q7"))
sys.path.insert(0, os.path.join(BUILDERS, "takeall-gen7"))
import bps
from patchfmt import ips_make, bps_make

INPUTS = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen67"
BASE = 0x100000
PAGE = 0x1000
CARD = 0x108
BIT_BASE = 0x700
COUNT_SHA1 = "acf07d6f5a994d1f1852c127512d89723ca32975"
COUNT_WORDS = 44
TID = {"US": "00040000001B5000", "UM": "00040000001B5100"}
KEYS = ["US", "UM", "US12", "UM12"]


class Refused(Exception):
    pass


def game_of(k):
    return k[:2]


def tree_of(repo, k):
    return os.path.join(repo, "gen7_usum", "azahar-mods", TID[game_of(k)], "update-1.2" if k.endswith("12") else "all")


def clean_code(inputs, k):
    d = "code-q2" if k.endswith("12") else "code-clean"
    return open(os.path.join(inputs, d, k + ".code.bin"), "rb").read()


def clean_exh(inputs, k):
    return open(os.path.join(inputs, "live-z1-l2", "z1", "exh", k + ".exh"), "rb").read()


def ips_apply_grow(src, p):
    out = bytearray(src)
    i = 5
    while not (p[i:i + 3] == b"EOF" and i + 3 == len(p)):
        o = int.from_bytes(p[i:i + 3], "big")
        n = int.from_bytes(p[i + 3:i + 5], "big")
        i += 5
        if n == 0:
            rl = int.from_bytes(p[i:i + 2], "big")
            d = p[i + 2:i + 3] * rl
            i += 3
        else:
            d = p[i:i + n]
            i += n
        if o + len(d) > len(out):
            out += bytes(o + len(d) - len(out))
        out[o:o + len(d)] = d
    return bytes(out)


def ips_make_grow(src, dst):
    n = len(src)
    head = ips_make(src, dst[:n]) if dst[:n] != src else b"PATCHEOF"
    out = bytearray(head[:-3])
    i, end = n, len(dst)
    if end > 0xFFFFFF:
        raise Refused("beyond IPS range")
    while i < end:
        j = i
        if dst[i] == 0:
            while j < end and dst[j] == 0 and j - i < 0xFFFF:
                j += 1
            if j - i >= 8 or j == end:
                out += i.to_bytes(3, "big") + b"\0\0" + (j - i).to_bytes(2, "big") + b"\0"
                i = j
                continue
        j = i
        while j < end and j - i < 0xFFFF:
            if dst[j] == 0 and not any(dst[j:j + 8]) and j + 8 <= end:
                break
            j += 1
        out += i.to_bytes(3, "big") + (j - i).to_bytes(2, "big") + dst[i:j]
        i = j
    out += b"EOF"
    if ips_apply_grow(src, bytes(out)) != dst:
        raise Refused("IPS round trip failed")
    return bytes(out)


def words(code, n=None):
    n = (len(code) // 4) if n is None else n
    return struct.unpack_from("<%dI" % n, code, 0)


def enc_b(src, dst):
    return 0xEA000000 | (((dst - src - 8) >> 2) & 0xFFFFFF)


def bl_target(w, a):
    if (w & 0xFF000000) != 0xEB000000:
        return None
    off = w & 0xFFFFFF
    if off & 0x800000:
        off -= 0x1000000
    return a + 8 + off * 4


def locate(code, text_size):
    W = words(code, text_size // 4)
    hits = []
    for i, w in enumerate(W[:-COUNT_WORDS]):
        if w != 0xE3A02000 or W[i + 1] != 0xE1A01002:
            continue
        if hashlib.sha1(code[i * 4:(i + COUNT_WORDS) * 4]).hexdigest() == COUNT_SHA1:
            hits.append(BASE + i * 4)
    if len(hits) != 1:
        raise Refused("unreceived Pokemon gift counter: %d matches" % len(hits))
    f = hits[0]
    callers = [BASE + i * 4 for i, w in enumerate(W) if bl_target(w, BASE + i * 4) == f]
    if len(callers) != 3:
        raise Refused("counter callers: %d" % len(callers))
    c = callers[0]
    o = c - BASE
    if W[o // 4 + 1] != 0xE1A06000 or W[o // 4 - 1] != 0xE1A0000A:
        raise Refused("first caller is not the delivery count query")
    return f, c


def assemble():
    with tempfile.TemporaryDirectory() as t:
        o, b = os.path.join(t, "p.o"), os.path.join(t, "p.bin")
        subprocess.run(["arm-none-eabi-as", "-march=armv6k", "-o", o, os.path.join(HERE, "pcevents7.s")], check=True)
        subprocess.run(["arm-none-eabi-objcopy", "-O", "binary", o, b], check=True)
        return open(b, "rb").read()


def table(repo, game, cards):
    P = os.path.join(repo, "PKHaX", "PKHeX.Core", "Resources", "legality", "mgdb")
    src = {"wc7.pkl": (open(os.path.join(P, "wc7.pkl"), "rb").read(), CARD, 0),
           "wc7full.pkl": (open(os.path.join(P, "wc7full.pkl"), "rb").read(), 0x310, 0x208)}
    out = bytearray()
    for c in cards[game]:
        data, stride, off = src[c["file"]]
        d = bytearray(data[c["entry"] * stride + off:c["entry"] * stride + off + CARD])
        if len(d) != CARD or struct.unpack_from("<H", d, 0)[0] != c["card"] or struct.unpack_from("<H", d, 0x82)[0] != c["species"]:
            raise Refused("card %s %d does not match the list" % (c["file"], c["entry"]))
        if d[0x51] != 0 or struct.unpack_from("<H", d, 2)[0] == 0:
            raise Refused("card %s %d is not a titled Pokemon card" % (c["file"], c["entry"]))
        d[0x52] &= 0xFD
        out += d
    n = len(cards[game])
    if not 0 < n <= 255 or BIT_BASE + n > 2048:
        raise Refused("card count %d" % n)
    return bytes(out), n


def free_cave(cur, clean, text_size, size):
    end = (text_size + PAGE - 1) & ~(PAGE - 1)
    o = (text_size + 0xF) & ~0xF
    while o + size + 0x10 <= end:
        if not any(cur[o - 0x10:o + size + 0x10]) and not any(clean[o:o + size]):
            return o
        o += 0x10
    raise Refused("no room in the text padding for %d bytes" % size)


def build(repo, inputs, k, cards, blob):
    tree = tree_of(repo, k)
    clean = clean_code(inputs, k)
    exh = clean_exh(inputs, k)
    cur = ips_apply_grow(clean, open(os.path.join(tree, "exefs", "code.ips"), "rb").read())
    aza = bytearray(bps.apply(exh, open(os.path.join(tree, "exheader.bin.bps"), "rb").read()))
    luma = bytearray(bps.apply(exh, open(os.path.join(tree, "luma", "exheader.bin.bps"), "rb").read()))
    text_size = struct.unpack_from("<I", exh, 0x18)[0]
    f, caller = locate(clean, text_size)
    fo = f - BASE
    if cur[fo:fo + 4] != clean[fo:fo + 4]:
        raise Refused("%s: the counter entry is already patched (PCEVENTS applied?)" % k)
    daddr, dpages, dsize, bss = struct.unpack_from("<4I", luma, 0x30)
    if bss != 0 or dsize != dpages * PAGE or len(cur) != (daddr - BASE) + dsize:
        raise Refused("%s: unexpected unified layout" % k)
    abss = struct.unpack_from("<I", aza, 0x3C)[0]
    adaddr, adpages = struct.unpack_from("<2I", aza, 0x30)
    if adaddr + adpages * PAGE + abss != BASE + len(cur):
        raise Refused("%s: Azahar exheader does not end at the code end" % k)
    tab, n = table(repo, game_of(k), cards)
    pages = (len(tab) + PAGE - 1) // PAGE
    taddr = BASE + len(cur)
    cave = free_cave(cur, clean, text_size, len(blob))
    b = bytearray(blob)
    if b[-20:-12] != struct.pack("<2I", 0xE7F000F0, 0xE7F000F1):
        raise Refused("cave tail markers missing")
    struct.pack_into("<2I", b, len(b) - 20, struct.unpack_from("<I", clean, fo)[0], enc_b(BASE + cave + len(b) - 16, f + 4))
    struct.pack_into("<3I", b, len(b) - 12, caller + 4, n, taddr)
    new = bytearray(cur) + tab + bytes(pages * PAGE - len(tab))
    new[cave:cave + len(b)] = b
    struct.pack_into("<I", new, fo, enc_b(f, BASE + cave))
    struct.pack_into("<I", aza, 0x3C, abss + pages * PAGE)
    struct.pack_into("<2I", luma, 0x34, dpages + pages, dsize + pages * PAGE)
    new = bytes(new)
    info = dict(key=k, counter="0x%X" % f, caller="0x%X" % caller, cave="0x%X" % (BASE + cave), cave_size=len(b), table="0x%X" % taddr,
                cards=n, table_pages=pages, flag_bits="%d..%d" % (BIT_BASE, BIT_BASE + n - 1),
                clean_code_sha1=hashlib.sha1(clean).hexdigest(), before_code_sha1=hashlib.sha1(cur).hexdigest(),
                code_sha1=hashlib.sha1(new).hexdigest(), code_size=len(new),
                azahar_bss="0x%X" % (abss + pages * PAGE), luma_data_size="0x%X" % (dsize + pages * PAGE))
    files = {"exefs/code.ips": ips_make_grow(clean, new), "exheader.bin.bps": bps_make(exh, bytes(aza)),
             "luma/exheader.bin.bps": bps_make(exh, bytes(luma))}
    return new, files, info


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--inputs", default=INPUTS)
    ap.add_argument("--keys", default=",".join(KEYS))
    ap.add_argument("--cards", default=os.path.join(HERE, "cards-usum.json"))
    ap.add_argument("--work", required=True)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args(argv)
    cards = json.load(open(a.cards))
    blob = assemble()
    os.makedirs(a.work, exist_ok=True)
    rep = []
    for k in a.keys.split(","):
        new, files, info = build(a.repo, a.inputs, k, cards, blob)
        open(os.path.join(a.work, k + ".pcevents.code.bin"), "wb").write(new)
        info["files"] = {}
        for rel, data in files.items():
            info["files"][rel] = hashlib.sha1(data).hexdigest()
            if not a.dry:
                open(os.path.join(tree_of(a.repo, k), rel), "wb").write(data)
        rep.append(info)
        print(k, info["counter"], info["caller"], info["cave"], info["table"], info["cards"], info["code_sha1"], flush=True)
    json.dump(rep, open(os.path.join(a.work, "pcevents7.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
