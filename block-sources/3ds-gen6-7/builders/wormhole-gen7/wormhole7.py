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
SEL = bytes.fromhex("180098e5080090e5010050e330508d020e00000a040050e3a0508d020b00000a030050e3435f8d020800000a020050e35e5f8d020500000a0030a0e30320a0e10310a0e10300a0e10000a0e130508de2")
LOOP = bytes.fromhex("014084e2090054e3d7ffff3a")
ENTRY = bytes.fromhex("f04f2de9")
ROW, OLD_ROWS, NEW_ROWS, GROUPS = 12, 9, 10, 4
TABLE_VA = 0x6ECA00
LIST_VA = 0x6ECC00
OTHER = {"US": "UM", "UM": "US", "US12": "UM12", "UM12": "US12"}


class Refused(Exception):
    pass


def assemble():
    with tempfile.TemporaryDirectory() as t:
        o, b = os.path.join(t, "p.o"), os.path.join(t, "p.bin")
        subprocess.run(["arm-none-eabi-as", "-march=armv6k", "-o", o, os.path.join(HERE, "pick7.s")], check=True)
        subprocess.run(["arm-none-eabi-objcopy", "-O", "binary", o, b], check=True)
        return open(b, "rb").read()


def locate(code):
    hits = []
    o = code.find(SEL)
    while o >= 0:
        hits.append(o)
        o = code.find(SEL, o + 1)
    if len(hits) != 1:
        raise Refused("picker: %d matches" % len(hits))
    s = hits[0]
    if code[s - 0x80:s - 0x7C] != ENTRY:
        raise Refused("picker entry not where expected")
    lp = code.find(LOOP, s, s + 0x200)
    if lp < 0:
        raise Refused("picker loop bound not found")
    lits = None
    for o in range(lp, lp + 0x80, 4):
        a, b, c, d = struct.unpack_from("<4I", code, o)
        if b == a + 0x6C and c == a + 0xD8 and d == a + 0x144:
            lits = (o, a)
            break
    if lits is None:
        raise Refused("picker table literals not found")
    return s, lp, lits[1]


def groups(code, table):
    out = []
    for g in range(GROUPS):
        rows = []
        for i in range(OLD_ROWS):
            r = code[table - BASE + g * 0x6C + i * ROW:table - BASE + g * 0x6C + (i + 1) * ROW]
            if struct.unpack_from("<H", r, 4)[0] == 0:
                break
            rows.append(r)
        out.append(rows)
    return out


def species(r):
    return struct.unpack_from("<H", r, 4)[0]


def union(own, other):
    seen = {species(r) for g in own for r in g}
    flags = {struct.unpack_from("<I", r, 0)[0] for g in own for r in g}
    new, added = [], []
    for g in range(GROUPS):
        rows = list(own[g])
        for r in other[g]:
            if species(r) in seen:
                continue
            if struct.unpack_from("<I", r, 0)[0] in flags:
                raise Refused("flag clash for species %d" % species(r))
            rows.append(r)
            seen.add(species(r))
            added.append(species(r))
        if len(rows) > NEW_ROWS:
            raise Refused("group %d has %d rows" % (g, len(rows)))
        new.append(rows)
    left = [species(r) for g in other for r in g if species(r) not in seen]
    if left:
        raise Refused("not placed: %s" % left)
    return new, added


def find_list(code, cave):
    for o in range(cave - BASE, cave - BASE + 0x200, 4):
        w = struct.unpack_from("<I", code, o)[0]
        if w & 0xFFFFF000 == 0xE28F1000:
            imm, rot = w & 0xFF, (w >> 8) & 0xF
            off = ((imm >> (2 * rot)) | (imm << (32 - 2 * rot))) & 0xFFFFFFFF
            la = o + 8 + off
            if code[o + 4:o + 8] == bytes.fromhex("b220d1e0"):
                ent = []
                p = la
                while True:
                    v = struct.unpack_from("<H", code, p)[0]
                    if v == 0:
                        break
                    ent.append(v)
                    p += 2
                return o, la, off, ent
    raise Refused("catch-every list not found")


def edit(k, clean, other_clean, cur, blob):
    s, lp, table = locate(clean)
    if cur[s:s + len(SEL)] != SEL or cur[lp:lp + len(LOOP)] != LOOP:
        raise Refused("%s: picker already patched" % k)
    s2, _lp2, table2 = locate(other_clean)
    own, other = groups(clean, table), groups(other_clean, table2)
    new, added = union(own, other)
    if len(cur) < LIST_VA - BASE + 0x100:
        raise Refused("%s: code image too short for the LIVE pages" % k)
    t0, l0 = TABLE_VA - BASE, LIST_VA - BASE
    if any(cur[t0 - 0x40:t0 + GROUPS * NEW_ROWS * ROW]) or any(cur[l0:l0 + 0x100]):
        raise Refused("%s: table area not free" % k)
    g = games7.G[(k[:2], "1.2" if k.endswith("12") else "1.0")]
    ao, la, off, ent = find_list(cur, g["cave"])
    if off >= 0x1000 or any(e in ent for e in added):
        raise Refused("%s: list layout" % k)
    out = bytearray(cur)
    tbl = bytearray(GROUPS * NEW_ROWS * ROW)
    for gi, rows in enumerate(new):
        for i, r in enumerate(rows):
            tbl[(gi * NEW_ROWS + i) * ROW:(gi * NEW_ROWS + i + 1) * ROW] = r
    out[t0:t0 + len(tbl)] = tbl
    b = bytearray(blob)
    if len(b) != len(SEL):
        raise Refused("selection block size %d" % len(b))
    struct.pack_into("<I", b, 48, TABLE_VA)
    out[s:s + len(b)] = b
    struct.pack_into("<I", out, lp + 4, 0xE354000A)
    lst = b"".join(struct.pack("<H", e) for e in ent + added) + b"\0\0"
    out[l0:l0 + len(lst)] = lst
    struct.pack_into("<I", out, ao, 0xE59F1000 | off)
    struct.pack_into("<I", out, la, LIST_VA)
    info = dict(picker="0x%X" % (BASE + s), loop="0x%X" % (BASE + lp), old_table="0x%X" % table, table="0x%X" % TABLE_VA,
                list="0x%X" % LIST_VA, list_ref="0x%X" % (BASE + ao), old_list="0x%X" % (BASE + la), added=added,
                groups=[[species(r) for r in rows] for rows in new], list_entries=ent + added)
    return bytes(out), info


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
        other_clean = PCE.clean_code(a.inputs, OTHER[k])
        p = os.path.join(tree, "exefs", "code.ips")
        cur = PCE.ips_apply_grow(clean, open(p, "rb").read())
        new, info = edit(k, clean, other_clean, cur, blob)
        ips = PCE.ips_make_grow(clean, new)
        if PCE.ips_apply_grow(clean, ips) != new:
            raise Refused("%s: IPS round trip" % k)
        info.update(key=k, code_sha1=hashlib.sha1(new).hexdigest(), ips_sha1=hashlib.sha1(ips).hexdigest())
        open(os.path.join(a.work, k + ".wormhole7.code.bin"), "wb").write(new)
        if not a.dry:
            open(p, "wb").write(ips)
        rep.append(info)
        print(k, info["added"], info["groups"], info["code_sha1"], flush=True)
    json.dump(rep, open(os.path.join(a.work, "wormhole7.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
