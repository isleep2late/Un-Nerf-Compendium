#!/usr/bin/env python3
import argparse
import hashlib
import json
import os
import shutil
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CAPS = os.path.dirname(HERE)
WORK = os.path.dirname(CAPS)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(WORK, "tools-q7"))
import sig
import bps

ENABLED = [
    "LEVEL255",
    "EVTOTAL",
]

Q7 = os.path.join(WORK, "out-q7")
Q7_VARIANT = "all"
ROMFS = os.path.join(CAPS, "romfs")
BASE = 0x100000
MAX_LEVEL = 255
EV_TOTAL_PATCHED = 0xFFFF
EV_TOTAL_RETAIL = 510

FAMILY = {"X": "A", "Y": "A", "X15": "A", "Y15": "A", "OR": "A", "AS": "A", "OR14": "A", "AS14": "A",
          "S": "B", "M": "B", "S12": "B", "M12": "B", "US": "B", "UM": "B", "US12": "B", "UM12": "B"}
GAME_OF = {"X15": "X", "Y15": "Y", "OR14": "OR", "AS14": "AS", "S12": "S", "M12": "M", "US12": "US", "UM12": "UM"}
NAMES = {"X": "Pokemon X", "Y": "Pokemon Y", "OR": "Pokemon Omega Ruby", "AS": "Pokemon Alpha Sapphire",
         "S": "Pokemon Sun", "M": "Pokemon Moon", "US": "Pokemon Ultra Sun", "UM": "Pokemon Ultra Moon"}
REF = {"A": "X", "B": "S"}
GROWTH = {"X": "a/2/1/7", "Y": "a/2/1/7", "OR": "a/1/9/4", "AS": "a/1/9/4",
          "S": "a/0/1/6", "M": "a/0/1/6", "US": "a/0/1/6", "UM": "a/0/1/6"}
BATTLE = {"A": "DllBattle.cro", "B": "Battle.cro"}

CODE_RULES = {
    "A": {
        "LEVEL255": [
            ("growth buffer size, current entry", 0x1124F0, "imm", 0x19C, 0x410, (6, 6)),
            ("growth buffer size, cache entries", 0x11EA7C, "imm", 0x19C, 0x410, (6, 6)),
            ("growth buffer clear", 0x12B6B8, "imm", 0x194, 0x400, (3, 3)),
            ("growth buffer copy", 0x17C5C0, "imm", 0x194, 0x400, (6, 6)),
            ("growth table read clamp", 0x17613C, "imm", 0x64, 0xFF, (6, 6)),
            ("growth table read clamp value", 0x176158, "imm", 0x64, 0xFF, (6, 6)),
            ("experience for level clamp", 0x167F98, "imm", 0x64, 0xFF, (3, 3)),
            ("experience for level clamp value", 0x167F9C, "imm", 0x64, 0xFF, (3, 3)),
            ("next level clamp", 0x167F64, "imm", 0x64, 0xFF, (3, 3)),
            ("next level clamp value", 0x167F6C, "imm", 0x64, 0xFF, (3, 3)),
            ("level from experience counter width", 0x168B64, "and2mov", None, None, (6, 6)),
            ("level from experience loop end", 0x168B68, "imm", 0x64, 0xFF, (6, 6)),
            ("experience maximum (set and add)", 0x39D714, "imm", 0x64, 0xFF, (6, 6)),
            ("add levels clamp", 0x39D758, "imm", 0x64, 0xFF, (6, 6)),
            ("add levels clamp value", 0x39D75C, "imm", 0x64, 0xFF, (6, 6)),
            ("party level change clamp", 0x34F0A8, "imm", 0x64, 0xFF, (6, 6)),
            ("party level change clamp value", 0x34F0AC, "imm", 0x64, 0xFF, (6, 6)),
            ("Rare Candy usable below the maximum", 0x43ECCC, "imm", 0x64, 0xFF, (6, 6)),
            ("Rare Candy level gain gate", 0x43DFB8, "imm", 0x64, 0xFF, (6, 6)),
        ],
        "EVTOTAL": [
            ("EV set total", 0x39CF6C, "lit", EV_TOTAL_RETAIL, EV_TOTAL_PATCHED, (6, 6)),
            ("EV item usable total", 0x43EF0C, "lit", EV_TOTAL_RETAIL, EV_TOTAL_PATCHED, (6, 6)),
            ("EV vitamin and wing total", 0x448BE4, "lit", EV_TOTAL_RETAIL, EV_TOTAL_PATCHED, (6, 6)),
            ("EV total in the Pokemon check", 0x1D594C, "lit", EV_TOTAL_RETAIL, EV_TOTAL_PATCHED, (6, 6)),
        ],
    },
    "B": {
        "LEVEL255": [
            ("growth buffer size, current entry", {"S": 0x314490, "S12": 0x3149DC}, "imm", 0x19C, 0x410, (6, 6)),
            ("growth buffer size, cache entries", 0x3154E4, "imm", 0x19C, 0x410, (6, 6)),
            ("growth file read size", {"S": 0x3168BC, "S12": 0x316FB0}, "imm", 0x194, 0x400, (6, 6)),
            ("growth buffer copy", 0x48FD1C, "imm", 0x194, 0x400, (6, 6)),
            ("growth table read clamp", 0x48FD38, "imm", 0x64, 0xFF, (6, 6)),
            ("growth table read clamp value", 0x48FD58, "imm", 0x64, 0xFF, (6, 6)),
            ("experience for level clamp", 0x31679C, "imm", 0x64, 0xFF, (3, 3)),
            ("experience for level clamp value", 0x3167A0, "imm", 0x64, 0xFF, (3, 3)),
            ("next level clamp", 0x316768, "imm", 0x64, 0xFF, (3, 3)),
            ("next level clamp value", 0x316770, "imm", 0x64, 0xFF, (3, 3)),
            ("level from experience counter width", 0x31B764, "and2mov", None, None, (6, 6)),
            ("level from experience loop end", 0x31B768, "imm", 0x64, 0xFF, (6, 6)),
            ("experience maximum (set)", 0x31D6FC, "imm", 0x64, 0xFF, (3, 3)),
            ("experience maximum (add levels)", 0x31D8B0, "imm", 0x64, 0xFF, (3, 3)),
            ("experience maximum (add levels, end)", 0x31D950, "imm", 0x64, 0xFF, (3, 3)),
            ("add levels clamp", 0x31D8F4, "imm", 0x64, 0xFF, (6, 6)),
            ("add levels clamp value", 0x31D8F8, "imm", 0x64, 0xFF, (6, 6)),
            ("party level change clamp", 0x313C94, "imm", 0x64, 0xFF, (6, 6)),
            ("party level change clamp value", 0x313C98, "imm", 0x64, 0xFF, (6, 6)),
            ("Rare Candy usable below the maximum", 0x42D520, "imm", 0x64, 0xFF, (6, 6)),
            ("Rare Candy level gain gate", 0x431A44, "imm", 0x64, 0xFF, (6, 6)),
        ],
        "EVTOTAL": [
            ("EV set total", 0x31CAB8, "lit", EV_TOTAL_RETAIL, EV_TOTAL_PATCHED, (6, 6)),
            ("EV item usable total", 0x42D734, "lit", EV_TOTAL_RETAIL, EV_TOTAL_PATCHED, (6, 6)),
            ("EV vitamin and wing total", 0x4368B8, "lit", EV_TOTAL_RETAIL, EV_TOTAL_PATCHED, (6, 6)),
        ],
    },
}

CRO_RULES = {
    "A": {
        "LEVEL255": [
            ("DllBattle.cro", "battle level-up loop", 0x726B8, "imm", 0x64, 0xFF),
            ("DllBattle.cro", "battle experience share (participants)", 0x64AA4, "imm", 0x64, 0xFF),
            ("DllBattle.cro", "battle experience share (Exp. Share)", 0x64D94, "imm", 0x64, 0xFF),
            ("DllBattle.cro", "battle experience message", 0x9DE8, "imm", 0x64, 0xFF),
        ],
        "EVTOTAL": [
            ("DllBattle.cro", "battle EV gain total", 0x706F8, "lit", EV_TOTAL_RETAIL, EV_TOTAL_PATCHED),
            ("DllField.cro", "field item EV total (every load of the 510 literal)", None, "alllit", EV_TOTAL_RETAIL, EV_TOTAL_PATCHED),
            ("DllSparringMenu.cro", "Super Training EV total (every load of the 510 literal)", None, "alllit", EV_TOTAL_RETAIL, EV_TOTAL_PATCHED),
        ],
    },
    "B": {
        "LEVEL255": [
            ("Battle.cro", "battle level-up loop", 0x8FCB8, "imm", 0x64, 0xFF),
            ("Battle.cro", "battle experience share (participants)", 0x154CC, "imm", 0x64, 0xFF),
            ("Battle.cro", "battle experience share (Exp. Share)", 0x15688, "imm", 0x64, 0xFF),
            ("Battle.cro", "battle experience message", 0xAF28, "imm", 0x64, 0xFF),
        ],
        "EVTOTAL": [
            ("Battle.cro", "battle EV gain total (every load of the 510 literal)", None, "alllit", EV_TOTAL_RETAIL, EV_TOTAL_PATCHED),
            ("Resort.cro", "Poke Pelago Isle Evelup EV total (every load of the 510 literal)", None, "alllit", EV_TOTAL_RETAIL, EV_TOTAL_PATCHED),
            ("StatusUpper.cro", "stat item screen EV total (every load of the 510 literal)", None, "alllit", EV_TOTAL_RETAIL, EV_TOTAL_PATCHED),
        ],
    },
}


class Refused(Exception):
    pass


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def u32(b, o):
    return struct.unpack_from("<I", b, o)[0]


def arm_imm(v):
    for rot in range(16):
        r = 2 * rot
        imm = ((v << r) | (v >> (32 - r))) & 0xFFFFFFFF if r else v
        if imm < 256:
            return (rot << 8) | imm
    raise Refused("%X is not an ARM immediate" % v)


def ips_records(patch):
    if patch[:5] != b"PATCH":
        raise Refused("not an IPS patch")
    recs = []
    i = 5
    while patch[i:i + 3] != b"EOF":
        off = int.from_bytes(patch[i:i + 3], "big")
        size = int.from_bytes(patch[i + 3:i + 5], "big")
        i += 5
        if size == 0:
            n = int.from_bytes(patch[i:i + 2], "big")
            recs.append((off, patch[i + 2:i + 3] * n))
            i += 3
        else:
            recs.append((off, patch[i:i + size]))
            i += size
    return recs


def ips_apply(src, patch):
    out = bytearray(src)
    for off, data in ips_records(patch):
        end = off + len(data)
        if end > len(out):
            out.extend(b"\0" * (end - len(out)))
        out[off:end] = data
    return bytes(out)


def ips_make(src, dst):
    if len(src) != len(dst):
        raise Refused("IPS needs equal sizes")
    recs = []
    i = 0
    n = len(src)
    while i < n:
        if src[i] == dst[i]:
            i += 1
            continue
        j = i
        while j < n and j - i < 0xFFFF:
            if dst[j] != src[j]:
                j += 1
                continue
            k = j
            while k < n and k - j < 6 and dst[k] == src[k]:
                k += 1
            if k < n and k - j < 6 and dst[k] != src[k] and k - i < 0xFFFF:
                j = k
                continue
            break
        start = i
        if start == 0x454F46:
            start -= 1
        recs.append((start, dst[start:j]))
        i = j
    out = bytearray(b"PATCH")
    for off, data in recs:
        if off > 0xFFFFFF:
            raise Refused("offset %X is beyond IPS range" % off)
        out += off.to_bytes(3, "big") + len(data).to_bytes(2, "big") + data
    out += b"EOF"
    if ips_apply(src, bytes(out)) != dst:
        raise Refused("IPS round trip failed")
    return bytes(out)


def apply_rows(data, rows, what, skipped=None):
    buf = bytearray(data)
    kept = []
    for r in rows:
        o = r["offset"]
        cur = bytes(buf[o:o + len(r["retail"])])
        if cur != r["retail"]:
            if r.get("lit") and u32(cur, 0) >= 6 * 252:
                if skipped is not None:
                    skipped.append(dict(what=r["label"], offset="0x%X" % o, value=u32(cur, 0)))
                continue
            raise Refused("%s site %X was already changed by an earlier patch" % (what, o))
        buf[o:o + len(r["patched"])] = r["patched"]
        kept.append(r)
    rows[:] = kept
    return bytes(buf)


def growth_formula(curve, n):
    c = n * n * n
    if curve in (0, 6, 7):
        return c
    if curve == 1:
        if n < 50:
            return c * (100 - n) // 50
        if n < 68:
            return c * (150 - n) // 100
        if n < 98:
            return c * ((1911 - 10 * n) // 3) // 500
        return c * (160 - min(n, 120)) // 100
    if curve == 2:
        if n < 15:
            return c * ((n + 1) // 3 + 24) // 50
        if n < 36:
            return c * (n + 14) // 50
        return c * (n // 2 + 32) // 50
    if curve == 3:
        return 6 * c // 5 - 15 * n * n + 100 * n - 140
    if curve == 4:
        return 4 * c // 5
    if curve == 5:
        return 5 * c // 4
    raise Refused("unknown growth curve %d" % curve)


def garc_parse(d):
    if d[:4] != b"CRAG":
        raise Refused("not a GARC")
    hsize = u32(d, 4)
    ver = struct.unpack_from("<H", d, 0xA)[0]
    data_off = u32(d, 0x10)
    o = hsize
    if d[o:o + 4] != b"OTAF":
        raise Refused("GARC without OTAF")
    count = struct.unpack_from("<H", d, o + 8)[0]
    o += u32(d, o + 4)
    if d[o:o + 4] != b"BTAF":
        raise Refused("GARC without BTAF")
    btaf = o
    files = []
    p = o + 12
    for _ in range(count):
        bits = u32(d, p)
        if bits != 1:
            raise Refused("GARC entry with %X sub-entries" % bits)
        s, e, ln = struct.unpack_from("<III", d, p + 4)
        files.append(d[data_off + s:data_off + s + ln])
        p += 16
    return dict(hsize=hsize, ver=ver, data_off=data_off, btaf=btaf, files=files, bmif=p)


def garc_build(orig, g, files):
    d = bytearray(orig[:g["data_off"]])
    data = bytearray()
    p = g["btaf"] + 12
    for f in files:
        s = len(data)
        data += f
        while len(data) % 4:
            data += b"\0"
        struct.pack_into("<IIII", d, p, 1, s, s + len(f), len(f))
        p += 16
    if d[g["bmif"]:g["bmif"] + 4] != b"BMIF":
        raise Refused("GARC BMIF not where expected")
    struct.pack_into("<I", d, g["bmif"] + 8, len(data))
    struct.pack_into("<I", d, 0x14, len(d) + len(data))
    big = max(len(f) for f in files)
    struct.pack_into("<I", d, 0x18, big)
    if g["ver"] == 0x0600:
        struct.pack_into("<I", d, 0x1C, big)
    return bytes(d + data)


def growth_garc(orig):
    g = garc_parse(orig)
    new = []
    for curve, f in enumerate(g["files"]):
        if len(f) != 404:
            raise Refused("growth file %d has %d bytes, expected 404" % (curve, len(f)))
        t = list(struct.unpack("<101I", f))
        for n in range(2, 101):
            if growth_formula(curve, n) != t[n]:
                raise Refused("growth curve %d level %d: formula %d, table %d" % (curve, n, growth_formula(curve, n), t[n]))
        t += [growth_formula(curve, n) for n in range(101, MAX_LEVEL + 1)]
        for n in range(2, MAX_LEVEL + 1):
            if not t[n] > t[n - 1]:
                raise Refused("growth curve %d is not increasing at level %d" % (curve, n))
            if t[n] > 0xFFFFFFFF:
                raise Refused("growth curve %d level %d does not fit 32 bits" % (curve, n))
        new.append(struct.pack("<%dI" % (MAX_LEVEL + 1), *t))
    out = garc_build(orig, g, new)
    chk = garc_parse(out)
    if [len(f) for f in chk["files"]] != [4 * (MAX_LEVEL + 1)] * len(new) or chk["files"] != new:
        raise Refused("rebuilt growth GARC does not read back")
    return out


def cro_code(d):
    co, cs = struct.unpack_from("<II", d, 0xB0)
    return co, co + cs


def ldr_literal(d, off, base):
    w = u32(d, off)
    if (w & 0x0F7F0000) != 0x051F0000:
        raise Refused("instruction at %X is not an ldr from pc" % (off + base))
    imm = w & 0xFFF
    t = off + 8 + (imm if w & 0x00800000 else -imm)
    return t


def all_literal_loads(d, lo, hi, value):
    lits = set()
    for off in range(lo, hi, 4):
        w = u32(d, off)
        if (w & 0x0F7F0000) == 0x051F0000:
            imm = w & 0xFFF
            t = off + 8 + (imm if w & 0x00800000 else -imm)
            if 0 <= t <= len(d) - 4 and t % 4 == 0 and u32(d, t) == value:
                lits.add(t)
    return sorted(lits)


def patch_one(buf, off, kind, old, new, base):
    w = u32(buf, off)
    if kind == "imm":
        if (w >> 25) & 7 != 1:
            raise Refused("instruction at %X is not an immediate data op (%08X)" % (off + base, w))
        if w & 0xFFF != arm_imm(old):
            raise Refused("instruction at %X has immediate field %03X, expected %03X" % (off + base, w & 0xFFF, arm_imm(old)))
        nw = (w & ~0xFFF) | arm_imm(new)
        struct.pack_into("<I", buf, off, nw)
        return [(off, struct.pack("<I", w), struct.pack("<I", nw))]
    if kind == "and2mov":
        if (w & 0x0FF00FFF) != 0x020000FF:
            raise Refused("instruction at %X is not and rd, rn, #0xff (%08X)" % (off + base, w))
        rd = (w >> 12) & 0xF
        rn = (w >> 16) & 0xF
        nw = (w & 0xF0000000) | 0x01A00000 | (rd << 12) | rn
        struct.pack_into("<I", buf, off, nw)
        return [(off, struct.pack("<I", w), struct.pack("<I", nw))]
    if kind == "lit":
        t = ldr_literal(buf, off, base)
        if u32(buf, t) != old:
            raise Refused("literal at %X is %X, expected %X" % (t + base, u32(buf, t), old))
        struct.pack_into("<I", buf, t, new)
        return [(t, struct.pack("<I", old), struct.pack("<I", new))]
    if kind == "litword":
        if u32(buf, off) != old:
            raise Refused("literal at %X is %X, expected %X" % (off + base, u32(buf, off), old))
        struct.pack_into("<I", buf, off, new)
        return [(off, struct.pack("<I", old), struct.pack("<I", new))]
    raise Refused("unknown patch kind " + kind)


def locate(ref, ref_off, target, win, lo, hi):
    tried = [win, (3, 3), (2, 4), (4, 2)]
    for b, a in tried:
        s = sig.make(ref, ref_off, b, a)
        n_ref = len(sig.find(ref, s, lo[0], hi[0]))
        hits = sig.find(target, s, lo[1], hi[1])
        if n_ref >= 1 and len(hits) == n_ref and hits:
            return hits
    raise Refused("site %X of the reference is not found exactly in this code" % ref_off)


class Ctx:
    def __init__(self):
        self.meta = json.load(open(os.path.join(WORK, "code-clean", "meta.json")))
        self.q2meta = json.load(open(os.path.join(WORK, "code-q2", "meta.json")))
        self.cache = {}

    def source_code(self, key):
        p = os.path.join(WORK, "code-clean", key + ".code.bin") if key in NAMES else os.path.join(WORK, "code-q2", key + ".code.bin")
        return open(p, "rb").read()

    def text_end(self, key):
        m = self.meta.get(key) or self.q2meta.get(key)
        return m["text"][1]

    def romfs_file(self, key, name):
        p = os.path.join(ROMFS, key, name)
        if os.path.exists(p):
            return p, key
        g = GAME_OF.get(key, key)
        p = os.path.join(ROMFS, g, name)
        if os.path.exists(p):
            return p, g
        raise Refused("%s: %s not extracted" % (key, name))


def code_changes(ctx, key, block, code):
    fam = FAMILY[key]
    tend = ctx.text_end(key)
    buf = bytearray(code)
    rows = []
    done = set()
    for label, addr, kind, old, new, win in CODE_RULES[fam][block]:
        refs = addr if isinstance(addr, dict) else {REF[fam]: addr}
        hits = None
        for refk, a in refs.items():
            try:
                hits = locate(ctx.source_code(refk), a - BASE, code, win, (0, 0), (ctx.text_end(refk), tend))
                break
            except Refused:
                continue
        if hits is None:
            raise Refused("%s: %s (%s) not found in this code" % (key, label, block))
        for h in hits:
            if h in done:
                continue
            done.add(h)
            for off, r, p in patch_one(buf, h, kind, old, new, BASE):
                rows.append(dict(label=label, offset=off, retail=r, patched=p, lit=kind in ("lit", "litword")))
    return bytes(buf), rows


def cro_changes(ctx, key, block, name, data):
    fam = FAMILY[key]
    buf = bytearray(data)
    rows = []
    lo, hi = cro_code(data)
    for cname, label, off, kind, old, new in CRO_RULES[fam][block]:
        if cname != name:
            continue
        if kind == "alllit":
            lits = all_literal_loads(buf, lo, hi, old)
            if not lits:
                raise Refused("%s: no load of %d in %s" % (key, old, name))
            for t in lits:
                for o, r, p in patch_one(buf, t, "litword", old, new, 0):
                    rows.append(dict(label=label, offset=o, retail=r, patched=p, lit=True))
            continue
        refp, _ = ctx.romfs_file(REF[fam], name)
        ref = open(refp, "rb").read()
        rlo, rhi = cro_code(ref)
        hits = locate(ref, off, data, (5, 5), (rlo, lo), (rhi, hi))
        for h in hits:
            for o, r, p in patch_one(buf, h, kind, old, new, 0):
                rows.append(dict(label=label, offset=o, retail=r, patched=p, lit=kind in ("lit", "litword")))
    return bytes(buf), rows


def cro_names(fam, blocks):
    names = []
    for b in blocks:
        for r in CRO_RULES[fam][b]:
            if r[0] not in names:
                names.append(r[0])
    return names


def apply_patch_file(src, path):
    p = open(path, "rb").read()
    if path.endswith(".ips"):
        return ips_apply(src, p)
    if path.endswith(".bps"):
        return bps.apply(src, p)
    raise Refused("unknown patch file " + path)


def build_variant(ctx, rec, blocks, out_root, sig_rows):
    key = rec["key"]
    tid = rec["titleId"]
    label = rec["label"]
    src_dir = os.path.join(WORK, rec["layeredfs"])
    dest = os.path.join(out_root, label, tid)
    if os.path.exists(dest):
        shutil.rmtree(dest)
    shutil.copytree(src_dir, dest)
    if not blocks:
        return dict(key=key, label=label, titleId=tid, blocks=[], files={}, note="copy of the q7 output, untouched")
    source = ctx.source_code(key)
    if sha1(source) != rec["base_code_sha1"]:
        raise Refused("%s: source code SHA-1 differs from the q7 manifest" % key)
    q7_ips = open(os.path.join(src_dir, "exefs", "code.ips"), "rb").read()
    q7_code = ips_apply(source, q7_ips)
    if sha1(q7_code) != rec["result_code_sha1"]:
        raise Refused("%s: q7 code.ips does not give the q7 result" % key)
    code = q7_code
    report = dict(key=key, label=label, titleId=tid, blocks=list(blocks), files={})
    for b in blocks:
        _, rows = code_changes(ctx, key, b, source)
        code = apply_rows(code, rows, "%s %s code" % (key, b), report.setdefault("already_lifted", []))
        for r in rows:
            sig_rows.append(dict(game=NAMES[GAME_OF.get(key, key)], revision=label, block=b, where="exefs/code.bin",
                                 offset="0x%X" % r["offset"], address="0x%X" % (r["offset"] + BASE),
                                 retail_hex=r["retail"].hex(), patched_hex=r["patched"].hex(), what=r["label"]))
    new_ips = ips_make(source, code)
    open(os.path.join(dest, "exefs", "code.ips"), "wb").write(new_ips)
    report["files"]["exefs/code.ips"] = sha1(new_ips)
    report["code_sha1"] = sha1(code)
    fam = FAMILY[key]
    for name in cro_names(fam, blocks):
        srcp, owner = ctx.romfs_file(key, name)
        clean = open(srcp, "rb").read()
        cur = clean
        existing = [os.path.join(dest, "romfs_ext", name + ext) for ext in (".ips", ".bps") if os.path.exists(os.path.join(dest, "romfs_ext", name + ext))]
        for e in existing:
            cur = apply_patch_file(clean, e)
        for b in blocks:
            _, rows = cro_changes(ctx, key, b, name, clean)
            cur = apply_rows(cur, rows, "%s %s %s" % (key, b, name), report.setdefault("already_lifted", []))
            for r in rows:
                sig_rows.append(dict(game=NAMES[GAME_OF.get(key, key)], revision=label, block=b, where="romfs/" + name,
                                     offset="0x%X" % r["offset"], address=None, retail_hex=r["retail"].hex(),
                                     patched_hex=r["patched"].hex(), what=r["label"], source_romfs=owner))
        for e in existing:
            os.remove(e)
        os.makedirs(os.path.join(dest, "romfs_ext"), exist_ok=True)
        ip = ips_make(clean, cur)
        open(os.path.join(dest, "romfs_ext", name + ".ips"), "wb").write(ip)
        report["files"]["romfs_ext/" + name + ".ips"] = sha1(ip)
    if "LEVEL255" in blocks:
        gpath = GROWTH[GAME_OF.get(key, key)]
        srcp, owner = ctx.romfs_file(key, gpath)
        clean = open(srcp, "rb").read()
        for ext in (".ips", ".bps"):
            if os.path.exists(os.path.join(dest, "romfs_ext", gpath + ext)):
                raise Refused("%s: the q7 build already patches %s" % (key, gpath))
        new = growth_garc(clean)
        plan = [(0, len(new), None, new)]
        bp = bps.make(clean, new, plan)
        if bps.apply(clean, bp) != new:
            raise Refused("growth BPS round trip failed")
        p = os.path.join(dest, "romfs_ext", gpath + ".bps")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "wb").write(bp)
        report["files"]["romfs_ext/" + gpath + ".bps"] = sha1(bp)
        sig_rows.append(dict(game=NAMES[GAME_OF.get(key, key)], revision=label, block="LEVEL255", where="romfs/" + gpath,
                             offset="0x14", address=None, retail_hex=clean[0x14:0x18].hex(), patched_hex=new[0x14:0x18].hex(),
                             what="growth GARC file size (8 curves of 256 levels)", source_romfs=owner))
        lvl101 = garc_parse(new)
        o = new.find(lvl101["files"][0][404:412])
        sig_rows.append(dict(game=NAMES[GAME_OF.get(key, key)], revision=label, block="LEVEL255", where="romfs/" + gpath,
                             offset="0x%X" % o, address=None, retail_hex="", patched_hex=new[o:o + 8].hex(),
                             what="Medium Fast experience for levels 101-102 (new data past the retail end)", source_romfs=owner))
    return report


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--blocks", default=None)
    ap.add_argument("--keys", default=None)
    ap.add_argument("--signatures", default=None)
    a = ap.parse_args(argv)
    blocks = ENABLED if a.blocks is None else [b for b in a.blocks.split(",") if b]
    for b in blocks:
        if b not in ("LEVEL255", "EVTOTAL"):
            raise SystemExit("unknown block " + b)
    man = json.load(open(os.path.join(Q7, "manifest.json")))
    recs = [r for r in man["built"] if r["variant"] == Q7_VARIANT and r["key"] in FAMILY]
    if a.keys:
        ks = a.keys.split(",")
        recs = [r for r in recs if r["key"] in ks]
    ctx = Ctx()
    os.makedirs(a.out, exist_ok=True)
    reports, refused, sig_rows = [], [], []
    for r in recs:
        try:
            rep = build_variant(ctx, r, blocks, a.out, sig_rows)
            reports.append(rep)
            print("%-5s %-5s %-18s built %s" % (r["key"], r["label"], ",".join(blocks) or "-", rep["files"].get("exefs/code.ips", "")[:12]))
        except Refused as e:
            refused.append(dict(key=r["key"], label=r["label"], reason=str(e)))
            print("%-5s %-5s REFUSED %s" % (r["key"], r["label"], e))
    json.dump(dict(tool="caps67", q7=Q7_VARIANT, blocks=blocks, built=reports, refused=refused), open(os.path.join(a.out, "caps-manifest.json"), "w"), indent=1)
    if a.signatures:
        json.dump(sig_rows, open(a.signatures, "w"), indent=1)
    return 1 if refused else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
