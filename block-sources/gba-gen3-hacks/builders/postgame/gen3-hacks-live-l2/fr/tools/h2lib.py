"""H2 (Gen 3 FireRed-family hacks): shared library. Script disassembler, map walker, function finder by
masked signature (retail pokefirered ELF), trainer table reader. Hack ROMs are read in place, never written."""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
H2 = os.path.dirname(HERE)
PG = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame"
R8B_TOOLS = os.path.join(PG, "gen3-hacks-r8b", "tools")
sys.path.insert(0, R8B_TOOLS)
import sigs  # noqa: E402
from sigs import caps  # noqa: E402
import hacklist  # noqa: E402

GBA = 0x08000000
FR = caps.GAMES["fr"]
_CMD = json.load(open(os.path.join(H2, "build", "cmdlen.json")))
LEN = {int(k, 16): v for k, v in _CMD["len"].items()}
NAME = {int(k, 16): v for k, v in _CMD["name"].items()}
for op in (0x39, 0x3A, 0x3B, 0x3D, 0x3E, 0x3F, 0x40, 0x41, 0xC4, 0xD1):
    LEN[op] = 8
LEN.update({0x3C: 3, 0x7D: 4, 0x7E: 2, 0x7F: 4, 0x80: 4, 0x81: 4, 0x82: 4, 0x83: 4, 0x84: 4, 0x85: 6, 0xBF: 6,
            0xC6: 4, 0xD4: 6, 0x4F: 7, 0x50: 9, 0x51: 3, 0x52: 5, 0x53: 3, 0x54: 5, 0x55: 3, 0x56: 5, 0x58: 3,
            0x59: 3, 0xA8: 6, 0xA9: 5})
NAME.update({0x50: "applymovementat", 0x52: "waitmovementat", 0x54: "removeobjectat", 0x56: "addobjectat"})
TB_NPTR = {0: 2, 1: 3, 2: 3, 3: 1, 4: 3, 5: 2, 6: 4, 7: 3, 8: 4, 9: 2}
# whole trainerbattle length by type: FR types 0-9, CFRU 10-16 (thirdparty/cfru/xse_commands.s)
TB_LEN = {0: 14, 1: 18, 2: 18, 3: 10, 4: 18, 5: 14, 6: 22, 7: 18, 8: 22, 9: 14, 10: 20, 11: 34, 12: 14, 13: 14, 14: 18,
          15: 10, 16: 34}
TB_CONT = {1: 14, 2: 14, 6: 18, 8: 18}      # type -> byte offset of the continue-script pointer
JUMPS = {0x04: 1, 0x05: 1, 0x06: 2, 0x07: 2}       # opcode -> byte offset of the pointer
ENDS = {0x02, 0x03, 0x05, 0x08, 0x0C, 0x0D}


def rd(p):
    return caps.rd(p)


def isptr(p, rom):
    return GBA <= p < GBA + len(rom)


def cmd_len(rom, o):
    op = rom[o]
    if op == 0x5C:
        return TB_LEN.get(rom[o + 1])
    return LEN.get(op)


def disasm_script(rom, start, limit=4000):
    """Linear walk through every reachable command from start (follows goto/call/branches). Returns
    list of (off, op, bytes) in visit order; unknown opcodes stop that path."""
    seen, out, todo = set(), [], [start]
    while todo and len(out) < limit:
        o = todo.pop()
        while 0 <= o < len(rom) and o not in seen:
            seen.add(o)
            op = rom[o]
            n = cmd_len(rom, o)
            if n is None or n <= 0:
                out.append((o, op, None))
                break
            out.append((o, op, bytes(rom[o:o + n])))
            if op in JUMPS:
                p = struct.unpack_from("<I", rom, o + JUMPS[op])[0]
                if isptr(p, rom):
                    todo.append(p - GBA)
            if op == 0x5C and rom[o + 1] in TB_CONT:
                sp = struct.unpack_from("<I", rom, o + TB_CONT[rom[o + 1]])[0]
                if isptr(sp, rom):
                    todo.append(sp - GBA)
            if op in ENDS:
                break
            o += n
    return out


# ------------------------------------------------------------------ retail functions found by signature
_ret = {}


def retail():
    if "r" not in _ret:
        clean = rd(FR["clean"])
        funcs = caps.disasm(FR["elf"], os.path.join(H2, "build", "fr.dis"))
        syms = caps.symbols(FR["elf"])
        _ret["r"] = (clean, {f["name"]: f for f in funcs}, syms)
    return _ret["r"]


def locate(rom, name, allow_moved=True):
    """hack ROM offset of retail function `name` by masked signature; None when not found or ambiguous."""
    clean, funcs, syms = retail()
    f = funcs.get(name)
    if f is None:
        raise KeyError(name)
    b, m = sigs.func_mask(clean, f)
    ra = (f["addr"] & ~1) - GBA
    hits = sigs.find_masked(rom, b, m, limit=4)
    if ra in hits:
        return ra
    if allow_moved and len(hits) == 1:
        return hits[0]
    return None


def lits(rom, off, name):
    """literal-pool words of the function at hack offset off, in the retail function's order."""
    clean, funcs, syms = retail()
    f = funcs[name]
    a0 = f["addr"] & ~1
    out = []
    for i in f["ins"]:
        if i["m"] == ".word":
            out.append(struct.unpack_from("<I", rom, off + (i["a"] - a0))[0])
    return out


def retail_lits(name):
    clean, funcs, syms = retail()
    f = funcs[name]
    return [struct.unpack_from("<I", clean, i["a"] - GBA)[0] for i in f["ins"] if i["m"] == ".word"]


def hack_lit(rom, name, retail_value):
    """the hack's value for the retail literal `retail_value` used by function `name`."""
    off = locate(rom, name)
    if off is None:
        return None
    rl, hl = retail_lits(name), lits(rom, off, name)
    vals = {h for r, h in zip(rl, hl) if r == retail_value}
    return vals.pop() if len(vals) == 1 else None


# ------------------------------------------------------------------ maps
def map_groups(rom):
    """(gMapGroups pointer, xor key) in the hack: from Overworld_GetMapHeaderByGroupAndId's literal, or (Unbound)
    from the hack's own replacement it jumps to (group pointers stored XOR a key)."""
    clean, funcs, syms = retail()
    v = hack_lit(rom, "Overworld_GetMapHeaderByGroupAndId", syms["gMapGroups"])
    if v:
        return v, 0
    a = (funcs["Overworld_GetMapHeaderByGroupAndId"]["addr"] & ~1) - GBA
    if rom[a:a + 4] == bytes.fromhex("004a1047"):
        fo = (struct.unpack_from("<I", rom, a + 4)[0] & ~1) - GBA
        if rom[fo:fo + 14] == bytes.fromhex("034b8000c258034b89005340c858"):
            return struct.unpack_from("<II", rom, fo + 0x10)
    return None, 0


def all_maps(rom, groups_ptr, max_groups=64, key=0):
    """[(group, num, header_off)] while pointers look valid."""
    if isinstance(groups_ptr, tuple):
        groups_ptr, key = groups_ptr
    out = []
    g0 = groups_ptr - GBA
    gptrs = []
    for g in range(max_groups):
        p = struct.unpack_from("<I", rom, g0 + 4 * g)[0] ^ key
        if not isptr(p, rom):
            break
        gptrs.append(p - GBA)
    for g, gp in enumerate(gptrs):
        end = min([x for x in gptrs + [g0] if x > gp] or [gp + 4 * 256])
        for n in range(256):
            if gp + 4 * n >= end:
                break
            h = struct.unpack_from("<I", rom, gp + 4 * n)[0]
            if not isptr(h, rom):
                break
            out.append((g, n, h - GBA))
    return out


def map_events(rom, hoff):
    """object, coord and bg events of a map header: dicts with script offsets."""
    ev = struct.unpack_from("<I", rom, hoff + 4)[0]
    scr = struct.unpack_from("<I", rom, hoff + 8)[0]
    res = {"objects": [], "coords": [], "bgs": [], "mapscripts": []}
    if isptr(ev, rom):
        e = ev - GBA
        no, nw, nc, nb = rom[e], rom[e + 1], rom[e + 2], rom[e + 3]
        po, pw, pc, pb = struct.unpack_from("<4I", rom, e + 4)
        if no and isptr(po, rom):
            for i in range(min(no, 64)):
                b = po - GBA + 24 * i
                lid, gfx, _, x, y, el, mt, rx, tr, trr, s, fl = struct.unpack_from("<BBBxhhBBBxHHIH", rom, b)
                res["objects"].append({"i": i, "localId": lid, "gfx": gfx, "x": x, "y": y, "trainerType": tr,
                                       "script": s - GBA if isptr(s, rom) else None, "flag": fl, "off": b})
        if nc and isptr(pc, rom):
            for i in range(min(nc, 64)):
                b = pc - GBA + 16 * i
                x, y, el, var, val, s = struct.unpack_from("<hhBxHHxxI", rom, b)
                res["coords"].append({"x": x, "y": y, "var": var, "val": val,
                                      "script": s - GBA if isptr(s, rom) else None})
        if nb and isptr(pb, rom):
            for i in range(min(nb, 64)):
                b = pb - GBA + 12 * i
                x, y, el, kind, s = struct.unpack_from("<hhBBxxI", rom, b)
                res["bgs"].append({"x": x, "y": y, "kind": kind, "script": s - GBA if (kind < 5 and isptr(s, rom)) else None})
    if isptr(scr, rom):
        o = scr - GBA
        for _ in range(16):
            t = rom[o]
            if t == 0:
                break
            p = struct.unpack_from("<I", rom, o + 1)[0]
            if not isptr(p, rom):
                break
            if t in (2, 4):  # table of (var, val, script)
                q = p - GBA
                for _ in range(16):
                    var = struct.unpack_from("<H", rom, q)[0]
                    if var == 0:
                        break
                    sp = struct.unpack_from("<I", rom, q + 4)[0]
                    if isptr(sp, rom):
                        res["mapscripts"].append({"type": t, "var": var, "script": sp - GBA})
                    q += 8
            else:
                res["mapscripts"].append({"type": t, "script": p - GBA})
            o += 5
    return res


def every_script(rom, maps):
    """yield (group, num, kind, entry, script_entry_off) for every script entry in every map."""
    for g, n, h in maps:
        try:
            ev = map_events(rom, h)
        except struct.error:
            continue
        for k in ("objects", "coords", "bgs", "mapscripts"):
            for e in ev[k]:
                if e.get("script") is not None:
                    yield g, n, k, e, e["script"]


# ------------------------------------------------------------------ text
CHARMAP = {}
for i, c in enumerate(" ÀÁÂÇÈÉÊËÌ"):
    CHARMAP[i] = c
for i in range(26):
    CHARMAP[0xBB + i] = chr(65 + i)
    CHARMAP[0xD5 + i] = chr(97 + i)
for i in range(10):
    CHARMAP[0xA1 + i] = chr(48 + i)
CHARMAP.update({0xAB: "!", 0xAC: "?", 0xAD: ".", 0xAE: "-", 0xB0: "…", 0xB1: "“", 0xB2: "”", 0xB3: "‘", 0xB4: "'",
                0xB8: ",", 0xBA: "/", 0xF0: ":", 0x1B: "é", 0xFE: "\n", 0xFA: "\n", 0xFB: "\n\n", 0x00: " ", 0x5C: "(", 0x5D: ")"})
CHARMAP[0x00] = " "


def gtext(rom, o, n=200):
    s = []
    for k in range(n):
        b = rom[o + k]
        if b == 0xFF:
            break
        if b == 0xFC:
            s.append("{%02X}" % rom[o + k + 1])
            continue
        s.append(CHARMAP.get(b, "{%02X}" % b))
    return "".join(s)


def gencode(s):
    rev = {v: k for k, v in CHARMAP.items() if len(v) == 1}
    rev[" "] = 0x00
    rev["\n"] = 0xFE
    out = bytearray()
    for ch in s:
        out.append(rev[ch])
    return bytes(out) + b"\xff"


def hacks_fr():
    return [h for h in hacklist.HACKS if h["base"] == "fr"]


# ------------------------------------------------------------------ trainers
TRAINERS = 0x0823EAC8
CLASSNAMES = 0x0823E558


def trainers(rom, maxn=2000):
    out = []
    base = TRAINERS - GBA
    for i in range(maxn):
        b = base + 40 * i
        pf, cls, mus, pic = rom[b:b + 4]
        name = gtext(rom, b + 4, 12)
        items = struct.unpack_from("<4H", rom, b + 16)
        dbl, ai, psz, party = struct.unpack_from("<IIII", rom, b + 24)
        if i > 0 and not (isptr(party, rom) and 0 < (psz & 0xFF) <= 6):
            if i > 900 or not isptr(party, rom):
                break
        out.append({"id": i, "flags": pf, "cls": cls, "pic": pic, "name": name.strip(), "items": items, "double": dbl,
                    "ai": ai, "size": psz & 0xFF, "party": party - GBA if isptr(party, rom) else None, "off": b})
    return out


def class_name(rom, cls):
    return gtext(rom, CLASSNAMES - GBA + 13 * cls, 13).strip()


def party_species(rom, t):
    """species of a trainer's party (vanilla layouts: 8 or 16 bytes per mon by partyFlags)."""
    if t["party"] is None:
        return []
    sz = 16 if t["flags"] & 1 else 8
    out = []
    for k in range(t["size"]):
        b = t["party"] + sz * k
        lvl, sp = struct.unpack_from("<xxHH", rom, b)[0], struct.unpack_from("<H", rom, b + 4)[0]
        out.append((sp, lvl))
    return out


# ------------------------------------------------------------------ callable retail functions in a hack
def redirect(rom, a):
    """entry rewritten as ldr rX,[pc,#k]; bx rX (CFRU/Unbound function rewrite): the target, else None."""
    h0, h1 = struct.unpack_from("<HH", rom, a)
    if (h0 & 0xF800) == 0x4800 and (h1 & 0xFF87) == 0x4700 and ((h1 >> 3) & 7) == ((h0 >> 8) & 7):
        lit = ((a + 4) & ~3) + (h0 & 0xFF) * 4
        return struct.unpack_from("<I", rom, lit)[0]
    return None


def resolve_fn(rom, name):
    """(hack offset or None, how): the retail function by signature, or its rewritten entry (still callable)."""
    clean, funcs, syms = retail()
    ra = (funcs[name]["addr"] & ~1) - GBA
    off = locate(rom, name)
    if off is not None:
        return off, "signature" + ("" if off == ra else " (moved)")
    r = redirect(rom, ra)
    if r is not None:
        return ra, "entry redirect -> 0x%08X" % r
    return None, "not found"


# ------------------------------------------------------------------ map graph (warps, connections, script warps)
def map_links(rom, hoff):
    links = set()
    ev = struct.unpack_from("<I", rom, hoff + 4)[0]
    if isptr(ev, rom):
        e = ev - GBA
        nw = rom[e + 1]
        pw = struct.unpack_from("<I", rom, e + 8)[0]
        if nw and isptr(pw, rom):
            for i in range(min(nw, 64)):
                b = pw - GBA + 8 * i
                mn, mg = rom[b + 6], rom[b + 7]
                links.add((mg, mn))
    con = struct.unpack_from("<I", rom, hoff + 12)[0]
    if isptr(con, rom):
        c = con - GBA
        n, p = struct.unpack_from("<II", rom, c)
        if isptr(p, rom) and n < 16:
            for i in range(n):
                b = p - GBA + 12 * i
                mg, mn = rom[b + 8], rom[b + 9]
                links.add((mg, mn))
    return links


def heal_maps(rom, n=64):
    """maps of the heal locations (fly / whiteout targets) from GetHealLocationIndexFromMapGroupAndNum's literal."""
    p = hack_lit(rom, "GetHealLocationIndexFromMapGroupAndNum", 0x083EEBF8)
    if not p:
        clean, funcs, syms = retail()
        f = funcs["GetHealLocationIndexFromMapGroupAndNum"]
        lit = [i["a"] for i in f["ins"] if i["m"] == ".word"][0] - GBA
        w = struct.unpack_from("<I", rom, lit)[0]
        p = w if isptr(w, rom) else None
    out = set()
    if not p:
        return out
    o = p - GBA
    for i in range(n):
        g, m = rom[o + 8 * i], rom[o + 8 * i + 1]
        if g == 0xFF or (g == 0 and m == 0 and i):
            break
        out.add((g, m))
    return out


def reachable(rom, maps, start):
    idx = {(g, n): h for g, n, h in maps}
    script_links = {}
    for g, n, k, e, s in every_script(rom, maps):
        for o, op, b in disasm_script(rom, s, limit=600):
            if b and op in (0x39, 0x3A, 0x3B, 0x3D, 0x3E, 0x3F, 0xC4, 0xD1, 0x3C):
                script_links.setdefault((g, n), set()).add((b[1], b[2]))
    seen, todo = set(), [start] + sorted(heal_maps(rom))
    while todo:
        m = todo.pop()
        if m in seen or m not in idx:
            continue
        seen.add(m)
        todo += list(map_links(rom, idx[m]) | script_links.get(m, set()))
    return seen


def species_names(rom):
    clean, funcs, syms = retail()
    from collections import Counter
    c = Counter()
    for n in [n for n in funcs if syms["gSpeciesNames"] in retail_lits(n)]:
        v = hack_lit(rom, n, syms["gSpeciesNames"])
        if v:
            c[v] += 1
    p = c.most_common(1)[0][0] if c else syms["gSpeciesNames"]
    return lambda sp: gtext(rom, p - GBA + 11 * sp, 11).strip()


def base_stats_ptr(rom):
    clean, funcs, syms = retail()
    from collections import Counter
    c = Counter()
    for n in [n for n in funcs if syms["gSpeciesInfo"] in retail_lits(n)]:
        v = hack_lit(rom, n, syms["gSpeciesInfo"])
        if v:
            c[v] += 1
    return c.most_common(1)[0][0]


def species_types(rom, bs, sp):
    o = bs - GBA + 28 * sp
    return rom[o + 6], rom[o + 7]
