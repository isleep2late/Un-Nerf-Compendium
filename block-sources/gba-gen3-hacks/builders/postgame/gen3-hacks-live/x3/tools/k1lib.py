"""UNTESTED DRAFT (lane K1). Script reading for Heart & Soul, SoulGold GBA and Elite Redux: lane H2's disassembler and
map walker (gen3-hacks-h2/tools/h2lib.py, read-only) with each hack's own command lengths (build/cmdlen_<tree>.json from
k1cmd.py), the expansion createmon callnative (lane X2's reading) and the 1.15 fixed trainerbattle."""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-h2/tools")
import h2lib as L  # noqa: E402

GBA = L.GBA
TREE = {"heart-and-soul": "heart-and-soul-2.0.6", "soulgold-gba": "expansion-1.15.2", "elite-redux": "elite-redux"}
FIXED = {0x16: 5, 0x19: 5, 0x23: 5, 0x24: 5, 0x4F: 7, 0x51: 3, 0x53: 3, 0x55: 3, 0x58: 3, 0x59: 3, 0x7D: 4, 0x7E: 2,
         0x7F: 4, 0x80: 4, 0x81: 4, 0x82: 4, 0x83: 4, 0x84: 4, 0x85: 6, 0xBF: 6, 0xC6: 4, 0xA8: 6, 0xA9: 5, 0x3C: 3,
         0x50: 9, 0x52: 5, 0x54: 5, 0x56: 5, 0xD7: 8, 0xE0: 8}
for _op in (0x39, 0x3A, 0x3B, 0x3D, 0x3E, 0x3F, 0x40, 0x41, 0xC4, 0xD1):
    FIXED[_op] = 8
PER = {"heart-and-soul": {0xF0: 4, 0xDD: 4, 0xDE: 4, 0xE1: 4, 0xE2: 6, 0x79: 1},
       "soulgold-gba": {0xDD: 4, 0xDE: 4, 0xE1: 4, 0xE2: 6, 0x79: 1},
       "elite-redux": {0xE7: 30, 0xA8: 2, 0xA9: 2, 0xD1: 8, 0xE0: 5}}
ST = {"key": None, "createmon": None, "e115": True}
_len0 = L.cmd_len


def setup(key, rom):
    js = json.load(open(os.path.join(ROOT, "build", "cmdlen_%s.json" % TREE[key])))
    L.LEN.clear()
    L.LEN.update({int(k, 16): v for k, v in js["len"].items() if k not in js["cond"]})
    L.LEN.update(FIXED)
    L.LEN.update(PER[key])
    L.NAME.clear()
    L.NAME.update({int(k, 16): v for k, v in js["name"].items()})
    ST.update(key=key, e115=key != "elite-redux", createmon=find_createmon(rom))
    if ST["e115"]:
        L.TB_CONT.clear()
    else:
        L.TB_LEN.update({9: 14, 10: 14, 11: 14})
    L.cmd_len = cmd_len


def find_createmon(rom):
    import collections
    import re
    c = collections.Counter()
    for m in re.finditer(rb"\x23(....)\x00\x06", rom, re.S):
        p = struct.unpack("<I", m.group(1))[0]
        lvl = struct.unpack_from("<H", rom, m.start() + 9)[0]
        fl = struct.unpack_from("<I", rom, m.start() + 11)[0]
        if p & 1 and GBA <= p < GBA + 0x4000000 and 0 < lvl <= 100 and fl < (1 << 25):   # + ROM_SIZE: requests_effects
            c[p] += 1
    if c:
        p, n = c.most_common(1)[0]
        if n >= 3:
            return p
    return None


def cmd_len(rom, o):
    op = rom[o]
    if op == 0x23 and ST["createmon"] and struct.unpack_from("<I", rom, o + 1)[0] == ST["createmon"]:
        fl = struct.unpack_from("<I", rom, o + 11)[0]
        return 15 + 2 * bin(fl & 0x1FFFFFF).count("1")
    if op == 0x5C and ST["e115"]:
        return 41
    return _len0(rom, o)


def givemon_of(rom, o, op, b):
    """(species, level, kind) of a give command: expansion createmon callnative, or the legacy givemon (ER)."""
    if op == 0x79 and not ST["e115"] and b and len(b) >= 5:
        return struct.unpack_from("<H", b, 1)[0], struct.unpack_from("<H", b, 3)[0], "givemon"
    if op == 0x23 and ST["createmon"] and b and struct.unpack_from("<I", b, 1)[0] == ST["createmon"]:
        return struct.unpack_from("<H", b, 7)[0], struct.unpack_from("<H", b, 9)[0], "createmon"
    return None


def maps(rom, groups_addr):
    return L.all_maps(rom, groups_addr)


disasm = L.disasm_script
map_events = L.map_events
every_script = L.every_script
