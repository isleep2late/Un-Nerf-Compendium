#!/usr/bin/env python3
# UNTESTED DRAFT (2026-12-02, lane Z1-gen6-7-live copy of live-w4: LIVE placed (z1/livez1.py) and default, POOL variant, Gen 6 trainer-id clamp rows; lane W4-gen6-7: LIVE/POOL switch + Gen 7 trainer-id clamp rows; lane D5-gen6-7; REMATCH for Gen 7 added by lane E1-gen7-rematch in tools/rematch7.py). Gens 6-7 Un-Nerf post-game blocks, built on top of the
# newest gen67 build (out-q7/azahar-mods/all) plus the round 6 caps recipe (caps-c5/tools/caps67.py).
#
# Each block is one line in ENABLED below. All are on by default: comment a line out (put # in front)
# and run `python3 tools/post67.py --out <folder>` to build without it.
import argparse
import hashlib
import json
import os
import random
import shutil
import struct
import sys

ENABLED = [
    "LEVEL255",          # round 6 (caps67.py) + this lane's Pokemon-creation level clamp 100 -> 255
    "EVTOTAL",           # round 6 (caps67.py), unchanged
    "REMATCH",           # post-Champion rematches: Gen 6 Gym Leaders / Elite Four / Champion; Gen 7 captains / kahunas / Elite Four / Champion (tools/rematch7.py)
    "FACILITY255",       # Battle Maison / Battle Tree opponents at level 255 (needs LEVEL255)
    "FACILITYHACKMONS",  # Battle Maison / Battle Tree sets replaced by the generated hackmons pool
]

# ---- LIVE / POOL sub-switch (lane W4-gen6-7, quant9; LIVE placed by lane Z1-gen6-7-live, quant10) ----------
# LIVE = teams/sets generated on the fly at battle start by the livegen core (rematch/livegen, 3DS ARM blob),
#        placed in a new region after .bss (z1/livez1.py: exheader data-segment growth + an RX switch at crt0).
#        The baked data stays in the build: REMATCH keeps the trainers and their ladder levels; FACILITYHACKMONS
#        keeps the pool sets as the fallback if a generation fails.
# POOL = the baked tables of rounds 7-8 only (as before).
# The environment variables Z1_TEAMS_MODE / Z1_SETS_MODE override these two lines (used for the POOL variant).
REMATCH_TEAMS_MODE = os.environ.get("Z1_TEAMS_MODE", "LIVE")       # "LIVE" | "POOL"
FACILITY_SETS_MODE = os.environ.get("Z1_SETS_MODE", "LIVE")        # "LIVE" | "POOL"
# ---- REMATCH table (edit here) -------------------------------------------------------------------------
# Level by the leader's count of won rematches: round 1, 2, 3, 4, 5, 6 and every round after.
REMATCH_LADDER = [100, 100, 150, 200, 250, 255]
REMATCH_AFTER = 255
REMATCH_LADDER_NO_LEVEL255 = 100   # every round when LEVEL255 is not in the build
REMATCH_TEAMS = int(os.environ.get("REMATCH_TEAMS", "8"))  # N: teams per leader taken from rematch/out/<game>.json (team = Random(N))
REMATCH_PICK = os.environ.get("REMATCH_PICK", "RANDOM")
REMATCH_AI = {"A": 7}              # Gen 6 trainer AI bits, the Champion's value (Diantha 276 / Steven 557)
REMATCH_ITEMS = [0x17, 0x17, 0x17, 0x17]   # four Full Restores, as the Champions carry
# ---- FACILITYHACKMONS table -----------------------------------------------------------------------------
POOL_EV_FLAGS = {"PHYS": 0x0A, "SPEC": 0x18, "WALL": 0x25, "GLUE": 0x09}  # bits HP1 Atk2 Def4 Spe8 SpA16 SpD32
FACILITY_SEED = "is2l-unc-d5-facility-v1"
# ---------------------------------------------------------------------------------------------------------

HERE = os.path.dirname(os.path.abspath(__file__))
POST = os.path.dirname(HERE)
WORK = os.path.dirname(POST)
CAPS_TOOLS = os.path.join(WORK, "caps-c5", "tools")
T7 = os.path.join(WORK, "tools-q7")
sys.path.insert(0, CAPS_TOOLS)
sys.path.insert(0, T7)
sys.path.insert(0, HERE)
import caps67  # noqa: E402  round 6 recipe, used as a library (not changed)
import bps  # noqa: E402
from amx3ds import Garc, I, L, Script, lz11_compress, lz11_decompress, materialize, mini_pack, mini_unpack  # noqa: E402
from ctr import Image, Ncch, RomFS, align  # noqa: E402
from zone6 import Asm, Zone6  # noqa: E402
sys.path.insert(0, os.path.join(POST, "z1"))
import livez1 as Z1  # noqa: E402

REMATCH_DIR = os.environ.get("REMATCH_DIR", "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/out")
CLEAN = "/home/gyarados/AI/Games/Pokemon/Pokemon ROMs/Clean/"
CIA = CLEAN + "DLC/"
Refused = caps67.Refused
BASE = 0x100000

ROMS = {
    "X": "Pokemon X (USA) (En,Ja,Fr,De,Es,It,Ko).3ds",
    "Y": "Pokemon Y (USA) (En,Ja,Fr,De,Es,It,Ko).3ds",
    "OR": "Pokemon Omega Ruby (USA) (En,Ja,Fr,De,Es,It,Ko) (Rev 2).3ds",
    "AS": "Pokemon Alpha Sapphire (USA) (En,Ja,Fr,De,Es,It,Ko) (Rev 2).3ds",
    "S": "Pokemon Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds",
    "M": "Pokemon Moon (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds",
    "US": "Pokemon Ultra Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds",
    "UM": "Pokemon Ultra Moon (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds",
}
UPDATE_CIA = {
    "X15": "Pokemon X Update v1.5 (All) for Citra.cia",
    "Y15": "Pokémon Y Update v1.5 (All) for Citra.cia",
    "OR14": "Pokemon Omega Ruby Update v1.4 for Citra - Pokemonerdotcom.cia",
    "AS14": "Pokemon Alpha Sapphire  Update v1.4 for Citra - Pokemonerdotcom.cia",
    "S12": "Pokemon Sun Update v1.2 for Citra - pokemonerdotcom.cia",
    "M12": "Pokemon Moon Update v1.2 for Citra - pokemonerdotcom.cia",
    "US12": "Pokemon Ultra Sun v1.2 Update for Citra.cia",
    "UM12": "Pokemon Ultra Moon v1.2 Update for Citra.cia",
}
GAME_OF = caps67.GAME_OF
NAMES = caps67.NAMES
FAMILY = caps67.FAMILY
JSON_NAME = {"X": "x", "Y": "y", "OR": "omegaruby", "AS": "alphasapphire", "S": "sun", "M": "moon",
             "US": "ultrasun", "UM": "ultramoon"}
SUB = {"X": "xy", "Y": "xy", "OR": "oras", "AS": "oras", "S": "sm", "M": "sm", "US": "usum", "UM": "usum"}

# ---- code rules (masked-signature located, as caps67) ---------------------------------------------------
CODE_RULES = {
    "A": {
        "LEVEL255": [
            ("Pokemon creation level clamp (compare)", 0x14F480, "imm", 0x64, 0xFF, (2, 3)),
            ("Pokemon creation level clamp (value)", 0x14F484, "imm", 0x64, 0xFF, (3, 3)),
        ],
        "FACILITY255": [
            ("Battle Maison opponent level (stored-team branch)", 0x1CFC28, "imm", 0x32, 0xFF, (5, 3)),
            ("Battle Maison opponent level (team builder)", 0x1D15A0, "imm", 0x32, 0xFF, (4, 3)),
            ("Battle Maison player level-down check (above 50)", 0x1D0518, "imm", 0x32, 0xFF, (4, 4)),
            ("Battle Maison player level-down target (50)", 0x1D0544, "imm", 0x32, 0xFF, (4, 4)),
        ],
    },
    "B": {
        "LEVEL255": [
            ("Pokemon creation level clamp (compare)", 0x3184A4, "imm", 0x64, 0xFF, (2, 3)),
            ("Pokemon creation level clamp (value)", 0x3184A8, "imm", 0x64, 0xFF, (3, 3)),
        ],
        "FACILITY255": [
            ("Battle Tree opponent level (stored-team branch)", 0x157C54, "imm", 0x32, 0xFF, (5, 3)),
            ("Battle Tree opponent level (team builder)", 0x1591FC, "imm", 0x32, 0xFF, (4, 3)),
            ("Battle Tree player level-down check (above 50)", 0x1586CC, "imm", 0x32, 0xFF, (4, 4)),
            ("Battle Tree player level-down target (50)", 0x1586F8, "imm", 0x32, 0xFF, (4, 4)),
        ],
    },
}
REF = {"A": "X", "B": "S"}

# ---- facility data --------------------------------------------------------------------------------------
FACILITY = {
    "xy": dict(sets=["a/2/0/3", "a/2/0/5"], trainers=["a/2/0/4", "a/2/0/6"], name="Battle Maison"),
    "oras": dict(sets=["a/1/8/2", "a/1/8/4"], trainers=["a/1/8/3", "a/1/8/5"], name="Battle Maison"),
    "sm": dict(sets=["a/2/7/7", "a/2/7/9"], trainers=["a/2/7/8", "a/2/8/0"], name="Battle Tree"),
    "usum": dict(sets=["a/2/8/1", "a/2/8/3"], trainers=["a/2/8/2", "a/2/8/4"], name="Battle Tree"),
}

# ---- REMATCH (Gen 6) ------------------------------------------------------------------------------------
# key -> (retail trainer id of the first battle, zone, kind). gym: hook the leader's talk function;
# league: replace the trainer id at every listed battle call once the Champion flag is set.
REMATCH6 = {
    "xy": dict(trdata="a/0/3/8", trpoke="a/0/4/0", trsize=20, text=["a/0/7/%d" % i for i in range(2, 10)], text_file=21,
               zones="a/0/1/2", champion_flag=2640, works=list(range(16654, 16654 + 13)), arm_work=16667,
               leaders={"viola": (6, 56, "gym"), "grant": (76, 160, "gym"), "korrina": (21, 175, "gym"),
                        "ramos": (22, 191, "gym"), "clemont": (23, 78, "gym", 3), "valerie": (24, 203, "gym"),
                        "olympia": (25, 215, "gym"), "wulfric": (26, 226, "gym"),
                        "malva": ([269], 251, "league"), "siebold": ([271], 252, "league"),
                        "wikstrom": ([187], 253, "league"), "drasna": ([270], 254, "league"),
                        "champion": ([276], 256, "league")}),
    "oras": dict(trdata="a/0/3/6", trpoke="a/0/3/8", trsize=24, text=["a/0/7/%d" % i for i in range(1, 9)], text_file=22,
                 zones="a/0/1/3", champion_flag=2720, works=list(range(16654, 16654 + 13)), arm_work=16667,
                 leaders={"roxanne": (561, 441, "gym"), "brawly": (563, 428, "gym"), "wattson": (567, 440, "gym"),
                          "flannery": (569, 429, "gym"), "norman": (570, 439, "gym"), "winona": (571, 442, "gym"),
                          "tate_liza": (552, 443, "gym"), "wallace_gym": (572, 444, "gym"),
                          "sidney": ([553, 909], 354, "league"), "phoebe": ([554, 910], 355, "league"),
                          "glacia": ([555, 911], 356, "league"), "drake": ([556, 912], 357, "league"),
                          "champion": ([557, 913], 358, "league")}),
}
TM_IDS = set(range(328, 420)) | {618, 619, 620} | set(range(690, 695))
TEXT_KEY_BASE, TEXT_KEY_ADV = 0x7C89, 0x2983


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def u16(b, o):
    return struct.unpack_from("<H", b, o)[0]


def u32(b, o):
    return struct.unpack_from("<I", b, o)[0]


# ---------------------------------------------------------------------------------------------------------
class Rom:
    """Reads a RomFS file of a key (base ROM, or the update CIA's RomFS when the update carries the file)."""
    _img = {}
    _upd = {}

    def base(self, game):
        if game not in self._img:
            img = Image(CLEAN + ROMS[game])
            self._img[game] = (img, img.romfs.files())
        return self._img[game]

    def upd(self, key):
        if key not in self._upd:
            f = open(CIA + UPDATE_CIA[key], "rb")
            hs, _t, _v, cert, tik, tmd, _m = struct.unpack_from("<IHHIIII", f.read(0x20), 0)
            base = align(align(align(align(hs, 64) + cert, 64) + tik, 64) + tmd, 64)
            n = Ncch(f, base)
            r = RomFS(f, base + n.romfs)
            self._upd[key] = (r, r.files())
        return self._upd[key]

    def read(self, key, path):
        if key in UPDATE_CIA:
            r, files = self.upd(key)
            if path in files:
                return r.read(files[path]), key
        img, files = self.base(GAME_OF.get(key, key))
        return img.romfs.read(files[path]), GAME_OF.get(key, key)


ROM = Rom()


def apply_patch(src, path):
    p = open(path, "rb").read()
    if path.endswith(".ips"):
        return caps67.ips_apply(src, p)
    return bps.apply(src, p)


def base_file(tree, key, path):
    """(source bytes, current bytes in this tree, owner) for a RomFS file."""
    src, owner = ROM.read(key, path)
    cur = src
    for ext in (".bps", ".ips"):
        p = os.path.join(tree, "romfs_ext", path + ext)
        if os.path.exists(p):
            cur = apply_patch(src, p)
    return src, cur, owner


def write_romfs_patch(tree, path, src, new):
    for ext in (".bps", ".ips"):
        p = os.path.join(tree, "romfs_ext", path + ext)
        if os.path.exists(p):
            os.remove(p)
    if new == src:
        return None
    bp = bps.make(src, new, [(0, len(new), None, new)])
    if bps.apply(src, bp) != new:
        raise Refused("BPS round trip failed for " + path)
    p = os.path.join(tree, "romfs_ext", path + ".bps")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb").write(bp)
    return sha1(bp)


def garc_files(raw):
    g = caps67.garc_parse(raw)
    return g, list(g["files"])


def garc_rebuild(raw, files, append=0):
    g = caps67.garc_parse(raw)
    if append:
        raise Refused("use garc_append")
    return caps67.garc_build(raw, g, files)


def garc_append(raw, files):
    """Rebuild a single-sub-entry GARC with a different file count."""
    g = caps67.garc_parse(raw)
    hsize = g["hsize"]
    n = len(files)
    fato = bytearray(b"OTAF" + struct.pack("<IHH", 12 + 4 * n, n, 0xFFFF))
    for i in range(n):
        fato += struct.pack("<I", 16 * i)
    fatb = bytearray(b"BTAF" + struct.pack("<II", 12 + 16 * n, n))
    data = bytearray()
    for f in files:
        s = len(data)
        data += f
        while len(data) % 4:
            data += b"\0"
        fatb += struct.pack("<IIII", 1, s, s + len(f), len(f))
    head = bytearray(raw[:hsize])
    fimb = bytearray(b"BMIF" + struct.pack("<II", 12, len(data)))
    data_off = hsize + len(fato) + len(fatb) + len(fimb)
    struct.pack_into("<I", head, 0x10, data_off)
    struct.pack_into("<I", head, 0x14, data_off + len(data))
    big = max(len(f) for f in files)
    struct.pack_into("<I", head, 0x18, big)
    if g["ver"] == 0x0600:
        struct.pack_into("<I", head, 0x1C, big)
    out = bytes(head + fato + fatb + fimb + data)
    chk = caps67.garc_parse(out)
    if chk["files"] != list(files):
        raise Refused("appended GARC does not read back")
    return out


# ---- text (Gen 6/7 message files) -----------------------------------------------------------------------
def text_lines_raw(d):
    sections, lines, total, init, sdo = struct.unpack_from("<HHIII", d, 0)
    if sections != 1 or init != 0:
        raise Refused("text file shape")
    out = []
    for i in range(lines):
        off = u32(d, sdo + 4 + 8 * i) + sdo
        ln = u16(d, sdo + 8 + 8 * i)
        out.append((d[off:off + 2 * ln], ln))
    return out, d[sdo + 4 + 8 * lines - 8 * lines - 4:sdo]


def text_decode_chars(raw, ln, index):
    key = (TEXT_KEY_BASE + index * TEXT_KEY_ADV) & 0xFFFF
    out = []
    for j in range(ln):
        out.append(u16(raw, 2 * j) ^ key)
        key = ((key << 3) | (key >> 13)) & 0xFFFF
    return out


def text_encode_chars(chars, index):
    key = (TEXT_KEY_BASE + index * TEXT_KEY_ADV) & 0xFFFF
    out = bytearray()
    for c in chars:
        out += struct.pack("<H", c ^ key)
        key = ((key << 3) | (key >> 13)) & 0xFFFF
    return bytes(out)


def text_append(d, new_lines_chars):
    lines, _ = text_lines_raw(d)
    sdo = u32(d, 0x0C)
    if sdo != 0x10:
        raise Refused("text file data offset %X" % sdo)
    items = list(lines)
    for k, chars in enumerate(new_lines_chars):
        idx = len(lines) + k
        cs = list(chars) + [0]
        items.append((text_encode_chars(cs, idx), len(cs)))
    n = len(items)
    table = bytearray()
    body = bytearray()
    start = 4 + 8 * n
    for raw, ln in items:
        table += struct.pack("<IHH", start + len(body), ln, 0)
        body += raw
        while len(body) % 4:
            body += b"\0"
    sect = struct.pack("<I", 4 + len(table) + len(body)) + table + body
    out = struct.pack("<HHIII", 1, n, len(sect), 0, 0x10) + sect
    chk, _ = text_lines_raw(out)
    if [r for r, _ in chk[:len(lines)]] != [r for r, _ in lines]:
        raise Refused("text append changed existing lines")
    return out


# ---- REMATCH data ---------------------------------------------------------------------------------------
def ladder(level255):
    rounds = REMATCH_LADDER + [REMATCH_AFTER]
    if not level255:
        rounds = [REMATCH_LADDER_NO_LEVEL255] * len(rounds)
    distinct = []
    for v in rounds:
        if v not in distinct:
            distinct.append(v)
    return rounds, distinct


def trpoke6(mon, level):
    slot = mon["ability_natural"]["slot"] if mon.get("ability_natural") else -1
    flags = ((slot + 1) & 0xF) << 4 if slot >= 0 else 0
    item = mon["item"]["id"] if mon.get("item") else 0
    moves = [m["id"] for m in mon["moves"]] + [0] * 4
    return struct.pack("<BBHHHH4H", 0xFF, flags, level, mon["species"]["id"], 0, item, *moves[:4])


def trdata6(orig, size, count):
    e = bytearray(orig)
    if size == 20:
        e[0] = 3
        e[3] = count
        struct.pack_into("<4H", e, 4, *REMATCH_ITEMS)
        struct.pack_into("<I", e, 12, REMATCH_AI["A"])
    else:
        struct.pack_into("<H", e, 0, 3)
        e[7] = count
        struct.pack_into("<4H", e, 8, *REMATCH_ITEMS)
        struct.pack_into("<I", e, 16, REMATCH_AI["A"])
    return bytes(e)


# ---- AMX helpers ----------------------------------------------------------------------------------------
def proc_of(A, x):
    k = A.P.index(x)
    while A.P.ins[k].op != 0x2E:
        k -= 1
    return k


def proc_end(A, k):
    j = k + 1
    while j < len(A.P.ins) and A.P.ins[j].op != 0x2E:
        j += 1
    return j


def call_sites(A, tid):
    """CALL instructions whose pushed arguments include the constant tid next to the byte count (Gen 6 trainer battle wrapper)."""
    out = []
    ins = A.P.ins
    wr = set()
    for k, x in enumerate(ins):
        if x.op == 0x87:
            h = A.S.natives()[x.args[0]]
            if h == 0x0B144EC1:  # _CallTrainerBattleCore
                wr.add(ins[proc_of(A, x)])
    for k, x in enumerate(ins):
        if x.op == 0x31 and x.ref in wr:
            if ins[k - 2].op == 0xBC and ins[k - 2].args[0] == tid and ins[k - 1].op == 0xBC:
                out.append(k)
    return out


def after_battle(A, k):
    """(result function, loss function, the JZER that goes to the win path) after a battle call at index k:
    the result call is the last call before the first JZER, the loss call the first call after it."""
    ins = A.P.ins
    jzk = None
    for j in range(k + 1, k + 20):
        if ins[j].op == 0x35:
            jzk = j
            break
    if jzk is None:
        raise Refused("battle result pattern not found")
    res = next((ins[j].ref for j in range(jzk - 1, k, -1) if ins[j].op == 0x31), None)
    lose = next((ins[j].ref for j in range(jzk + 1, jzk + 10) if ins[j].op == 0x31), None)
    if res is None or lose is None:
        raise Refused("battle result pattern not found")
    return res, lose, ins[jzk]


def item_give_proc(A):
    ins = A.P.ins
    for k, x in enumerate(ins):
        if x.op == 0x87 and A.S.natives()[x.args[0]] == 0xA5135FDE:  # ItemAddCheck
            return ins[proc_of(A, x)]
    return None


def item_give_call(A, give, items):
    ins = A.P.ins
    for k, x in enumerate(ins):
        if x.op == 0x31 and x.ref is give and ins[k - 1].op == 0xBC and ins[k - 1].args[0] == 12 \
                and ins[k - 2].op == 0xBC and ins[k - 2].args[0] in items:
            return [ins[k - 4].args[0], ins[k - 3].args[0], ins[k - 2].args[0]]
    return None


def tid_expr(A, tag, cfg, base_tid, level255):
    """pri = rematch trainer id: base + Random(N) * LV + level index from the leader's counter."""
    rounds, distinct = ladder(level255)
    lv = len(distinct)
    if REMATCH_PICK == "LADDER":
        last = REMATCH_TEAMS - 1
        ins = A.nat("WorkGet", cfg["work"])
        ins += [I("CONST.P.alt", last), I("JSGEQ", 0, ref=tag + "_cap"), I("JUMP", 0, ref=tag + "_add"),
                L(tag + "_cap"), I("CONST.P.pri", last), L(tag + "_add"), I("ADD.P.C", base_tid),
                I("JUMP", 0, ref=tag + "_tid")]
        return ins + [L(tag + "_tid")]
    ins = []
    idx_of_round = [distinct.index(v) for v in rounds]
    ins += A.nat("WorkGet", cfg["work"])
    for r in range(len(rounds) - 1, 0, -1):
        if idx_of_round[r] != idx_of_round[r - 1]:
            ins += [I("CONST.P.alt", r), I("JSGEQ", 0, ref="%s_li%d" % (tag, idx_of_round[r]))]
    ins += [I("JUMP", 0, ref="%s_li0" % tag)]
    for li in range(lv):
        ins += [L("%s_li%d" % (tag, li))]
        ins += A.nat("Random", REMATCH_TEAMS)
        if lv > 1:
            ins += [I("SMUL.P.C", lv)]
        ins += [I("ADD.P.C", base_tid + li), I("JUMP", 0, ref=tag + "_tid")]
    ins += [L(tag + "_tid")]
    return ins


def counter_inc(A, work):
    ins = A.nat("WorkGet", work)
    ins += [I("CONST.P.alt", 0x7FFF), I("JSGEQ", 0, ref="__skip__")]
    ins += [I("ADD.P.C", 1)]
    ins += A.nat("WorkSet", work, I("PUSH.pri"))
    return ins


def fix_skip(ins, label):
    for x in ins:
        if x.ref == "__skip__":
            x.ref = label
    return ins


def talk_from_case(A, value):
    ins = A.P.ins
    tbl = None
    for x in ins:
        if x.op == 0x82 and any(v == -1 for v, _ in x.crefs) and any(v == value for v, _ in x.crefs):
            tbl = x
    if tbl is None:
        raise Refused("no script case %d" % value)
    t = A.case_target(tbl, value)
    k = A.P.index(t)
    for j in range(k, k + 4):
        if ins[j].op == 0x31:
            return A.P.index(ins[j].ref)
    raise Refused("script case %d calls no function" % value)


def talk_proc(A, battle_pk):
    """The leader's talk function: the function that checks the badge (BadgeGetFlag) and holds the battle call
    or calls the function that holds it."""
    ins = A.P.ins
    nat = A.S.natives()
    target = ins[battle_pk]
    cands = []
    for k, x in enumerate(ins):
        if x.op == 0x87 and nat[x.args[0]] == 0x06BBCAED:
            cands.append(proc_of(A, x))
    for pk in sorted(set(cands)):
        pe = proc_end(A, pk)
        if pk == battle_pk or any(ins[j].op == 0x31 and ins[j].ref is target for j in range(pk, pe)):
            return pk
    raise Refused("no badge-checking talk function reaches the battle")


def rematch_gym(A, tag, cfg, k, base_tid, level255, give, give_args):
    ins = A.P.ins
    call = ins[k]
    pushes = []
    j = k - 1
    while ins[j].op == 0xBC:
        pushes.insert(0, ins[j])
        j -= 1
    nargs = pushes[-1].args[0] // 4
    pushed = [p.args[0] for p in pushes[-1 - nargs:-1]]
    if len(pushed) != nargs or pushed[-1] != cfg["orig"]:
        raise Refused("trainer id is not the first battle argument")
    res, lose, _ = after_battle(A, k)
    pk = talk_from_case(A, cfg["talk_case"]) if cfg.get("talk_case") is not None else talk_proc(A, proc_of(A, call))
    proc = ins[pk]
    head = None
    if ins[pk + 1].op == 0xBC and ins[pk + 1].args[0] == 0 and ins[pk + 2].op == 0x31:
        head = ins[pk + 2].ref
    tail = None
    pe = proc_end(A, pk)
    for j in range(pe - 1, max(pk, pe - 8), -1):
        if head is not None and ins[j].op == 0x31 and ins[j - 1].op == 0xBC and ins[j - 1].args[0] == 0:
            tail = ins[j].ref
            break
    b = []
    b += A.nat("FlagGet", cfg["champion_flag"])
    b += [I("JZER", 0, ref=tag + "_retail")]
    b += A.nat("WorkGet", cfg["arm_work"])
    b += [I("CONST.P.alt", cfg["arm"]), I("JEQ", 0, ref=tag + "_go")]
    b += A.nat("WorkSet", cfg["arm_work"], cfg["arm"])
    b += [I("JUMP", 0, ref=tag + "_retail"), L(tag + "_go")]
    b += A.nat("WorkSet", cfg["arm_work"], 0)
    if head is not None:
        b += [I("PUSH.P.C", 0), I("CALL", 0, ref=head)]
    b += tid_expr(A, tag, cfg, base_tid, level255)
    b += [I("PUSH.P.C", v) for v in pushed[:-1]]
    b += [I("PUSH.pri"), I("PUSH.P.C", 4 * nargs), I("CALL", 0, ref=call.ref)]
    b += [I("PUSH.P.C", 0), I("CALL", 0, ref=res), I("JZER", 0, ref=tag + "_won")]
    b += [I("PUSH.P.C", 0), I("CALL", 0, ref=lose), I("JUMP", 0, ref=tag + "_out"), L(tag + "_won")]
    b += fix_skip(counter_inc(A, cfg["work"]), tag + "_given")
    b += [L(tag + "_given")]
    if give is not None and give_args is not None:
        a1, a2, item = give_args
        b += [I("PUSH.P.C", a1), I("PUSH.P.C", a2), I("PUSH.P.C", item), I("PUSH.P.C", 12), I("CALL", 0, ref=give)]
    b += [L(tag + "_out")]
    if tail is not None:
        b += [I("PUSH.P.C", 0), I("CALL", 0, ref=tail)]
    b += [I("ZERO.pri"), I("RETN"), L(tag + "_retail")]
    A.P.insert_after(proc, b)
    return dict(battle_args=pushed, talk_start_helper=head is not None, talk_end_helper=tail is not None)


def base_tid_orig(cfg):
    return cfg["orig"]


def rematch_league(A, tag, cfg, k, base_tid, level255):
    ins = A.P.ins
    push = ins[k - 2]
    res, lose, jz = after_battle(A, k)
    b = A.nat("FlagGet", cfg["champion_flag"])
    b += [I("JZER", 0, ref=tag + "_orig")]
    b += tid_expr(A, tag, cfg, base_tid, level255)
    b += [I("JUMP", 0, ref=tag + "_done"), L(tag + "_orig"), I("CONST.P.pri", push.args[0]), L(tag + "_done"), I("PUSH.pri")]
    A.P.insert_before(push, b)
    A.P.remove(push, push)
    win = jz.ref
    stub = A.nat("FlagGet", cfg["champion_flag"])
    stub += [I("JZER", 0, ref=tag + "_wj")]
    stub += fix_skip(counter_inc(A, cfg["work"]), tag + "_wj")
    stub = [L(tag + "_win")] + stub + [L(tag + "_wj"), I("JUMP", 0, ref=win)]
    A.append(stub)
    jz.ref = tag + "_win"


def rematch6(key, tree, level255, rows, report):
    game = GAME_OF.get(key, key)
    sub = SUB[game]
    C = REMATCH6[sub]
    js = json.load(open(os.path.join(REMATCH_DIR, JSON_NAME[game] + ".json")))
    rounds, distinct = ladder(level255)
    lv = len(distinct)
    src_d, cur_d, own_d = base_file(tree, key, C["trdata"])
    src_p, cur_p, own_p = base_file(tree, key, C["trpoke"])
    _, D = garc_files(cur_d)
    _, P = garc_files(cur_p)
    if len(D) != len(P):
        raise Refused("trdata/trpoke counts differ")
    base0 = len(D)
    names_en = None
    new_d, new_p = list(D), list(P)
    plan = []
    for li_, L_ in enumerate(js["leaders"]):
        if L_["key"] not in C["leaders"]:
            raise Refused("leader %s has no mapping" % L_["key"])
        orig, zone, kind = C["leaders"][L_["key"]][:3]
        talk_case = C["leaders"][L_["key"]][3] if len(C["leaders"][L_["key"]]) > 3 else None
        first = orig if isinstance(orig, int) else orig[0]
        base_tid = len(new_d)
        teams = L_["teams"][:REMATCH_TEAMS]
        if len(teams) < REMATCH_TEAMS:
            raise Refused("%s has %d teams" % (L_["key"], len(teams)))
        if REMATCH_PICK == "LADDER":
            if len(teams) > len(rounds):
                raise Refused("LADDER pick needs at most %d teams" % len(rounds))
            for k_, t in enumerate(teams):
                party = t["party"][:6]
                new_d.append(trdata6(D[first], C["trsize"], len(party)))
                new_p.append(b"".join(trpoke6(m, rounds[k_]) for m in party))
        else:
            for t in teams:
                for lvl in distinct:
                    party = t["party"][:6]
                    new_d.append(trdata6(D[first], C["trsize"], len(party)))
                    new_p.append(b"".join(trpoke6(m, lvl) for m in party))
        plan.append(dict(key=L_["key"], orig=orig, zone=zone, kind=kind, talk_case=talk_case, first=first, base=base_tid,
                         count=len(teams) if REMATCH_PICK == "LADDER" else len(teams) * lv,
                         reward=L_.get("reward")))
    out_d = garc_append(cur_d, new_d)
    out_p = garc_append(cur_p, new_p)
    report["files"]["romfs_ext/%s.bps" % C["trdata"]] = write_romfs_patch(tree, C["trdata"], src_d, out_d)
    report["files"]["romfs_ext/%s.bps" % C["trpoke"]] = write_romfs_patch(tree, C["trpoke"], src_p, out_p)
    # trainer names in every language
    for tp in C["text"]:
        src_t, cur_t, own_t = base_file(tree, key, tp)
        g, T = garc_files(cur_t)
        f = T[C["text_file"]]
        lines, _ = text_lines_raw(f)
        chars = [text_decode_chars(r, n, i)[:-1] for i, (r, n) in enumerate(lines)]
        add = []
        while len(chars) + len(add) < base0:
            add.append([])
        for p in plan:
            nm = chars[p["first"]] if p["first"] < len(chars) else []
            add += [nm] * p["count"]
        T[C["text_file"]] = text_append(f, add)
        out_t = caps67.garc_build(cur_t, g, T)
        report["files"]["romfs_ext/%s.bps" % tp] = write_romfs_patch(tree, tp, src_t, out_t)
    # scripts
    src_z, cur_z, own_z = base_file(tree, key, C["zones"])
    Z = Garc(cur_z)
    replace = {}
    by_zone = {}
    for n, p in enumerate(plan):
        p["work"] = C["works"][n]
        p["arm"] = n + 1
        by_zone.setdefault(p["zone"], []).append(p)
    hooks = []
    for zid, ps in sorted(by_zone.items()):
        z = Zone6(Z.get(zid))
        A = Asm(z.map_script)
        for p in ps:
            cfg = dict(champion_flag=C["champion_flag"], arm_work=C["arm_work"], work=p["work"], arm=p["arm"], orig=p["first"],
                       talk_case=p["talk_case"])
            tag = "d5rm_%s" % p["key"]
            if p["kind"] == "gym":
                ks = call_sites(A, p["first"])
                if len(ks) != 1:
                    raise Refused("%s: %d battle calls for trainer %d in zone %d" % (p["key"], len(ks), p["first"], zid))
                give = item_give_proc(A)
                ga = None
                rw = p["reward"] or {}
                if give is not None:
                    ga = item_give_call(A, give, TM_IDS)
                    if ga is None and rw.get("item_id"):
                        ga = [1, 1, rw["item_id"]]
                info = rematch_gym(A, tag, cfg, ks[0], p["base"], level255, give, ga)
                hooks.append(dict(leader=p["key"], zone=zid, kind="gym", trainer=p["first"], tm_item=ga[2] if ga else None,
                                  json_item=rw.get("item_id"), work=p["work"], arm_value=p["arm"], **info))
            else:
                n_sites = 0
                for t in p["orig"]:
                    while True:
                        ks = call_sites(A, t)
                        if not ks:
                            break
                        rematch_league(A, "%s_%d_%d" % (tag, t, n_sites), cfg, ks[0], p["base"], level255)
                        n_sites += 1
                if n_sites == 0:
                    raise Refused("%s: no battle call in zone %d" % (p["key"], zid))
                hooks.append(dict(leader=p["key"], zone=zid, kind="league", trainers=p["orig"], sites=n_sites, work=p["work"]))
        replace[(zid, 0)] = lz11_compress(z.build(map_script_bytes=A.build()))
    plan_g, total = Z.rebuild(replace)
    out_z = materialize(plan_g, cur_z, total)
    Zc = Garc(out_z)
    for zid in by_zone:
        zz = Zone6(Zc.get(zid))
        Asm(zz.map_script)  # re-decodes: every jump must land on an instruction
        if lz11_decompress(Zc.get(zid)) != lz11_decompress(replace[(zid, 0)]):
            raise Refused("zone %d does not read back" % zid)
    report["files"]["romfs_ext/%s.bps" % C["zones"]] = write_romfs_patch(tree, C["zones"], src_z, out_z)
    report["rematch"] = dict(first_new_trainer=base0, trainers_added=len(new_d) - base0, levels=distinct, rounds=rounds, pick=REMATCH_PICK,
                             teams=REMATCH_TEAMS, champion_flag=C["champion_flag"], arm_work=C["arm_work"],
                             leaders=[dict(key=p["key"], first_retail_trainer=p["first"], base=p["base"], work=p["work"]) for p in plan],
                             hooks=hooks)
    rows.append(sigrow(key, "REMATCH", "romfs/" + C["trdata"], 0x14, src_d[0x14:0x18], out_d[0x14:0x18],
                       "trainer data GARC size (rematch trainers appended)"))
    rows.append(sigrow(key, "REMATCH", "romfs/" + C["trpoke"], 0x14, src_p[0x14:0x18], out_p[0x14:0x18],
                       "trainer party GARC size (rematch parties appended)"))


def sigrow(key, block, where, off, old, new, what):
    return dict(game=NAMES[GAME_OF.get(key, key)], revision=None, block=block, where=where, offset="0x%X" % off, address=None,
                retail_hex=old.hex(), patched_hex=new.hex(), what=what)


# ---- FACILITYHACKMONS -----------------------------------------------------------------------------------
def pool_set(mon):
    moves = [m["id"] for m in mon["moves"]] + [0] * 4
    item = mon["item"]["id"] if mon.get("item") else 0
    form = mon["species"].get("form") or 0
    ev = POOL_EV_FLAGS.get(mon.get("role"), 0x3F)
    return struct.pack("<H4HBBHH", mon["species"]["id"], *moves[:4], ev, mon["nature"]["id"], item, form)


def facility_hackmons(key, tree, rows, report):
    game = GAME_OF.get(key, key)
    F = FACILITY[SUB[game]]
    js = json.load(open(os.path.join(REMATCH_DIR, JSON_NAME[game] + ".facility.json")))
    pool = [pool_set(m) for m in js["pool"]]
    npool = len(pool)
    info = []
    for sp, tp in zip(F["sets"], F["trainers"]):
        src_s, cur_s, _ = base_file(tree, key, sp)
        g, S = garc_files(cur_s)
        if any(len(x) != 16 for x in S):
            raise Refused("%s: set entries are not 16 bytes" % sp)
        newS = [pool[i % npool] for i in range(len(S))]
        out_s = caps67.garc_build(cur_s, g, newS)
        report["files"]["romfs_ext/%s.bps" % sp] = write_romfs_patch(tree, sp, src_s, out_s)
        src_t, cur_t, _ = base_file(tree, key, tp)
        gt, T = garc_files(cur_t)
        newT = []
        for i, t in enumerate(T):
            if len(t) < 4:
                newT.append(t)
                continue
            cls, cnt = struct.unpack_from("<HH", t, 0)
            if len(t) < 4 + 2 * cnt:
                raise Refused("%s trainer %d is short" % (tp, i))
            rng = random.Random("%s|%s|%s|%d" % (FACILITY_SEED, game, tp, i))
            order = list(range(npool))
            rng.shuffle(order)
            pick = [order[j % npool] for j in range(cnt)]
            newT.append(struct.pack("<HH", cls, cnt) + struct.pack("<%dH" % cnt, *pick) + t[4 + 2 * cnt:])
        out_t = caps67.garc_build(cur_t, gt, newT)
        report["files"]["romfs_ext/%s.bps" % tp] = write_romfs_patch(tree, tp, src_t, out_t)
        o = caps67.garc_parse(out_s)["data_off"]
        rows.append(sigrow(key, "FACILITYHACKMONS", "romfs/" + sp, o, src_s[o:o + 16], out_s[o:o + 16],
                           "%s set 0 (now pool set 0)" % F["name"]))
        info.append(dict(sets=sp, trainers=tp, set_entries=len(S), trainer_entries=len(T)))
    report["facility_hackmons"] = dict(facility=F["name"], pool=npool, files=info)


# ---- code ---------------------------------------------------------------------------------------------------
def code_rules(ctx, key, block, code):
    fam = FAMILY[key]
    tend = ctx.text_end(key)
    buf = bytearray(code)
    rows = []
    for label, addr, kind, old, new, win in CODE_RULES[fam].get(block, []):
        refk = REF[fam]
        hits = caps67.locate(ctx.source_code(refk), addr - BASE, code, win, (0, 0), (ctx.text_end(refk), tend))
        if len(hits) != 1:
            raise Refused("%s: %s found %d times" % (key, label, len(hits)))
        for off, r, p in caps67.patch_one(buf, hits[0], kind, old, new, BASE):
            rows.append(dict(label=label, offset=off, retail=r, patched=p))
    return rows


def build(ctx, rec, blocks, out_root, sig_rows):
    caps_blocks = [b for b in ("LEVEL255", "EVTOTAL") if b in blocks]
    rep = caps67.build_variant(ctx, rec, caps_blocks, out_root, sig_rows)
    key, label, tid = rec["key"], rec["label"], rec["titleId"]
    tree = os.path.join(out_root, label, tid)
    rep["blocks"] = list(blocks)
    rows = []
    extra = []
    for b in ("LEVEL255", "FACILITY255"):
        if b in blocks:
            if b == "FACILITY255" and "LEVEL255" not in blocks:
                rep["facility255_note"] = "FACILITY255 needs LEVEL255; left out"
                continue
            for r in code_rules(ctx, key, b, ctx.source_code(key)):
                r["block"] = b
                extra.append(r)
    if extra:
        source = ctx.source_code(key)
        cur = caps67.ips_apply(source, open(os.path.join(tree, "exefs", "code.ips"), "rb").read())
        buf = bytearray(cur)
        for r in extra:
            o = r["offset"]
            if bytes(buf[o:o + 4]) != r["retail"]:
                raise Refused("%s: code site %X already changed" % (key, o))
            buf[o:o + 4] = r["patched"]
            sig_rows.append(dict(game=NAMES[GAME_OF.get(key, key)], revision=label, block=r["block"], where="exefs/code.bin",
                                 offset="0x%X" % o, address="0x%X" % (o + BASE), retail_hex=r["retail"].hex(),
                                 patched_hex=r["patched"].hex(), what=r["label"]))
        ips = caps67.ips_make(source, bytes(buf))
        open(os.path.join(tree, "exefs", "code.ips"), "wb").write(ips)
        rep["files"]["exefs/code.ips"] = sha1(ips)
        rep["code_sha1"] = sha1(bytes(buf))
    live_r = "REMATCH" in blocks and REMATCH_TEAMS_MODE == "LIVE"
    live_f = "FACILITYHACKMONS" in blocks and FACILITY_SETS_MODE == "LIVE"
    if "REMATCH" in blocks:
        if FAMILY[key] == "A":
            rematch6(key, tree, "LEVEL255" in blocks, rows, rep)
            clamp6(ctx, key, label, tree, rep, sig_rows)
        else:
            rematch7(key, tree, "LEVEL255" in blocks, rows, rep)
            rm = rep["rematch"]
            source = ctx.source_code(key)
            ipsp = os.path.join(tree, "exefs", "code.ips")
            cur = caps67.ips_apply(source, open(ipsp, "rb").read()) if os.path.exists(ipsp) else source
            crow, bound = trainer_clamp_rows(key, cur, rm["first_new_trainer"] - 1,
                                             rm["first_new_trainer"] + rm["trainers_added"] - 1)
            buf = bytearray(cur)
            for r in crow:
                o = r["offset"]
                if bytes(buf[o:o + 4]) != r["retail"] or source[o:o + 4] != r["retail"]:
                    raise Refused("%s: clamp site %X already changed" % (key, o))
                buf[o:o + 4] = r["patched"]
                sig_rows.append(dict(game=NAMES[GAME_OF.get(key, key)], revision=label, block="REMATCH", where="exefs/code.bin",
                                     offset="0x%X" % o, address="0x%X" % (o + BASE), retail_hex=r["retail"].hex(),
                                     patched_hex=r["patched"].hex(), what=r["label"], mode=REMATCH_TEAMS_MODE, livegen="LIVE and POOL"))
            ips = caps67.ips_make(source, bytes(buf))
            os.makedirs(os.path.dirname(ipsp), exist_ok=True)
            open(ipsp, "wb").write(ips)
            rep["files"]["exefs/code.ips"] = sha1(ips)
            rep["code_sha1"] = sha1(bytes(buf))
            rm["trainer_id_clamp"] = dict(sites=["0x%X" % (r["offset"] + BASE) for r in crow], retail_max=rm["first_new_trainer"] - 1,
                                          new_bound=bound)
    if "FACILITYHACKMONS" in blocks:
        facility_hackmons(key, tree, rows, rep)
    if live_r or live_f:
        live_place(ctx, key, label, tree, rep, sig_rows, live_r, live_f)
    rep["modes"] = dict(REMATCH=REMATCH_TEAMS_MODE if "REMATCH" in blocks else None,
                        FACILITYHACKMONS=FACILITY_SETS_MODE if "FACILITYHACKMONS" in blocks else None)
    for r in rows:
        r["revision"] = label
        r["livegen"] = "LIVE and POOL"
        r["mode"] = REMATCH_TEAMS_MODE if r["block"] == "REMATCH" else FACILITY_SETS_MODE
        sig_rows.append(r)
    rep["files"] = {k: v for k, v in rep["files"].items() if v}
    return rep


def _tree_code(ctx, key, tree):
    source = ctx.source_code(key)
    ipsp = os.path.join(tree, "exefs", "code.ips")
    return source, (caps67.ips_apply(source, open(ipsp, "rb").read()) if os.path.exists(ipsp) else source), ipsp


def clamp6(ctx, key, label, tree, rep, sig_rows):
    """Gen 6 trainer loaders clamp the trainer id to the retail count (z1/livez1.py CLAMP6); raise it to the new last id + 1."""
    rm = rep["rematch"]
    bound = rm["first_new_trainer"] + rm["trainers_added"]
    source, cur, ipsp = _tree_code(ctx, key, tree)
    try:
        crow = Z1.clamp6_rows(GAME_OF.get(key, key), cur, ctx.text_end(key), bound)
    except Z1.Refused as e:
        raise Refused(str(e))
    buf = bytearray(cur)
    for r in crow:
        o = r["offset"]
        if bytes(buf[o:o + 4]) != r["retail"] or source[o:o + 4] != r["retail"]:
            raise Refused("%s: clamp literal %X already changed" % (key, o))
        buf[o:o + 4] = r["patched"]
        sig_rows.append(dict(game=NAMES[GAME_OF.get(key, key)], revision=label, block="REMATCH", where="exefs/code.bin",
                             offset="0x%X" % o, address="0x%X" % (o + BASE), retail_hex=r["retail"].hex(),
                             patched_hex=r["patched"].hex(), what=r["label"], mode=REMATCH_TEAMS_MODE, livegen="LIVE and POOL"))
    ips = caps67.ips_make(source, bytes(buf))
    open(ipsp, "wb").write(ips)
    rep["files"]["exefs/code.ips"] = sha1(ips)
    rep["code_sha1"] = sha1(bytes(buf))
    rm["trainer_id_clamp"] = dict(literals=["0x%X" % (r["offset"] + BASE) for r in crow], retail_bound=Z1.CLAMP6[GAME_OF.get(key, key)],
                                  new_bound=bound, note="Gen 6: id >= bound loads trainer 1 (lane Z1 finding)")


def live_place(ctx, key, label, tree, rep, sig_rows, live_r, live_f):
    """LIVE: place generator + runtime (z1/livez1.py) and wire the LIVE blocks of this build."""
    game = GAME_OF.get(key, key)
    source, cur, ipsp = _tree_code(ctx, key, tree)
    ek = key if os.path.exists(os.path.join(Z1.EXH_DIR, key + ".exh")) else game   # a hack runs on its base title's exheader
    exh = open(os.path.join(Z1.EXH_DIR, ek + ".exh"), "rb").read()
    try:
        new, aza, luma, lrows, info, pr = Z1.build(key, game, FAMILY[key], cur, exh, ctx.text_end(key),
                                                   rematch=rep["rematch"] if live_r else None, facility=live_f)
        ips = Z1.ips_make_live(caps67, source, new, pr)
    except Z1.Refused as e:
        raise Refused("%s LIVE: %s" % (key, e))
    open(ipsp, "wb").write(ips)
    rep["files"]["exefs/code.ips"] = sha1(ips)
    rep["code_sha1"] = sha1(new)
    open(os.path.join(tree, "exheader.bin"), "wb").write(aza)
    os.makedirs(os.path.join(tree, "luma"), exist_ok=True)
    open(os.path.join(tree, "luma", "exheader.bin"), "wb").write(luma)
    rep["files"]["exheader.bin"] = sha1(aza)
    rep["files"]["luma/exheader.bin"] = sha1(luma)
    lb = [b for b, on in (("REMATCH", live_r), ("FACILITYHACKMONS", live_f)) if on]
    for r in lrows:
        blk = r["block"] if r["block"] != "LIVE" else "+".join(lb)
        sig_rows.append(dict(game=NAMES[game], revision=label, block=blk, where="exefs/code.bin", offset="0x%X" % r["offset"],
                             address="0x%X" % r["address"], retail_hex=r["retail"].hex(), patched_hex=r["patched"].hex(),
                             what=r["what"], mode="LIVE", livegen="LIVE"))
    R = int(info["region"], 16)
    o = Z1.foff(Z1.layout(exh, len(cur)), R)
    sig_rows.append(dict(game=NAMES[game], revision=label, block="+".join(lb), where="exefs/code.bin (new region)", offset="0x%X" % o,
                         address="0x%X" % R, retail_hex="", patched_hex=new[o:o + 16].hex(),
                         patched_sha1=sha1(new[o:o + int(info["region_size"], 16)]),
                         what="LIVE region: livegen 3DS blob + Z1 runtime + %s table (+ REMATCH params when REMATCH is LIVE)" % Z1.TABLE_GAME[game],
                         mode="LIVE", livegen="LIVE"))
    for name, e in (("exheader.bin", aza), ("luma/exheader.bin", luma)):
        for off in range(0, 0x800, 4):
            if e[off:off + 4] != exh[off:off + 4]:
                sig_rows.append(dict(game=NAMES[game], revision=label, block="+".join(lb), where=name, offset="0x%X" % off, address=None,
                                     retail_hex=exh[off:off + 4].hex(), patched_hex=e[off:off + 4].hex(),
                                     what="exheader: %s" % {0x34: "data pages", 0x38: "data size", 0x3C: "bss size"}.get(off, "svc 0x70 (ControlProcessMemory) capability"),
                                     mode="LIVE", livegen="LIVE"))
    rep["live"] = info


# Gen 7 trainer loaders clamp the trainer id: "if id == 0 or id > retail max: id = 1" (9 sites in code.bin,
# e.g. Sun 1.0 0x41ED34: cmp r5,#0x1E4 / bls / ... / mov r5,#1). Without this, every REMATCH trainer id
# (S/M 485+, US/UM 653+) loads trainer 1. The rows raise the bound to the new last trainer id.
CLAMP_SITES = 9


def arm_imm(v):
    for r in range(16):
        x = ((v << (2 * r)) | (v >> (32 - 2 * r))) & 0xFFFFFFFF if r else v
        if x < 256:
            return (r << 8) | x
    return None


def trainer_clamp_rows(key, code, old_max, new_max):
    e_old = arm_imm(old_max)
    v = new_max
    while arm_imm(v) is None:
        v += 1
    e_new = arm_imm(v)
    tend = caps67.Ctx().text_end(key)
    hits = []
    for o in range(0, tend, 4):
        w = struct.unpack_from("<I", code, o)[0]
        if (w & 0x0FF0FFFF) == (0x03500000 | e_old) and (w >> 28) == 0xE:
            # the clamp: a following bls/cmpls within four instructions
            nxt = [struct.unpack_from("<I", code, o + 4 * k)[0] for k in (1, 2, 3, 4)]
            if any((x >> 28) == 0x9 for x in nxt):
                hits.append(o)
    if len(hits) != CLAMP_SITES:
        raise Refused("%s: trainer-id clamp found %d times, expected %d" % (key, len(hits), CLAMP_SITES))
    rows = []
    for o in hits:
        w = struct.unpack_from("<I", code, o)[0]
        n = (w & ~0xFFF) | e_new
        rows.append(dict(label="trainer-id clamp %d -> %d (REMATCH ids)" % (old_max, v), offset=o,
                         retail=struct.pack("<I", w), patched=struct.pack("<I", n)))
    return rows, v


def rematch7(key, tree, level255, rows, report):
    import rematch7 as R7
    R7.build(key, tree, level255, rows, report, sys.modules[__name__])


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--blocks", default=None)
    ap.add_argument("--keys", default=None)
    ap.add_argument("--signatures", default=None)
    a = ap.parse_args(argv)
    blocks = ENABLED if a.blocks is None else [b for b in a.blocks.split(",") if b]
    for b in blocks:
        if b not in ("LEVEL255", "EVTOTAL", "REMATCH", "FACILITY255", "FACILITYHACKMONS"):
            raise SystemExit("unknown block " + b)
    man = json.load(open(os.path.join(caps67.Q7, "manifest.json")))
    recs = [r for r in man["built"] if r["variant"] == caps67.Q7_VARIANT and r["key"] in FAMILY]
    if a.keys:
        ks = a.keys.split(",")
        recs = [r for r in recs if r["key"] in ks]
    ctx = caps67.Ctx()
    os.makedirs(a.out, exist_ok=True)
    reports, refused, sig_rows = [], [], []
    for r in recs:
        try:
            rep = build(ctx, r, blocks, a.out, sig_rows)
            reports.append(rep)
            print("%-5s %-5s %-50s built" % (r["key"], r["label"], ",".join(blocks) or "-"))
        except Refused as e:
            refused.append(dict(key=r["key"], label=r["label"], reason=str(e)))
            print("%-5s %-5s REFUSED %s" % (r["key"], r["label"], e))
    json.dump(dict(tool="post67", q7=caps67.Q7_VARIANT, blocks=blocks, modes=dict(REMATCH=REMATCH_TEAMS_MODE, FACILITYHACKMONS=FACILITY_SETS_MODE), ladder=dict(rounds=REMATCH_LADDER, after=REMATCH_AFTER, teams=REMATCH_TEAMS),
                   built=reports, refused=refused), open(os.path.join(a.out, "post-manifest.json"), "w"), indent=1, default=str)
    if a.signatures:
        json.dump(sig_rows, open(a.signatures, "w"), indent=1)
    return 1 if refused else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
