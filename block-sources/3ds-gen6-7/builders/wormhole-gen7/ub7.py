#!/usr/bin/env python3
import argparse, hashlib, json, os, struct, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDERS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(BUILDERS, "postgame", "gen67", "tools-q7"))
sys.path.insert(0, os.path.join(BUILDERS, "takeall-gen7"))
sys.path.insert(0, os.path.join(BUILDERS, "pcevents-gen7"))
sys.path.insert(0, os.path.join(BUILDERS, "exclusives-gen7"))
import pcevents7 as PCE
import games7

BASE = 0x100000
SITE = bytes.fromhex("40108de2182096e5001191e7800080e0101082e5")
WORLDS = {"US": (330, 329), "UM": (328, 327)}
UB = {"US": (794, 798), "UM": (795, 797)}
OTHER = {"US": "UM", "UM": "US"}
LIST_VA = 0x6ECC00


class Refused(Exception):
    pass


def assemble():
    with tempfile.TemporaryDirectory() as t:
        o, b = os.path.join(t, "u.o"), os.path.join(t, "u.bin")
        subprocess.run(["arm-none-eabi-as", "-march=armv6k", "-o", o, os.path.join(HERE, "ub7.s")], check=True)
        subprocess.run(["arm-none-eabi-objcopy", "-O", "binary", o, b], check=True)
        return open(b, "rb").read()


def enc_bl(src, dst):
    return 0xEB000000 | (((dst - src - 8) >> 2) & 0xFFFFFF)


def unique(code, pat, what, limit=None):
    hits = []
    o = code.find(pat)
    while o >= 0 and (limit is None or o < limit):
        hits.append(o)
        o = code.find(pat, o + 1)
    if len(hits) != 1:
        raise Refused("%s: %d matches" % (what, len(hits)))
    return hits[0]


def edit(k, clean, cur, text_size, blob):
    g = k[:2]
    a, b = WORLDS[g]
    oa, ob = WORLDS[OTHER[g]]
    unique(clean, struct.pack("<5I", 321, a, 326, b, 331), "%s world table" % k)
    s = unique(clean, SITE, "%s world store" % k, text_size) + len(SITE) - 4
    if cur[s:s + 4] != clean[s:s + 4]:
        raise Refused("%s: world store already patched" % k)
    gg = games7.G[(g, "1.2" if k.endswith("12") else "1.0")]
    ref = None
    for o in range(gg["cave"] - BASE, gg["cave"] - BASE + 0x200, 4):
        w = struct.unpack_from("<I", cur, o)[0]
        if w & 0xFFFFF000 == 0xE59F1000 and cur[o + 4:o + 8] == bytes.fromhex("b220d1e0"):
            ref = o
            break
    if ref is None or struct.unpack_from("<I", cur, ref + 8 + (struct.unpack_from("<I", cur, ref)[0] & 0xFFF))[0] != LIST_VA:
        raise Refused("%s: catch-every list is not at 0x%X (run wormhole7.py first)" % (k, LIST_VA))
    lo = LIST_VA - BASE
    ent = []
    while struct.unpack_from("<H", cur, lo + 2 * len(ent))[0]:
        ent.append(struct.unpack_from("<H", cur, lo + 2 * len(ent))[0])
    add = [x for x in UB[OTHER[g]] if x not in ent]
    if len(add) != 2 or any(cur[lo + 2 * len(ent):lo + 2 * len(ent) + 8]):
        raise Refused("%s: list space" % k)
    cave = PCE.free_cave(cur, clean, text_size, len(blob))
    bb = bytearray(blob)
    struct.pack_into("<4I", bb, len(bb) - 16, a, oa, b, ob)
    out = bytearray(cur)
    out[cave:cave + len(bb)] = bb
    struct.pack_into("<I", out, s, enc_bl(BASE + s, BASE + cave))
    for i, x in enumerate(add):
        struct.pack_into("<H", out, lo + 2 * (len(ent) + i), x)
    return bytes(out), dict(site="0x%X" % (BASE + s), cave="0x%X" % (BASE + cave), cave_size=len(bb), worlds=[a, oa, b, ob],
                            added=add, list_entries=ent + add)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--inputs", default=PCE.INPUTS)
    ap.add_argument("--work", required=True)
    ap.add_argument("--keys", default=",".join(PCE.KEYS))
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args(argv)
    blob = assemble()
    os.makedirs(a.work, exist_ok=True)
    rep = []
    for k in a.keys.split(","):
        tree = PCE.tree_of(a.repo, k)
        clean = PCE.clean_code(a.inputs, k)
        text_size = struct.unpack_from("<I", PCE.clean_exh(a.inputs, k), 0x18)[0]
        p = os.path.join(tree, "exefs", "code.ips")
        cur = PCE.ips_apply_grow(clean, open(p, "rb").read())
        new, info = edit(k, clean, cur, text_size, blob)
        ips = PCE.ips_make_grow(clean, new)
        if PCE.ips_apply_grow(clean, ips) != new:
            raise Refused("%s: IPS round trip" % k)
        info.update(key=k, code_sha1=hashlib.sha1(new).hexdigest(), ips_sha1=hashlib.sha1(ips).hexdigest())
        open(os.path.join(a.work, k + ".ub7.code.bin"), "wb").write(new)
        if not a.dry:
            open(p, "wb").write(ips)
        rep.append(info)
        print(k, info["site"], info["cave"], info["worlds"], info["added"], info["code_sha1"], flush=True)
    json.dump(rep, open(os.path.join(a.work, "ub7.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
