"""UNTESTED DRAFT. Lane X2: Emerald script commands for H2's disassembler and map walker (gen3-hacks-h2/tools/h2lib.py,
imported read-only). Command lengths: pokeemerald asm/macros/event.inc (build/cmdlen_em.json from gen_cmdlen_em.py),
H2's fixed lengths for the commands whose macros are conditional, and the Emerald-only commands 0xD3-0xE2 by hand
from the same event.inc. The map table is gMapGroups from the hack's refsym table."""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-h2/tools")
import h2lib as L  # noqa: E402

_em = json.load(open(os.path.join(os.path.dirname(HERE), "build", "cmdlen_em.json")))
for _k, _v in _em["len"].items():
    if _k not in _em["cond"]:
        L.LEN[int(_k, 16)] = _v
        L.NAME[int(_k, 16)] = _em["name"][_k]
L.LEN.update({0x16: 5, 0x19: 5, 0x25: 3, 0x26: 5, 0x27: 1, 0x4F: 7, 0x51: 3, 0x53: 3, 0x55: 3, 0x58: 3, 0x59: 3,
              0x7D: 4, 0x7E: 2, 0x7F: 4, 0x80: 4, 0x81: 4, 0x82: 4, 0x83: 4, 0x84: 4, 0x85: 6, 0xBF: 6, 0xC6: 4,
              0xA8: 6, 0xA9: 5,
              0xD3: 3, 0xD4: 1, 0xD5: 3, 0xD6: 1, 0xD7: 8, 0xD8: 1, 0xD9: 1, 0xDA: 1, 0xDB: 5, 0xDC: 2, 0xDD: 4,
              0xDE: 4, 0xDF: 5, 0xE0: 8, 0xE1: 4, 0xE2: 6})
for _op in (0x39, 0x3A, 0x3B, 0x3D, 0x3E, 0x3F, 0x40, 0x41, 0xC4, 0xD1):
    L.LEN[_op] = 8
L.LEN[0x3C] = 3
GBA = L.GBA
disasm = L.disasm_script
map_events = L.map_events


# script commands a hack added past 0xE2 (lengths read from the hack's own scripts: Super MarioMon's 0xE3 takes one
# pointer, 0 or a text address, before every message of the Mario cast; the others are read the same way from the
# commands that follow each use in the hack's map scripts)
EXTRA = {"super-mariomon": {0xE3: 5, 0xE4: 4, 0xE5: 1, 0xE6: 1, 0xE7: 1, 0xE8: 3, 0xE9: 6, 0xEA: 2, 0xEE: 7},
         "lazarus": {0xE4: 7, 0xE5: 5, 0xE6: 4, 0xE7: 4, 0xE8: 3, 0xEB: 4, 0xEC: 4},
         "inclement": {0xE3: 3, 0xE4: 3}, "tre-johto": {0xE3: 3, 0xEA: 3}, "seaglass": {0xE4: 3}}
_BASE = dict(L.LEN)


def setup(key):
    L.LEN.clear()
    L.LEN.update(_BASE)
    L.LEN.update(EXTRA.get(key, {}))
    L.TB_LEN.update({9: 14, 10: 14, 11: 14})   # Emerald: PYRAMID, SET_TRAINER_A/B take two pointers (not CFRU's types)


def maps(hd):
    g = hd.sym("gMapGroups") or int(hd.rs["gMapGroups"]["addr"], 16)
    return L.all_maps(hd.rom, g)


def every_script(rom, mp):
    return L.every_script(rom, mp)


def u16(b, o):
    return struct.unpack_from("<H", b, o)[0]


def flags_set(rom, start, limit=160):
    """setflag values met on every path from start (command-aware, follows goto/call/branches)."""
    out = []
    for o, op, b in disasm(rom, start, limit=limit):
        if b and op == 0x29:
            out.append((u16(b, 1), o))
    return out


def heal_maps(hd):
    """maps of the hack's heal locations (sHealLocations from refsym): records of 8 bytes (expansion) or 6 (retail)."""
    s = hd.rs.get("sHealLocations") or {}
    if not s.get("addr"):
        return set()
    o = int(s["addr"], 16) - GBA
    best = set()
    for st in (8, 6):
        out = set()
        for i in range(64):
            g, m = hd.rom[o + st * i], hd.rom[o + st * i + 1]
            if g > 60 or m > 200 or (i and g == 0 and m == 0):
                break
            out.add((g, m))
        if len(out) > len(best):
            best = out
    return best


SCRIPT_WARPS = (0x39, 0x3A, 0x3B, 0x3D, 0x3E, 0x3F, 0xC4, 0xD1, 0x3C, 0xE0, 0xD7)


def reachable(hd, mp):
    """maps reached from the heal-location maps through warps, connections and script warps (H2's walk)."""
    rom = hd.rom
    idx = {(g, n): h for g, n, h in mp}
    links = {}
    for g, n, k, e, s in every_script(rom, mp):
        for o, op, b in disasm(rom, s, limit=600):
            if b and op in SCRIPT_WARPS and len(b) >= 3:
                links.setdefault((g, n), set()).add((b[1], b[2]))
    seen, todo = set(), sorted(heal_maps(hd))
    while todo:
        m = todo.pop()
        if m in seen or m not in idx:
            continue
        seen.add(m)
        try:
            todo += list(L.map_links(rom, idx[m]) | links.get(m, set()))
        except struct.error:
            pass
    return seen


def reached_offsets(hd, mp, maps_ok):
    """every script command offset met from the event scripts of the given maps -> (group, num)."""
    out = {}
    for g, n, k, e, s in every_script(hd.rom, mp):
        if (g, n) in maps_ok:
            for o, op, b in disasm(hd.rom, s, limit=1500):
                out.setdefault(o, (g, n))
    return out


# ------------------------------------------------------------------ expansion givemon (callnative ScrCmd_createmon)
CREATEMON = {}


def find_createmon(rom):
    """ScrCmd_createmon: the callnative target whose arguments read as (side 0, slot 6, species, level 1..100, flags)."""
    import collections
    import re
    c = collections.Counter()
    for m in re.finditer(rb"\x23(....)\x00\x06", rom, re.S):
        p = struct.unpack("<I", m.group(1))[0]
        lvl = struct.unpack_from("<H", rom, m.start() + 9)[0]
        fl = struct.unpack_from("<I", rom, m.start() + 11)[0]
        if p & 1 and GBA <= p < GBA + len(rom) and 0 < lvl <= 100 and fl < (1 << 24):
            c[p] += 1
    if c:
        p, n = c.most_common(1)[0]
        if n >= 3:
            return p
    return None


_cmd_len0 = L.cmd_len


def _cmd_len(rom, o):
    if rom[o] == 0x23 and CREATEMON.get("addr") and struct.unpack_from("<I", rom, o + 1)[0] == CREATEMON["addr"]:
        fl = struct.unpack_from("<I", rom, o + 11)[0]
        return 15 + 2 * bin(fl & 0xFFFFFF).count("1")
    return _cmd_len0(rom, o)


L.cmd_len = _cmd_len


def setup_rom(rom):
    CREATEMON["addr"] = find_createmon(rom)


def givemon_of(rom, o, op, b):
    """(species, level, kind) for a givemon command or a createmon callnative; else None."""
    if op == 0x79 and b and len(b) >= 4:
        return struct.unpack_from("<H", b, 1)[0], b[3], "givemon"
    if op == 0x23 and CREATEMON.get("addr") and b and struct.unpack_from("<I", b, 1)[0] == CREATEMON["addr"]:
        return struct.unpack_from("<H", b, 7)[0], struct.unpack_from("<H", b, 9)[0], "createmon"
    return None


def special_ids(hd, names):
    """special id of each named function: its index in the hack's own gSpecials table (the run of code pointers
    that holds the function's address)."""
    rom = hd.rom
    out = {}
    addrs = {n: hd.sym(n) or (int(hd.rs[n]["addr"], 16) if hd.rs.get(n, {}).get("addr") else None) for n in names}
    anchor = None
    for n, a in addrs.items():
        if a:
            w = struct.pack("<I", a | 1)
            p = rom.find(w)
            while p >= 0 and p % 4:
                p = rom.find(w, p + 1)
            if p >= 0:
                anchor = p
                break
    if anchor is None:
        return out
    base = anchor
    while base >= 4:
        v = struct.unpack_from("<I", rom, base - 4)[0]
        if not (v & 1 and GBA <= v < GBA + 0x1000000):
            break
        base -= 4
    end = anchor
    while end + 4 < len(rom):
        v = struct.unpack_from("<I", rom, end + 4)[0]
        if not (v & 1 and GBA <= v < GBA + 0x1000000):
            break
        end += 4
    for n, a in addrs.items():
        if a:
            w = struct.pack("<I", a | 1)
            p = rom.find(w, base, end + 4)
            while p >= 0 and p % 4:
                p = rom.find(w, p + 1, end + 4)
            if p >= 0:
                out[n] = (p - base) // 4
    out["_table"] = GBA + base
    return out
