#!/usr/bin/env python3
import argparse
import hashlib
import json
import struct
import sys

CHAMPION = 0x0960
CMP_LT, CMP_EQ, CMP_GT, CMP_LE, CMP_GE, CMP_NE, CMP_OR, CMP_AND, CMP_STACK = 0, 1, 2, 3, 4, 5, 6, 7, 0xFF
ENTRIES_END = 0xFD13

BASE_CMDS = {
    "VMNop": (0, []), "VMHalt": (2, []), "VMCall": (4, ["rel"]), "VMReturn": (5, []),
    "VMStackPushConst": (8, ["u16"]), "VMStackPush": (9, ["u16"]), "VMStackPop": (10, ["u16"]),
    "VMStackPushFlag": (16, ["u16"]), "VMStackCmp": (17, ["u16"]), "WorkCmpConst": (25, ["u16", "u16"]),
    "VMJump": (30, ["rel"]), "VMJumpIf": (31, ["u8", "rel"]), "FlagSet": (35, ["u16"]), "FlagReset": (36, ["u16"]),
    "WorkSetConst": (40, ["u16", "u16"]), "ActorsPauseAll": (46, []), "ActorsUnpauseAll": (47, []),
    "FinishAllEvents": (48, []), "ItemCheckAmount": (184, ["u16", "u16", "u16"]), "RTCallGlobal": (28, ["u16"]),
    "LastKeyWait": (50, []), "MsgWinCloseAll": (63, []), "ActorSetEyeToEye": (116, []),
    "ActorSetGPos": (109, ["u16", "u16", "u16", "u16", "u16"]),
    "WorkAnd": (18, ["u16", "u16"]), "WorkOr": (19, ["u16", "u16"]), "WorkGet": (41, ["u16", "u16"]),
    "PokePartyGetCount": (259, ["u16", "u16"]), "ActorMsg": (60, ["u16", "u16", "u16", "u16", "u16"]),
    "ActorMsgClose": (62, []),
}
SE_MESSAGE = 0x547
GIVE_ITEM_GLOBAL = 2805
PERM_SIG = bytes([7, 7, 7, 1] + [7] * 44 + [7] + [1] * 15)
PERM_OVERLAY = {"bw1": 10, "bw2": 12}
EVENTS_ARC = {"bw1": "a/1/2/5", "bw2": "a/1/2/6"}
KIND_LEVEL = {2: 2, 3: 1, 4: 1}
BW2_CMDS = dict(BASE_CMDS, **{
    "SEPlay": (166, ["u16"]), "PVPlay": (171, ["u16", "u16"]), "PVWait": (172, []), "GameGetVersion": (224, ["u16"]),
    "CallWildBattle": (372, ["u16", "u16", "u16"]), "CallWildBattleEnd": (373, []), "CallWildLose": (374, []),
    "WildBattleIsVictory": (375, ["u16"]), "WildBattleGetResult": (376, ["u16"]),
    "PokePartyFindEx": (525, ["u16", "u16", "u16", "u16"]), "CallUnovaLinkKeyUnlock": (688, ["u16"]),
})
BW1_CMDS = dict(BASE_CMDS, **{
    "SEPlay": (166, ["u16"]), "PVPlay": (171, ["u16", "u16"]), "PVWait": (172, []), "GameGetVersion": (224, ["u16"]),
    "CallWildBattle": (376, ["u16", "u16", "u16"]), "CallWildBattleEnd": (377, []), "CallWildLose": (378, []),
    "WildBattleIsVictory": (379, ["u16"]), "WildBattleGetResult": (380, ["u16"]),
    "SpawnMovePokemonIfInactive": (444, ["u16"]), "PokePartyFindEx": (544, ["u16", "u16", "u16", "u16"]),
})
SIZES = {"u8": 1, "u16": 2, "rel": 4}
VERSION_BLACK = 21
VERSION_BLACK2 = 23
OV332_CITY_BRANCH = bytes.fromhex("e8688168022902d0a859")
OV332_CITY_BRANCH_AT = 6
THUMB_NOP = bytes.fromhex("c046")


class PatchError(Exception):
    pass


def u16(d, o):
    return struct.unpack_from("<H", d, o)[0]


def u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


def s32(d, o):
    return struct.unpack_from("<i", d, o)[0]


def crc16(data):
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc


class Rom:
    def __init__(self, data):
        self.d = bytearray(data)
        self.fnt_off, self.fnt_sz, self.fat_off, self.fat_sz = struct.unpack_from("<IIII", self.d, 0x40)
        self.paths = {}
        self._walk(0xF000, "")
        self.code = bytes(self.d[0xC:0x10]).decode("latin1")

    def _walk(self, dir_id, prefix):
        off, first, _ = struct.unpack_from("<IHH", self.d, self.fnt_off + 8 * (dir_id & 0xFFF))
        p = self.fnt_off + off
        fid = first
        while True:
            b = self.d[p]
            p += 1
            if b == 0:
                break
            n = b & 0x7F
            name = self.d[p:p + n].decode("latin1")
            p += n
            if b & 0x80:
                sub = u16(self.d, p)
                p += 2
                self._walk(sub, prefix + name + "/")
            else:
                self.paths[prefix + name] = fid
                fid += 1

    def fat(self, fid):
        return struct.unpack_from("<II", self.d, self.fat_off + 8 * fid)

    def file(self, path):
        a, b = self.fat(self.paths[path])
        return bytes(self.d[a:b])

    def data_end(self):
        n = self.fat_sz // 8
        end = max(self.fat(i)[1] for i in range(n))
        end = max(end, u32(self.d, 0x80))
        if self.d[0x12] & 2:
            end = max(end, u32(self.d, 0x210))
        return end

    def replace_file(self, path, data):
        return self.replace_fid(self.paths[path], data, path)

    def replace_fid(self, fid, data, label=None):
        old_a, old_b = self.fat(fid)
        starts = [self.fat(i)[0] for i in range(self.fat_sz // 8) if i != fid]
        nxt = min([s for s in starts if s >= old_b] + [len(self.d)])
        twl_start = u32(self.d, 0x1C0) if self.d[0x12] & 2 else 0
        if twl_start and old_b <= twl_start:
            nxt = min(nxt, twl_start)
        room = nxt - old_a
        if len(data) <= old_b - old_a or (len(data) <= room and
                                           all(x == 0xFF for x in self.d[old_b:old_a + len(data)])):
            end = max(old_b, old_a + len(data))
            self.d[old_a:old_a + len(data)] = data
            self.d[old_a + len(data):end] = b"\xff" * (end - old_a - len(data))
            struct.pack_into("<II", self.d, self.fat_off + 8 * fid, old_a, old_a + len(data))
            return ("in_place", old_a)
        used = u32(self.d, 0x80)
        twl = self.d[0x12] & 2
        twl_start = u32(self.d, 0x1C0) if twl else 0
        cands = []
        ntr_end = max([used] + [e for s, e in (self.fat(i) for i in range(self.fat_sz // 8))
                                if not twl_start or e <= twl_start])
        gap_a = (ntr_end + 0x1FF) & ~0x1FF
        if twl and twl_start and gap_a + len(data) <= twl_start:
            cands.append(("below_twl", gap_a))
        cands.append(("after_data", (self.data_end() + 0x1FF) & ~0x1FF))
        capacity = 0x20000 << self.d[0x14]
        for where, a in cands:
            b = a + len(data)
            if b > capacity:
                continue
            if b > len(self.d):
                self.d += b"\xff" * (b - len(self.d))
            if any(x != 0xFF for x in self.d[a:b]):
                continue
            self.d[a:b] = data
            self.d[old_a:old_b] = b"\xff" * (old_b - old_a)
            struct.pack_into("<II", self.d, self.fat_off + 8 * fid, a, b)
            if where == "below_twl":
                struct.pack_into("<I", self.d, 0x80, max(used, b))
            elif twl:
                struct.pack_into("<I", self.d, 0x210, max(u32(self.d, 0x210), b))
            else:
                struct.pack_into("<I", self.d, 0x80, max(used, b))
            struct.pack_into("<H", self.d, 0x15E, crc16(self.d[0:0x15E]))
            return (where, a)
        raise PatchError("no 0xFF space for %s (%d bytes)" % (label or fid, len(data)))

    def overlay_entry(self, ov_id):
        ovt_off, ovt_sz = struct.unpack_from("<II", self.d, 0x50)
        for i in range(ovt_sz // 32):
            e = list(struct.unpack_from("<8I", self.d, ovt_off + 32 * i))
            if e[0] == ov_id:
                return ovt_off + 32 * i, e
        raise PatchError("overlay %d not in the ARM9 overlay table" % ov_id)


def blz_decompress(data):
    data = bytearray(data)
    if len(data) < 8:
        raise PatchError("compressed overlay too short")
    hdr = u32(data, len(data) - 8)
    extra = u32(data, len(data) - 4)
    if extra == 0:
        return bytes(data)
    end = hdr & 0xFFFFFF
    hl = hdr >> 24
    clen = len(data)
    out = bytearray(clen + extra)
    out[:clen] = data
    src = clen - hl
    dst = len(out)
    lo = clen - end
    while src > lo:
        src -= 1
        flags = out[src]
        for _ in range(8):
            if src <= lo:
                break
            if flags & 0x80:
                src -= 2
                v = out[src] | (out[src + 1] << 8)
                ln = (v >> 12) + 3
                disp = (v & 0xFFF) + 3
                for _ in range(ln):
                    dst -= 1
                    out[dst] = out[dst + disp]
            else:
                src -= 1
                dst -= 1
                out[dst] = out[src]
            flags = (flags << 1) & 0xFF
    if dst != lo:
        raise PatchError("compressed overlay did not decode cleanly")
    return bytes(out)


def narc_parse(d):
    if d[:4] != b"NARC":
        raise PatchError("not a NARC")
    ver = u16(d, 6)
    btaf = 0x10
    if d[btaf:btaf + 4] != b"BTAF":
        raise PatchError("NARC without BTAF")
    fat_size = u32(d, btaf + 4)
    count = u32(d, btaf + 8)
    ents = [struct.unpack_from("<II", d, btaf + 12 + 8 * i) for i in range(count)]
    btnf = btaf + fat_size
    btnf_size = u32(d, btnf + 4)
    fntb = bytes(d[btnf:btnf + btnf_size])
    gmif = btnf + btnf_size
    img = gmif + 8
    return [bytes(d[img + a:img + b]) for a, b in ents], fntb, ver


def narc_build(files, fntb, ver, dedup=False):
    fat = bytearray()
    img = bytearray()
    seen = {}
    for f in files:
        if dedup and f in seen:
            fat += struct.pack("<II", seen[f], seen[f] + len(f))
            continue
        while len(img) % 4:
            img += b"\xff"
        seen[f] = len(img)
        fat += struct.pack("<II", len(img), len(img) + len(f))
        img += f
    while len(img) % 4:
        img += b"\xff"
    btaf = b"BTAF" + struct.pack("<II", 12 + len(fat), len(files)) + bytes(fat)
    gmif = b"GMIF" + struct.pack("<I", 8 + len(img)) + bytes(img)
    total = 16 + len(btaf) + len(fntb) + len(gmif)
    return b"NARC" + struct.pack("<HHIHH", 0xFFFE, ver, total, 16, 3) + btaf + fntb + gmif


class Asm:
    def __init__(self, cmds):
        self.cmds = cmds
        self.items = []

    def __getattr__(self, name):
        if name in self.__dict__.get("cmds", {}):
            return lambda *a: self.items.append(("op", name, a))
        raise AttributeError(name)

    def label(self, name):
        self.items.append(("label", name))

    def raw(self, data):
        self.items.append(("raw", bytes(data)))

    def if_flag_clear_goto(self, flag, target):
        self.VMStackPushFlag(flag)
        self.VMStackPushConst(1)
        self.VMStackCmp(CMP_EQ)
        self.VMJumpIf(CMP_STACK, target)

    def if_flag_set_goto(self, flag, target):
        self.VMStackPushFlag(flag)
        self.VMStackPushConst(0)
        self.VMStackCmp(CMP_EQ)
        self.VMJumpIf(CMP_STACK, target)

    def unless_var_goto(self, var, cmp, value, target):
        self.VMStackPush(var)
        self.VMStackPushConst(value)
        self.VMStackCmp(cmp)
        self.VMJumpIf(CMP_STACK, target)

    def goto_if_any_bits(self, var, mask, target):
        self.WorkGet(CH_TMP, var)
        self.WorkAnd(CH_TMP, mask)
        self.unless_var_goto(CH_TMP, CMP_EQ, 0, target)

    def goto_if_all_bits(self, var, mask, target):
        self.WorkGet(CH_TMP, var)
        self.WorkAnd(CH_TMP, mask)
        self.unless_var_goto(CH_TMP, CMP_NE, mask, target)

    def size(self):
        n = 0
        for it in self.items:
            if it[0] == "op":
                n += 2 + sum(SIZES[k] for k in self.cmds[it[1]][1])
            elif it[0] == "raw":
                n += len(it[1])
        return n

    def assemble(self, base):
        labels = {}
        pc = base
        for it in self.items:
            if it[0] == "label":
                labels[it[1]] = pc
            elif it[0] == "raw":
                pc += len(it[1])
            else:
                pc += 2 + sum(SIZES[k] for k in self.cmds[it[1]][1])
        out = bytearray()
        pc = base
        for it in self.items:
            if it[0] == "label":
                continue
            if it[0] == "raw":
                out += it[1]
                pc += len(it[1])
                continue
            _, name, args = it
            cid, kinds = self.cmds[name]
            if len(args) != len(kinds):
                raise PatchError("%s takes %d arguments" % (name, len(kinds)))
            out += struct.pack("<H", cid)
            pc += 2
            for k, a in zip(kinds, args):
                if k == "u8":
                    out += struct.pack("<B", a)
                    pc += 1
                elif k == "u16":
                    out += struct.pack("<H", a & 0xFFFF)
                    pc += 2
                else:
                    tgt = a[1] if isinstance(a, tuple) else labels[a]
                    pc += 4
                    out += struct.pack("<i", tgt - pc)
        return bytes(out)


class ScriptFile:
    def __init__(self, data):
        self.entries = []
        p = 0
        while True:
            if p + 2 > len(data):
                raise PatchError("script file without entry terminator")
            if u16(data, p) == ENTRIES_END:
                break
            self.entries.append(p + 4 + s32(data, p))
            p += 4
        self.header_end = p + 2
        self.orig_n = len(self.entries)
        self.data = bytearray(data)
        self.added = []
        self.redirects = {}

    def plan(self, new_entries):
        self._planned_new = new_entries


class MapScripts:
    def __init__(self, data):
        self.entries = []
        self.tables = []
        p = 0
        while True:
            kind = u16(data, p)
            if kind == 0:
                break
            if kind == 1:
                t = p + 6 + s32(data, p + 2)
                rows = []
                q = t
                while u16(data, q) != 0:
                    rows.append(struct.unpack_from("<HHH", data, q))
                    q += 6
                self.entries.append([1, rows])
            else:
                self.entries.append([kind, u32(data, p + 2)])
            p += 6

    def get(self, kind):
        for e in self.entries:
            if e[0] == kind:
                return e
        return None

    def build(self):
        n = len(self.entries)
        head_len = 6 * n + 2
        tables = bytearray()
        head = bytearray()
        for i, (kind, val) in enumerate(self.entries):
            if kind == 1:
                tpos = head_len + len(tables)
                head += struct.pack("<Hi", 1, tpos - (6 * i + 6))
                for r in val:
                    tables += struct.pack("<HHH", *r)
                tables += struct.pack("<H", 0)
            else:
                head += struct.pack("<HI", kind, val)
        head += struct.pack("<H", 0)
        out = head + tables
        while len(out) % 4:
            out += b"\x00"
        return bytes(out)


def used_local_flags(data, cmds):
    used = set()
    for name in ("FlagSet", "FlagReset", "VMStackPushFlag"):
        cid = cmds[name][0]
        for p in range(0, len(data) - 3):
            if u16(data, p) == cid:
                v = u16(data, p + 2)
                if 0 < v < 0x63:
                    used.add(v)
    return used


def pick_local_flag(data, cmds, avoid=()):
    used = used_local_flags(data, cmds) | set(avoid)
    for f in range(0x5F, 0x40, -1):
        if f not in used:
            return f
    raise PatchError("no free map-local flag")


def used_local_vars(data, cmds):
    used = set()
    ids = [cmds[n][0] for n in ("VMStackPush", "VMStackPop", "WorkSetConst", "WorkCmpConst")] + [41, 42, 43]
    for p in range(0, len(data) - 3):
        if u16(data, p) in ids:
            v = u16(data, p + 2)
            if 0x4000 <= v <= 0x401F:
                used.add(v)
    return used


def pick_local_var(data, cmds, avoid=()):
    used = used_local_vars(data, cmds) | set(avoid)
    for v in range(0x401E, 0x4000, -1):
        if v not in used:
            return v
    raise PatchError("no free map-local work variable")


def zone_npcs(rom, game, zone):
    hdr = narc_parse(rom.file("a/0/1/2"))[0][0]
    ev = narc_parse(rom.file(EVENTS_ARC[game]))[0]
    e = u16(hdr, zone * 0x30 + 0x16)
    d = ev[e]
    if len(d) < 8:
        return []
    c = d[4:8]
    pos = 8 + 20 * c[0]
    out = []
    for _ in range(c[1]):
        v = struct.unpack_from("<12HI8s", d, pos)
        pos += 36
        out.append({"id": v[0], "flag": v[4], "script": v[5]})
    return out


def find_perm_table(rom, game):
    at, e = rom.overlay_entry(PERM_OVERLAY[game])
    a, b = rom.fat(e[6])
    data = bytes(rom.d[a:b])
    raw = blz_decompress(data) if e[7] >> 24 & 1 else data
    p = raw.find(PERM_SIG)
    if p < 0 or raw.find(PERM_SIG, p + 1) >= 0:
        raise PatchError("script permission table not found once in overlay %d" % PERM_OVERLAY[game])
    return raw[p:p + 1024]


BW1_RECURRING = [
    {"name": "Virizion", "battle": (640, 42), "hide": 0x28B, "caught": 0xA8},
    {"name": "Terrakion", "battle": (639, 42), "hide": 0x28A, "caught": 0xA7},
    {"name": "Cobalion", "battle": (638, 42), "hide": 0x289, "caught": 0xA6},
    {"name": "Volcarona", "battle": (637, 70), "hide": 0x32A, "caught": 0x15C},
    {"name": "Kyurem", "battle": (646, 75), "hide": 0x321, "caught": 0x152},
    {"name": "Reshiram/Zekrom (Dragonspiral)", "battle": (643, 50), "hide": 0x2FE, "caught": 0x133,
     "member_hint": 426},
    {"name": "Landorus", "battle": (645, 70), "hide": 0x2EE, "caught": 0x139},
    {"name": "Victini", "battle": (494, 15), "state": (0x4091, CMP_GE, 3, 2)},
]
ICA = "ItemCheckAmount"
PFX = "PokePartyFindEx"
BW1_GATE_HOOKS = [
    {"name": "Liberty Pass (Castelia harbor)", "member": 72, "offset": 0x17F, "cmd": ICA, "args": (574, 1, 0x8010),
     "result": 0x8010},
    {"name": "Liberty Pass (Liberty Garden)", "member": 474, "offset": 0x301, "cmd": ICA, "args": (574, 1, 0x8010),
     "result": 0x8010},
    {"name": "Lock Capsule (Mr. Lock, TM95)", "member": 100, "offset": 0x267, "cmd": ICA, "args": (533, 1, 0x8010),
     "result": 0x8010},
    {"name": "Zorua: Celebi check (Castelia, first talk)", "member": 94, "offset": 0x45, "cmd": PFX,
     "args": (251, 0, 0x8020, 0x8010), "result": 0x8010},
    {"name": "Zorua: Celebi check (Castelia, later talk)", "member": 94, "offset": 0x669, "cmd": PFX,
     "args": (251, 0, 0x8020, 0x8010), "result": 0x8010},
    {"name": "Zoroark: beast check (Lostlorn Forest entry)", "member": 770, "offset": 0x7F, "cmd": PFX,
     "args": (244, 0, 0x8023, 0x8024), "result": 0x8024},
    {"name": "Zoroark: beast check (Lostlorn Forest talk)", "member": 770, "offset": 0x208, "cmd": PFX,
     "args": (244, 0, 0x8028, 0x8029), "result": 0x8029},
    {"name": "Zoroark: beast check (Lostlorn Forest scene)", "member": 770, "offset": 0x4ED, "cmd": PFX,
     "args": (244, 0, 0x8030, 0x8033), "result": 0x8033},
]
BW1_ROAMER = {"name": "Tornadus (Black) / Thundurus (White) roaming", "member": 674, "state": 0x40C0,
              "state_done": 3, "slot_black": 1, "slot_white": 0,
              "species_black": 641, "species_white": 642}
BW1_STATUES = {"name": "Darmanitan statues (Route 4)", "species": 555, "level": 35, "count": 5}
BW1_PLACEMENTS = [
    {"name": "Meloetta", "member": 106, "species": 648, "level": 10, "entry": 1},
    {"name": "Genesect", "member": 478, "species": 649, "level": 10, "entry": 2},
]
BW1_GIFTS = [
    {"name": "Larvesta Egg (Route 18)", "member": 776, "flag": 0x13B, "species": 636},
    {"name": "Magikarp gift", "member": 526, "flag": 0x153, "species": 129},
    {"name": "Exp. Share", "member": 92, "flag": 0xA3, "item": 216},
    {"name": "Exp. Share (second giver)", "member": 238, "flag": 0xFB, "item": 216},
    {"name": "Soothe Bell", "member": 178, "flag": 0x16E, "item": 218},
    {"name": "Prism Scale", "member": 826, "flag": 0x167, "item": 537},
    {"name": "Scope Lens", "member": 90, "flag": 0xBF, "item": 232},
    {"name": "Eviolite", "member": 116, "flag": 0x148, "item": 538},
    {"name": "Macho Brace", "member": 184, "flag": 0x16F, "item": 215},
    {"name": "Float Stone", "member": 248, "flag": 0x144, "item": 539},
]
BW1_STORY_REARM = [
    {"name": "Amulet Coin (story giver, zone 30)", "member": 60, "entry": 1, "var": 0x40C4, "done": 5, "rearm": 4,
     "item": 223},
    {"name": "Pansage/Pansear/Panpour (Dreamyard)", "member": 304, "entry": 1, "var": 0x4083, "done": 2, "rearm": 1,
     "species": 511},
]
BW1_STORY_TALKGIVE = [
    {"name": "Lucky Egg (Professor Juniper, zone 195)", "member": 390, "entry": 6, "item": 231, "bring_back": 0x248,
     "reposition": [(1, 0x10, 0, 0x2B, 2), (0, 0x0F, 0, 0x28, 2)]},
]
BW1_SCENE_REPLAYS = [
    {"name": "Master Ball (Professor Juniper scene, zone 120)", "member": 240, "var": 0x40B8, "done": 2, "trigger": 1,
     "flags": [], "unless_item": 1, "item": 1},
]

BW2_RECURRING = [
    {"name": "Cobalion", "member": 740, "battle": (638, 65), "hide": 0x322, "caught": 0x12F},
    {"name": "Virizion", "member": 730, "battle": (640, 65), "hide": 0x321, "caught": 0x12D},
    {"name": "Terrakion", "member": 948, "battle": (639, 65), "hide": 0x32A, "caught": 0x14A},
    {"name": "Volcarona", "member": 364, "battle": (637, 65), "hide": 0x3A0, "caught": 0x193},
    {"name": "Regice", "member": 1224, "battle": (378, 65), "hide": 0x399, "caught": 0x18F},
    {"name": "Regirock", "member": 1222, "battle": (377, 65), "hide": 0x39A, "caught": 0x190},
    {"name": "Registeel", "member": 1226, "battle": (379, 65), "hide": 0x39B, "caught": 0x191},
    {"name": "Regigigas", "member": 1018, "battle": (486, 68), "hide": 0x39C, "caught": 0x192},
    {"name": "Haxorus (Nature Preserve)", "member": 1168, "battle": None, "hide": 0x3B2, "caught": 0x1A4},
    {"name": "Crustle (Seaside Cave)", "member": 1030, "battle": (558, 42), "hide": 0x364, "caught": None},
    {"name": "Reshiram/Zekrom (Dragonspiral)", "member": 426, "battle": (644, 70), "hide": 0x29B, "caught": 0xEA,
     "require_var": (0x411B, CMP_EQ, 2)},
    {"name": "Kyurem (Giant Chasm)", "member": 1208, "battle": (646, 70), "hide": 0x3EC, "caught": 0xF9,
     "require_flag": 0x1E0, "also_set": 0x3EB},
    {"name": "Uxie", "member": 32, "battle": (480, 65), "state": (0x4116, CMP_EQ, 3, 1), "caught": 0x18C},
    {"name": "Mesprit", "member": 684, "battle": (481, 65), "state": (0x4117, CMP_EQ, 3, 1), "caught": 0x18D},
    {"name": "Azelf", "member": 950, "battle": (482, 65), "state": (0x4118, CMP_EQ, 3, 1), "caught": 0x18E},
    {"name": "Cresselia", "member": 526, "battle": (488, 68), "state": (0x4073, CMP_EQ, 3, 1), "caught": 0x17B},
    {"name": "Heatran (Reversal Mountain B2)", "member": 1068, "battle": (485, 68), "state": (0x4074, CMP_EQ, 3, 1),
     "caught": 0x17C},
    {"name": "Heatran (Reversal Mountain W2)", "member": 1080, "battle": (485, 68), "state": (0x4074, CMP_EQ, 3, 1),
     "caught": 0x17C},
    {"name": "Latias/Latios (Dreamyard)", "member": 304, "battle": (381, 68), "state": (0x410C, CMP_EQ, 6, 0),
     "caught": 0x176, "also_set": 0x40D},
    {"name": "Jellicent (Undella Bay)", "member": 480, "battle": (593, 40), "hide": 0x387, "caught": 0xAD7},
    {"name": "Mandibuzz (Route 4, White 2)", "member": 652, "battle": (630, 25), "hide": 0x386, "caught": 0xAD6},
    {"name": "Braviary (Route 4, Black 2)", "member": 1102, "battle": (628, 25), "hide": 0x386, "caught": 0xAD6},
]
BW2_GIFTS = [
    {"name": "Happiny Egg", "member": 54, "flag": 0x1B5, "species": 440},
    {"name": "Deerling", "member": 664, "flag": 0x1AA, "species": 585},
    {"name": "Eevee", "member": 988, "flag": 0x18A, "species": 133},
    {"name": "Scope Lens", "member": 90, "flag": 0x8F, "item": 232},
    {"name": "Amulet Coin", "member": 98, "flag": 0x17E, "item": 223},
    {"name": "Eviolite", "member": 116, "flag": 0xF4, "item": 538},
    {"name": "Soothe Bell", "member": 178, "flag": 0x106, "item": 218},
    {"name": "Macho Brace", "member": 184, "flag": 0x107, "item": 215},
    {"name": "Exp. Share", "member": 238, "flag": 0xC9, "item": 216},
    {"name": "Float Stone", "member": 248, "flag": 0xF0, "item": 539},
    {"name": "Prism Scale", "member": 826, "flag": 0x127, "item": 537},
    {"name": "Master Ball (post-Champion giver)", "member": 1110, "flag": 0x1AD, "item": 1},
    {"name": "Zorua (Rood, Driftveil)", "member": 208, "flags": [0x121, 0x2CA], "species": 570},
    {"name": "Shiny Gible/Dratini (Floccesy, Black Tower/White Treehollow reward)", "member": 880, "flags": [0x3E4],
     "species": 443, "cond": (0x4144, CMP_GE, 1)},
    {"name": "Magikarp (Marvelous Bridge salesman)", "member": 526, "flags": [0xFA], "species": 129},
]
BW2_STORY_REARM = []
BW2_STORY_TALKGIVE = [
    {"name": "Lucky Egg (Professor Juniper, Celestial Tower)", "member": 676, "entry": 2, "item": 231,
     "bring_back": 0x2FE},
]
BW2_SCENE_REPLAYS = [
    {"name": "Exp. Share (Battle Company janitor)", "member": 88, "var": 0x40FC, "done": 1, "trigger": 0,
     "flags": [0x354], "unless_item": 216, "item": 216},
]
BW2_PLACEMENTS = [
    {"name": "Victini", "member": 474, "species": 494, "level": 15, "entry": 4, "sig": (0x400A,),
     "trigger_var": 0x400A},
    {"name": "Keldeo", "member": 1228, "species": 647, "level": 10, "entry": 1},
    {"name": "Meloetta", "member": 106, "species": 648, "level": 10, "entry": 1},
    {"name": "Genesect", "member": 478, "species": 649, "level": 10, "entry": 2},
]
BW2_KEYS = {"member": 856, "local_var": 0x4018, "given_flag": 0x0448}

CH_MODE, CH_LEGACY, CH_SEL, CH_TMP = 0x8050, 0x8051, 0x8052, 0x8053
NO_ROOM_TEXT = "You have no room in your party!"
STARTER_SPECIES = (495, 498, 501)
CHOICES = {
    "bw1": {
        "var": 0x40F4,
        "no_room": (279, 30),
        "menus": [
            {"name": "Cover Fossil / Plume Fossil (Backpacker, Relic Castle)", "member": 320, "flag": 0x91,
             "check": 0x65, "menu": [(0xAA, 6, 0, 0), (0xB2, 7, 1, 1), (0x189, 6, 0, 0), (0x191, 7, 1, 1)],
             "give": [(0xF9, 572, 0), (0x144, 573, 1), (0x1D8, 572, 0), (0x223, 573, 1)], "bits": [6, 7]},
            {"name": "Miracle Seed / Mystic Water / Charcoal (Nacrene City warehouse)", "member": 50, "flag": 0x12D,
             "check": 0x1C, "menu": [(0x57, 7, 1, 0), (0x5F, 8, 2, 1), (0x67, 9, 3, 2)],
             "give": [(0x1AD, 239, 0), (0x1F8, 243, 1), (0x243, 249, 2)], "bits": [8, 9, 10]},
            {"name": "Leaf Stone / Fire Stone / Water Stone (Striaton City)", "member": 80, "flag": 0x10D,
             "check": 0x179, "menu": [(0x1D0, 5, 1, 0), (0x1D8, 6, 2, 1), (0x1E0, 7, 3, 2)],
             "give": [(0x30D, 85, 0), (0x368, 82, 1), (0x3C3, 84, 2)], "bits": [11, 12, 13]},
        ],
        "starters": {"name": "Snivy / Tepig / Oshawott (gift box, player's room)", "member": 782, "entry": 9,
                     "state": 0x4081, "state_done": 2, "bits": [0, 1, 2], "prelude": (0x1E8, 0x1EE),
                     "msg": (0x21D, 0x228), "ui": [(0x228, 0x240), (0x258, 0x25C)], "choice": 0x8020,
                     "species_var": 0x8021, "word": [(0x281, 0x286), (0x2B1, 0x2B6), (0x2CE, 0x2D3)],
                     "give": (0x2D3, 0x2F0), "select_cmd": 339, "add_cmd": 268, "actor": 0xFF, "pos": 0},
        "monkeys": {"name": "Panpour / Pansage / Pansear (Dreamyard)", "member": 304, "entry": 1,
                    "state": 0x4083, "state_done": 2, "sub": 0x186, "prelude": (0xC8, 0xD0),
                    "selector_sites": [0x186, 0x1AE, 0x243, 0x274], "done_site": 0x319, "bits": [3, 4, 5],
                    "species": (515, 511, 513)},
    },
    "bw2": {
        "var": 0x415C,
        "no_room": (430, 12),
        "menus": [
            {"name": "Cover Fossil / Plume Fossil (Lenora, Nacrene Museum)", "member": 38, "flag": 0x1BD,
             "check": 0x4C, "menu": [(0x9B, 2, 0, 0), (0xA3, 3, 1, 1)],
             "give": [(0x101, 572, 0), (0x187, 573, 1)], "bits": [6, 7],
             "record": [(34, 0x4CF, 572, 0), (34, 0x555, 573, 1)]},
            {"name": "Miracle Seed / Mystic Water / Charcoal (Castelia City, Battle Company)", "member": 88,
             "flag": 0x169, "check": 0xA2, "menu": [(0xE3, 0xB, 0, 0), (0xEB, 0xC, 1, 1), (0xF3, 0xD, 2, 2)],
             "give": [(0x151, 239, 0), (0x1E7, 243, 1), (0x27D, 249, 2)], "bits": [8, 9, 10]},
        ],
        "starters": {"name": "Snivy / Tepig / Oshawott (Bianca's case, Aspertia City lookout)", "member": 854,
                     "entry": 7, "state": 0x40A1, "state_done": 4, "bits": [0, 1, 2], "prelude": None,
                     "msg": (0x53E, 0x54C), "ui": [(0x54C, 0x568)], "choice": 0x8024, "species_var": 0x8025,
                     "word": [(0x58D, 0x597), (0x5C2, 0x5CC), (0x5E4, 0x5EE)], "give": (0x5EE, 0x60B),
                     "select_cmd": 339, "add_cmd": 268, "actor": 2, "pos": 1},
        "monkeys": None,
    },
}


def text_line(rom, file_no, line):
    data = narc_parse(rom.file("a/0/0/3"))[0][file_no]
    n = u16(data, 2)
    if line >= n:
        return None
    base = u32(data, 0xC)
    off, cnt = struct.unpack_from("<IH", data, base + 4 + 8 * line)
    key = (0x7C89 + line * 0x2983) & 0xFFFF
    out = []
    for i in range(cnt):
        c = u16(data, base + off + 2 * i) ^ key
        key = ((key << 3) | (key >> 13)) & 0xFFFF
        if c == 0xFFFF:
            break
        out.append(chr(c) if 0x20 <= c < 0x7F else "\x00")
    return "".join(out)


def flow_targets(data):
    out = set()
    for p in range(len(data) - 6):
        c = u16(data, p)
        if c in (4, 30) and p + 6 <= len(data):
            out.add(p + 6 + s32(data, p + 2))
        elif c in (31, 32) and p + 7 <= len(data):
            out.add(p + 7 + s32(data, p + 3))
    return out


def find_battle(members, cmds, species, level):
    cid = cmds["CallWildBattle"][0]
    pat = struct.pack("<HHH", cid, species, level)
    return [i for i, m in enumerate(members) if pat in m]


def zones_for(rom, script_member):
    hdr = narc_parse(rom.file("a/0/1/2"))[0][0]
    out = []
    for z in range(len(hdr) // 0x30):
        s, ms = struct.unpack_from("<HH", hdr, z * 0x30 + 6)
        if s == script_member:
            out.append((z, ms))
    return out


class Patcher:
    def __init__(self, rom):
        self.rom = rom
        code = rom.code
        if code in ("IRBO", "IRAO"):
            self.game = "bw1"
            self.cmds = BW1_CMDS
            self.arc = "a/0/5/7"
        elif code in ("IREO", "IRDO"):
            self.game = "bw2"
            self.cmds = BW2_CMDS
            self.arc = "a/0/5/6"
        else:
            raise PatchError("unsupported game code %s" % code)
        self.members, self.fntb, self.ver = narc_parse(rom.file(self.arc))
        self.files = {}
        self.maps = {}
        self.onload = {}
        self.report = {"game": code, "edits": []}
        self.gifts = True
        self.city = True
        self.scenes = False
        self.choices = True
        self.only_choices = False
        self.local_taken = {}
        self.perm = None
        self.flow = {}

    def sf(self, i):
        if i not in self.files:
            self.files[i] = ScriptFile(self.members[i])
            self.files[i].plan(0)
        return self.files[i]

    def ms(self, i):
        if i not in self.maps:
            self.maps[i] = MapScripts(self.members[i])
        return self.maps[i]

    def asm(self):
        return Asm(self.cmds)

    def resolve(self, item):
        if item.get("battle"):
            hits = find_battle(self.members, self.cmds, *item["battle"])
            want = item.get("member", item.get("member_hint"))
            if want is not None and want in hits:
                return want
            if want is not None and not hits:
                raise PatchError("%s: battle %s not found" % (item["name"], item["battle"]))
            if len(hits) == 1:
                return hits[0]
            if want is not None and want not in hits:
                raise PatchError("%s: expected member %d, found %s" % (item["name"], want, hits))
            raise PatchError("%s: ambiguous %s" % (item["name"], hits))
        return item["member"]

    def add_onload(self, member, block, kind=2):
        self.onload.setdefault((member, kind), []).append(block)

    def local_flag(self, member):
        taken = self.local_taken.setdefault(member, set())
        f = pick_local_flag(self.members[member], self.cmds, taken)
        taken.add(f)
        return f

    def check_level(self, a, level, what, native_raw=False):
        if self.perm is None:
            self.perm = find_perm_table(self.rom, self.game)
        bad = []
        for it in a.items:
            if it[0] == "op":
                cid = self.cmds[it[1]][0]
                if not self.perm[cid] >> level & 1:
                    bad.append("%s (%d)" % (it[1], cid))
            elif it[0] == "raw" and not native_raw:
                raise PatchError("%s: raw bytes in a level-%d script cannot be checked" % (what, level))
        if bad:
            raise PatchError("%s: not allowed at script level %d: %s" % (what, level, ", ".join(sorted(set(bad)))))

    def finish_onload(self):
        for (member, kind), blocks in sorted(self.onload.items()):
            zones = zones_for(self.rom, member)
            if not zones:
                raise PatchError("no zone uses script file %d" % member)
            sf = self.sf(member)
            map_members = sorted(set(ms for _, ms in zones))
            for mm in map_members:
                table = self.ms(mm)
                prev = table.get(kind)
                chained = prev[1] if prev is not None else None
                separate = prev is not None and not 1 <= prev[1] <= sf.orig_n
                if separate and self.game != "bw2":
                    raise PatchError("script file %d: kind-%d entry is global script %d; a second entry of the same "
                                     "kind is only checked for Black 2/White 2" % (member, kind, prev[1]))
                a = self.asm()
                for blk in blocks:
                    blk(a)
                if prev is not None and not separate:
                    a.VMJump(("abs", None, prev[1]))
                else:
                    a.VMHalt()
                self.check_level(a, KIND_LEVEL[kind], "map script kind %d of file %d" % (kind, member))
                sid = self._add_script(sf, a)
                if separate:
                    table.entries.insert(table.entries.index(prev), [kind, sid])
                elif prev is not None:
                    prev[1] = sid
                else:
                    table.entries.insert(0, [kind, sid])
                self.report["edits"].append({"kind": "onload" if kind == 2 else "map_script_%d" % kind,
                                             "script_file": member, "map_scripts": mm,
                                             "zones": [z for z, m in zones if m == mm], "new_script": sid,
                                             "chained_to": None if separate else chained,
                                             "runs_beside_global": chained if separate else None})

    def _add_script(self, sf, a):
        sf.added.append(a)
        sf.plan(len(sf.added))
        return sf.orig_n + len(sf.added)

    def recurring(self, item):
        member = self.resolve(item)
        name = item["name"]

        def blk(a, item=item, tag=name.replace(" ", "_")):
            skip = "skip_" + tag
            a.if_flag_clear_goto(CHAMPION, skip)
            if "require_flag" in item:
                a.if_flag_clear_goto(item["require_flag"], skip)
            if "require_var" in item:
                v, c, val = item["require_var"]
                a.unless_var_goto(v, c, val, skip)
            if "state" in item:
                var, c, val, back = item["state"]
                a.unless_var_goto(var, c, val, skip)
                a.WorkSetConst(var, back)
            else:
                a.if_flag_clear_goto(item["hide"], skip)
                a.FlagReset(item["hide"])
            if item.get("caught"):
                a.FlagReset(item["caught"])
            if item.get("also_set"):
                a.FlagSet(item["also_set"])
            a.label(skip)

        self.add_onload(member, blk)
        self.report["edits"].append({"kind": "recurring", "name": name, "script_file": member})

    def gate_hook(self, hook):
        m = self.members[hook["member"]]
        off = hook["offset"]
        cid = self.cmds[hook["cmd"]][0]
        want = struct.pack("<H" + "H" * len(hook["args"]), cid, *hook["args"])
        if m[off:off + len(want)] != want:
            raise PatchError("%s: pre-bytes differ at member %d 0x%X" % (hook["name"], hook["member"], off))
        sf = self.sf(hook["member"])
        if ("site", off) in sf.redirects:
            raise PatchError("%s: site already hooked" % hook["name"])
        a = self.asm()
        a.raw(want)
        a.if_flag_clear_goto(CHAMPION, "back")
        a.WorkSetConst(hook["result"], hook.get("value", 1))
        a.label("back")
        a.VMJump(("orig", off + len(want)))
        sf.redirects[("site", off)] = a
        self.report["edits"].append({"kind": "gate_or_champion", "name": hook["name"], "member": hook["member"],
                                     "offset": off, "cmd": hook["cmd"], "args": list(hook["args"]),
                                     "forced": [hook["result"], hook.get("value", 1)]})

    def roamer(self, r):
        member = r["member"]
        m = self.members[member]
        spawn = self.cmds["SpawnMovePokemonIfInactive"][0]
        for slot in (r["slot_black"], r["slot_white"]):
            if struct.pack("<HH", spawn, slot) not in m:
                raise PatchError("%s: native spawn of slot %d not found in member %d" % (r["name"], slot, member))
        if struct.pack("<HHH", self.cmds["WorkSetConst"][0], r["state"], r["state_done"]) not in m:
            raise PatchError("%s: state %#x = %d not set in member %d" % (r["name"], r["state"], r["state_done"],
                                                                        member))

        zones = zones_for(self.rom, member)
        if not zones:
            raise PatchError("%s: no zone uses member %d" % (r["name"], member))
        taken = set()
        for _, mm in zones:
            t = self.ms(mm).get(1)
            if t is not None:
                taken |= set(row[0] for row in t[1])
        taken |= set(self._zone_trigger_vars(member))
        lv = pick_local_var(m, self.cmds, taken)
        sf = self.sf(member)
        f = self.asm()
        f.WorkSetConst(lv, 0)
        f.GameGetVersion(0x8010)
        f.unless_var_goto(0x8010, CMP_EQ, VERSION_BLACK, "roamer_white")
        f.PokePartyFindEx(r["species_black"], 0, 0x8012, 0x8011)
        f.unless_var_goto(0x8011, CMP_EQ, 1, "roamer_black_own")
        f.SpawnMovePokemonIfInactive(r["slot_white"])
        f.VMJump("roamer_end")
        f.label("roamer_black_own")
        f.SpawnMovePokemonIfInactive(r["slot_black"])
        f.VMJump("roamer_end")
        f.label("roamer_white")
        f.PokePartyFindEx(r["species_white"], 0, 0x8012, 0x8011)
        f.unless_var_goto(0x8011, CMP_EQ, 1, "roamer_white_own")
        f.SpawnMovePokemonIfInactive(r["slot_black"])
        f.VMJump("roamer_end")
        f.label("roamer_white_own")
        f.SpawnMovePokemonIfInactive(r["slot_white"])
        f.label("roamer_end")
        f.VMHalt()
        self.check_level(f, 0, r["name"])
        sid = self._add_script(sf, f)
        for mm in sorted(set(ms for _, ms in zones)):
            table = self.ms(mm)
            cond = table.get(1)
            if cond is None:
                table.entries.append([1, [(lv, 1, sid)]])
            else:
                cond[1].append((lv, 1, sid))

        def blk(a, r=r, lv=lv):
            a.if_flag_clear_goto(CHAMPION, "skip_roamer")
            a.unless_var_goto(r["state"], CMP_GE, r["state_done"], "skip_roamer")
            a.WorkSetConst(lv, 1)
            a.label("skip_roamer")
        self.add_onload(member, blk)
        self.report["edits"].append({"kind": "roamer", "name": r["name"], "script_file": member,
                                     "state": r["state"], "slots": [r["slot_black"], r["slot_white"]],
                                     "frame_script": sid, "local_var": hex(lv),
                                     "why_frame_script": "SpawnMovePokemonIfInactive is allowed only at script "
                                                         "level 0, so it runs from the map's frame table"})

    def statues(self, st):
        hits = find_battle(self.members, self.cmds, st["species"], st["level"])
        if len(hits) != 1:
            raise PatchError("%s: expected one script file, found %s" % (st["name"], hits))
        member = hits[0]
        m = self.members[member]
        pat = struct.pack("<HHH", self.cmds["CallWildBattle"][0], st["species"], st["level"])
        fset = self.cmds["FlagSet"][0]
        flags = []
        p = m.find(pat)
        while p >= 0:
            near = [u16(m, q + 2) for q in range(max(0, p - 0x30), p) if u16(m, q) == fset]
            if not near:
                raise PatchError("%s: no hide flag before the battle at 0x%X" % (st["name"], p))
            flags.append(near[-1])
            p = m.find(pat, p + 1)
        if len(flags) != st["count"] or len(set(flags)) != st["count"]:
            raise PatchError("%s: found flags %s" % (st["name"], [hex(f) for f in flags]))

        def blk(a, flags=tuple(flags)):
            a.if_flag_clear_goto(CHAMPION, "skip_statues")
            for f in flags:
                a.FlagReset(f)
            a.label("skip_statues")
        self.add_onload(member, blk)
        self.report["edits"].append({"kind": "statues", "name": st["name"], "script_file": member,
                                     "flags": [hex(f) for f in flags]})

    def npc_hide_flags(self, member):
        out = {}
        for z, _ in zones_for(self.rom, member):
            for n in zone_npcs(self.rom, self.game, z):
                if n["flag"]:
                    out.setdefault(n["flag"], []).append(n)
        return out

    def gift(self, g):
        member = g["member"]
        m = self.members[member]
        flags = list(g.get("flags", [g.get("flag")]))
        what = g.get("species", g.get("item"))
        hides = self.npc_hide_flags(member)
        problems = []
        given = {}
        for f in flags:
            set_direct = struct.pack("<HH", self.cmds["FlagSet"][0], f) in m
            set_global = struct.pack("<HHH", 42, 0x8002, f) in m
            if not (set_direct or set_global):
                problems.append("flag %#x is never set in member %d" % (f, member))
            given[f] = ("global give script" if set_global and not set_direct else "script",
                        struct.pack("<HH", self.cmds["VMStackPushFlag"][0], f) in m, f in hides)
        if struct.pack("<H", what) not in m:
            problems.append("%d is not referenced in member %d" % (what, member))
        if "cond" in g:
            var = g["cond"][0]
            if struct.pack("<H", var) not in m and not any(struct.pack("<HH", op, var) in mm
                                                          for mm in self.members for op in (40, 9)):
                problems.append("condition variable %#x is never used" % var)
        zs = zones_for(self.rom, member)
        if not zs:
            problems.append("no zone uses member %d" % member)
        n = ScriptFile(m).orig_n
        beside = []
        for _, mm in zs:
            on = MapScripts(self.members[mm]).get(2)
            if on is not None and not 1 <= on[1] <= n:
                if self.game != "bw2":
                    problems.append("the zone's own entry script is global script %d; a second entry beside it is "
                                    "only checked for Black 2/White 2" % on[1])
                beside.append(on[1])
        if problems:
            self.report.setdefault("refused", []).append({"name": g["name"], "why": "; ".join(problems)})
            return

        def blk(a, flags=tuple(flags), cond=g.get("cond")):
            lab = "skip_gift_%x" % flags[0]
            a.if_flag_clear_goto(CHAMPION, lab)
            if cond:
                a.unless_var_goto(cond[0], cond[1], cond[2], lab)
            for f in flags:
                a.FlagReset(f)
            a.label(lab)
        self.add_onload(member, blk)
        self.report["edits"].append({"kind": "gift_regive", "name": g["name"], "script_file": member,
                                     "flags": [hex(f) for f in flags],
                                     "condition": [hex(g["cond"][0]), g["cond"][1], g["cond"][2]] if "cond" in g
                                     else None,
                                     "given_by": {hex(f): v[0] for f, v in given.items()},
                                     "checked_here": {hex(f): v[1] for f, v in given.items()},
                                     "hides_npc": {hex(f): v[2] for f, v in given.items()},
                                     "beside_global_entry": beside or None})

    def talk_hook_ok(self, item, member, entry):
        sf = self.sf(member)
        if not 1 <= entry <= sf.orig_n:
            raise PatchError("%s: member %d has no script %d" % (item["name"], member, entry))
        if ("entry", entry) in sf.redirects:
            raise PatchError("%s: script %d of member %d is already hooked" % (item["name"], entry, member))
        talkers = [n for z, _ in zones_for(self.rom, member) for n in zone_npcs(self.rom, self.game, z)
                   if n["script"] == entry]
        if not talkers:
            raise PatchError("%s: no NPC talks with script %d in member %d" % (item["name"], entry, member))
        return sf, talkers

    def story_rearm(self, s):
        member = s["member"]
        m = self.members[member]
        wset = self.cmds["WorkSetConst"][0]
        what = s.get("species", s.get("item"))
        if struct.pack("<HHH", wset, s["var"], s["done"]) not in m:
            raise PatchError("%s: %#x = %d is never set in member %d" % (s["name"], s["var"], s["done"], member))
        if struct.pack("<HHH", wset, s["var"], s["rearm"]) not in m and struct.pack(
                "<HHHH", self.cmds["VMStackPush"][0], s["var"], self.cmds["VMStackPushConst"][0], s["rearm"]) not in m:
            raise PatchError("%s: member %d never sets or tests %#x = %d" % (s["name"], member, s["var"], s["rearm"]))
        if struct.pack("<H", what) not in m:
            raise PatchError("%s: %d is not referenced in member %d" % (s["name"], what, member))
        sf, talkers = self.talk_hook_ok(s, member, s["entry"])
        lf = self.local_flag(member)
        native = sf.entries[s["entry"] - 1]
        a = self.asm()
        a.if_flag_clear_goto(CHAMPION, "native")
        a.if_flag_set_goto(lf, "native")
        a.unless_var_goto(s["var"], CMP_EQ, s["done"], "native")
        a.WorkSetConst(s["var"], s["rearm"])
        a.FlagSet(lf)
        a.label("native")
        a.VMJump(("orig", native))
        sf.redirects[("entry", s["entry"])] = a
        self.report["edits"].append({"kind": "story_rearm", "name": s["name"], "member": member, "entry": s["entry"],
                                     "var": hex(s["var"]), "from": s["done"], "to": s["rearm"], "local_flag": lf,
                                     "npcs": [t["id"] for t in talkers]})

    def give_sequence(self, m, item):
        seq = struct.pack("<16H", self.cmds["VMStackPush"][0], 0x8000, self.cmds["VMStackPush"][0], 0x8001, 42,
                          0x8000, item, 42, 0x8001, 1, 28, GIVE_ITEM_GLOBAL, self.cmds["VMStackPop"][0], 0x8001,
                          self.cmds["VMStackPop"][0], 0x8000)
        p = m.find(seq)
        if p < 0:
            return None, None
        q = p + len(seq)
        msg = None
        for r in range(q, min(q + 40, len(m) - 12)):
            c = u16(m, r)
            if c in (60, 61) and u16(m, r + 2) == 0x400:
                msg = bytes(m[r:r + (12 if c == 60 else 10)])
                break
        return seq, msg

    def story_talkgive(self, s):
        member = s["member"]
        m = self.members[member]
        seq, msg = self.give_sequence(m, s["item"])
        if seq is None:
            raise PatchError("%s: the game's give of item %d is not in member %d" % (s["name"], s["item"], member))
        if msg is None:
            raise PatchError("%s: no message follows the give in member %d" % (s["name"], member))
        sf, talkers = self.talk_hook_ok(s, member, s["entry"])
        if s.get("bring_back") is not None:
            if not any(t["flag"] == s["bring_back"] for t in talkers):
                raise PatchError("%s: flag %#x does not hide the NPC that talks with script %d"
                                 % (s["name"], s["bring_back"], s["entry"]))
            if struct.pack("<HH", self.cmds["FlagSet"][0], s["bring_back"]) not in m:
                raise PatchError("%s: flag %#x is never set in member %d" % (s["name"], s["bring_back"], member))
        lf = self.local_flag(member)
        native = sf.entries[s["entry"] - 1]
        a = self.asm()
        a.if_flag_clear_goto(CHAMPION, "native")
        a.if_flag_set_goto(lf, "native")
        a.ActorsPauseAll()
        a.SEPlay(SE_MESSAGE)
        a.ActorSetEyeToEye()
        a.FlagSet(lf)
        a.raw(seq)
        a.raw(msg)
        a.LastKeyWait()
        a.MsgWinCloseAll()
        a.FinishAllEvents()
        a.ActorsUnpauseAll()
        a.VMHalt()
        a.label("native")
        a.VMJump(("orig", native))
        sf.redirects[("entry", s["entry"])] = a
        if s.get("bring_back") is not None:
            def blk(b, f=s["bring_back"]):
                b.if_flag_clear_goto(CHAMPION, "skip_back_%x" % f)
                b.FlagReset(f)
                b.label("skip_back_%x" % f)
            self.add_onload(member, blk)
        if s.get("reposition"):
            sgp = self.cmds["ActorSetGPos"][0]
            for args in s["reposition"]:
                if struct.pack("<6H", sgp, *args) not in m:
                    raise PatchError("%s: the game never places actor %d at %s" % (s["name"], args[0], args[1:]))

            def blk4(b, moves=tuple(s["reposition"])):
                b.if_flag_clear_goto(CHAMPION, "skip_pos")
                for mv in moves:
                    b.ActorSetGPos(*mv)
                b.label("skip_pos")
            self.add_onload(member, blk4, kind=4)
        self.report["edits"].append({"kind": "story_talk_give", "name": s["name"], "member": member,
                                     "entry": s["entry"], "item": s["item"], "local_flag": lf,
                                     "bring_back": hex(s["bring_back"]) if s.get("bring_back") is not None else None,
                                     "reposition": s.get("reposition"), "message": msg.hex(),
                                     "npcs": [t["id"] for t in talkers]})

    def scene_replay(self, s):
        member = s["member"]
        m = self.members[member]
        wset = self.cmds["WorkSetConst"][0]
        if struct.pack("<HHH", wset, s["var"], s["done"]) not in m:
            raise PatchError("%s: %#x = %d is never set in member %d" % (s["name"], s["var"], s["done"], member))
        seq, _ = self.give_sequence(m, s["item"])
        if seq is None:
            raise PatchError("%s: the game's give of item %d is not in member %d" % (s["name"], s["item"], member))
        trig = []
        for z, mm in zones_for(self.rom, member):
            t = self.ms(mm).get(1)
            if t is not None and any(r[0] == s["var"] and r[1] == s["trigger"] for r in t[1]):
                trig.append("frame table")
        hdr_trig = self._zone_triggers(member, s["var"], s["trigger"])
        if not trig and not hdr_trig:
            raise PatchError("%s: nothing in the zone starts on %#x = %d" % (s["name"], s["var"], s["trigger"]))
        for f in s.get("flags", []):
            if struct.pack("<HH", self.cmds["FlagSet"][0], f) not in m:
                raise PatchError("%s: flag %#x is never set in member %d" % (s["name"], f, member))

        def blk(a, s=s):
            lab = "skip_scene_%x" % s["var"]
            a.if_flag_clear_goto(CHAMPION, lab)
            a.unless_var_goto(s["var"], CMP_EQ, s["done"], lab)
            if s.get("unless_item") is not None:
                a.ItemCheckAmount(s["unless_item"], 1, 0x8010)
                a.unless_var_goto(0x8010, CMP_EQ, 0, lab)
            a.WorkSetConst(s["var"], s["trigger"])
            for f in s.get("flags", []):
                a.FlagReset(f)
            a.label(lab)
        self.add_onload(member, blk)
        self.report["edits"].append({"kind": "scene_replay", "name": s["name"], "member": member,
                                     "var": hex(s["var"]), "from": s["done"], "to": s["trigger"],
                                     "flags": [hex(f) for f in s.get("flags", [])],
                                     "only_without_item": s.get("unless_item"),
                                     "started_by": trig + hdr_trig})

    def _zone_trigger_vars(self, member):
        hdr = narc_parse(self.rom.file("a/0/1/2"))[0][0]
        ev = narc_parse(self.rom.file(EVENTS_ARC[self.game]))[0]
        out = []
        for z, _ in zones_for(self.rom, member):
            d = ev[u16(hdr, z * 0x30 + 0x16)]
            if len(d) < 8:
                continue
            c = d[4:8]
            pos = 8 + 20 * c[0] + 36 * c[1] + 20 * c[2]
            for _ in range(c[3]):
                out.append(struct.unpack_from("<5H", d, pos)[2])
                pos += 22
        return out

    def _zone_triggers(self, member, var, value):
        hdr = narc_parse(self.rom.file("a/0/1/2"))[0][0]
        ev = narc_parse(self.rom.file(EVENTS_ARC[self.game]))[0]
        out = []
        for z, _ in zones_for(self.rom, member):
            d = ev[u16(hdr, z * 0x30 + 0x16)]
            if len(d) < 8:
                continue
            c = d[4:8]
            pos = 8 + 20 * c[0] + 36 * c[1] + 20 * c[2]
            for _ in range(c[3]):
                t = struct.unpack_from("<5H", d, pos)
                pos += 22
                if t[2] == var and t[1] == value:
                    out.append("trigger tile (script %d)" % t[0])
        return out

    def city_key(self):
        at, e = self.rom.overlay_entry(332)
        fid, flags = e[6], e[7]
        a, b = self.rom.fat(fid)
        data = bytes(self.rom.d[a:b])
        compressed = bool(flags >> 24 & 1)
        raw = bytearray(blz_decompress(data) if compressed else data)
        if len(raw) != e[2]:
            raise PatchError("overlay 332: decoded %d bytes, table says %d" % (len(raw), e[2]))
        hits = []
        p = raw.find(OV332_CITY_BRANCH)
        while p >= 0:
            hits.append(p)
            p = raw.find(OV332_CITY_BRANCH, p + 1)
        if len(hits) != 1:
            raise PatchError("overlay 332: city-key branch found %d times" % len(hits))
        site = hits[0] + OV332_CITY_BRANCH_AT
        raw[site:site + 2] = THUMB_NOP
        where, off = self.rom.replace_fid(fid, bytes(raw), "overlay 332")
        struct.pack_into("<I", self.rom.d, at + 0x1C, flags & 0xFE000000 & ~0x01000000)
        struct.pack_into("<H", self.rom.d, 0x15E, crc16(self.rom.d[0:0x15E]))
        self.report["edits"].append({"kind": "overlay_city_key", "overlay": 332, "ram": hex(e[1] + site),
                                     "was_compressed": compressed, "placed": where, "offset": hex(off),
                                     "size": len(raw)})

    def placement(self, p):
        member = p["member"]
        sig = struct.pack("<H", p["species"])
        if p["name"] != "Victini" and struct.pack("<HH", self.cmds["PokePartyFindEx"][0], p["species"]) not in \
                self.members[member]:
            raise PatchError("%s: reaction script not found in member %d" % (p["name"], member))
        if sig not in self.members[member]:
            raise PatchError("%s: species not referenced in member %d" % (p["name"], member))
        sf = self.sf(member)
        lf = self.local_flag(member)
        native = sf.entries[p["entry"] - 1]
        a = self.asm()
        a.if_flag_clear_goto(CHAMPION, "native")
        a.if_flag_set_goto(lf, "native")
        a.PokePartyFindEx(p["species"], 0, 0x8020, 0x8010)
        a.unless_var_goto(0x8010, CMP_EQ, 0, "native")
        a.ActorsPauseAll()
        a.PVPlay(p["species"], 0)
        a.PVWait()
        a.CallWildBattle(p["species"], p["level"], 1)
        a.WildBattleIsVictory(0x8010)
        a.unless_var_goto(0x8010, CMP_EQ, 1, "lose")
        a.FlagSet(lf)
        a.CallWildBattleEnd()
        a.VMJump("end")
        a.label("lose")
        a.CallWildLose()
        a.label("end")
        if p.get("trigger_var"):
            a.WorkSetConst(p["trigger_var"], 0)
        a.FinishAllEvents()
        a.ActorsUnpauseAll()
        a.VMHalt()
        a.label("native")
        a.VMJump(("orig", native))
        sf.redirects[("entry", p["entry"])] = a
        if p.get("trigger_var"):
            def blk(b, tv=p["trigger_var"], lf=lf):
                b.if_flag_clear_goto(CHAMPION, "skip_trig")
                b.if_flag_set_goto(lf, "skip_trig")
                b.WorkSetConst(tv, 1)
                b.label("skip_trig")
            self.add_onload(member, blk)
        self.report["edits"].append({"kind": "placement", "name": p["name"], "member": member,
                                     "species": p["species"], "level": p["level"], "local_flag": lf,
                                     "entry": p["entry"]})

    def keys(self, k):
        member = k["member"]
        sf = self.sf(member)
        zones = zones_for(self.rom, member)
        if not zones:
            raise PatchError("key zone not found")
        a = self.asm()
        a.ActorsPauseAll()
        a.GameGetVersion(0x8010)
        a.unless_var_goto(0x8010, CMP_EQ, 23, "white2")
        a.CallUnovaLinkKeyUnlock(0)
        a.CallUnovaLinkKeyUnlock(4)
        a.VMJump("common")
        a.label("white2")
        a.CallUnovaLinkKeyUnlock(1)
        a.CallUnovaLinkKeyUnlock(3)
        a.label("common")
        a.CallUnovaLinkKeyUnlock(2)
        a.FlagSet(k["given_flag"])
        a.WorkSetConst(k["local_var"], 0)
        a.FinishAllEvents()
        a.ActorsUnpauseAll()
        a.VMHalt()
        sid = self._add_script(sf, a)
        for mm in sorted(set(ms for _, ms in zones)):
            table = self.ms(mm)
            cond = table.get(1)
            row = (k["local_var"], 1, sid)
            if cond is None:
                table.entries.append([1, [row]])
            else:
                cond[1].append(row)

        def blk(b, k=k):
            b.if_flag_clear_goto(CHAMPION, "skip_keys")
            b.if_flag_set_goto(k["given_flag"], "skip_keys")
            b.WorkSetConst(k["local_var"], 1)
            b.label("skip_keys")
        self.add_onload(member, blk)
        self.report["edits"].append({"kind": "key_system", "member": member, "script": sid,
                                     "flag": k["given_flag"], "local_var": k["local_var"]})

    def ch_site(self, member, off, want, build, what):
        m = self.members[member]
        if len(want) < 6 or m[off:off + len(want)] != want:
            raise PatchError("%s: pre-bytes differ at member %d 0x%X" % (what, member, off))
        if member not in self.flow:
            self.flow[member] = flow_targets(m)
        inner = [t for t in self.flow[member] if off < t < off + len(want)]
        if inner:
            raise PatchError("%s: a jump may land inside the hooked bytes at member %d 0x%X" % (what, member, off))
        sf = self.sf(member)
        if ("site", off) in sf.redirects:
            raise PatchError("%s: member %d 0x%X is already hooked" % (what, member, off))
        a = self.asm()
        build(a)
        a.label("ch_back")
        a.VMJump(("orig", off + len(want)))
        self.check_level(a, 0, what, native_raw=True)
        sf.redirects[("site", off)] = a

    def ch_entry(self, member, entry, build, what):
        sf = self.sf(member)
        if not 1 <= entry <= sf.orig_n:
            raise PatchError("%s: member %d has no script %d" % (what, member, entry))
        a = self.asm()
        build(a)
        a.label("ch_next")
        prev = sf.redirects.get(("entry", entry))
        if prev is None:
            a.VMJump(("orig", sf.entries[entry - 1]))
        else:
            a.items.extend(prev.items)
        self.check_level(a, 0, what, native_raw=True)
        sf.redirects[("entry", entry)] = a
        return prev is not None

    def ch_gates(self, cfg):
        var = cfg["var"]
        pat = struct.pack("<H", var)
        ev = narc_parse(self.rom.file(EVENTS_ARC[self.game]))[0]
        if any(pat in m for m in self.members) or any(pat in d for d in ev):
            raise PatchError("choice variable %#x is already used by a script or an event file" % var)
        line = text_line(self.rom, *cfg["no_room"])
        if line != NO_ROOM_TEXT:
            raise PatchError("no-room message %s reads %r" % (cfg["no_room"], line))
        members = set(c["member"] for c in cfg["menus"]) | set(r[0] for c in cfg["menus"] for r in c.get("record", []))
        members.add(cfg["starters"]["member"])
        if cfg["monkeys"]:
            members.add(cfg["monkeys"]["member"])
        for mb in sorted(members):
            for v in (CH_MODE, CH_LEGACY, CH_SEL, CH_TMP):
                if struct.pack("<H", v) in self.members[mb]:
                    raise PatchError("script work %#x is already used in member %d" % (v, mb))

    def choice_menu(self, c, var):
        member = c["member"]
        bits = c["bits"]
        mask = sum(1 << b for b in bits)
        flag = c["flag"]
        m = self.members[member]
        off = c["check"]
        pre = bytes(m[off:off + 8])
        if pre[:4] != struct.pack("<HH", 16, flag) or u16(pre, 4) != 8:
            raise PatchError("%s: the given-flag check is not at member %d 0x%X" % (c["name"], member, off))

        def chk(a, pre=pre):
            a.WorkSetConst(CH_MODE, 0)
            a.if_flag_clear_goto(flag, "ch_native")
            a.goto_if_all_bits(var, mask, "ch_native")
            a.WorkSetConst(CH_MODE, 1)
            a.WorkSetConst(CH_LEGACY, 0)
            a.goto_if_any_bits(var, mask, "ch_known")
            a.WorkSetConst(CH_LEGACY, 1)
            a.label("ch_known")
            a.VMStackPushConst(0)
            a.raw(pre[4:8])
            a.VMJump("ch_back")
            a.label("ch_native")
            a.raw(pre)
        self.ch_site(member, off, pre, chk, c["name"])
        for off, label, idx, opt in c["menu"]:
            want = struct.pack("<HHHH", 175, label, 0xFFFF, idx)

            def mb(a, want=want, bit=1 << bits[opt]):
                a.unless_var_goto(CH_MODE, CMP_EQ, 1, "ch_add")
                a.goto_if_any_bits(var, bit, "ch_back")
                a.label("ch_add")
                a.raw(want)
            self.ch_site(member, off, want, mb, c["name"])
        for off, item, opt in c["give"]:
            want = struct.pack("<HHH", 42, 0x8000, item)

            def gb(a, want=want, bit=1 << bits[opt]):
                a.WorkOr(var, bit)
                a.unless_var_goto(CH_MODE, CMP_EQ, 1, "ch_raw")
                a.unless_var_goto(CH_LEGACY, CMP_EQ, 1, "ch_raw")
                a.WorkOr(var, mask)
                a.label("ch_raw")
                a.raw(want)
            self.ch_site(member, off, want, gb, c["name"])
        for rmember, off, item, opt in c.get("record", []):
            want = struct.pack("<HHH", 42, 0x8000, item)

            def rb(a, want=want, bit=1 << bits[opt]):
                a.WorkOr(var, bit)
                a.raw(want)
            self.ch_site(rmember, off, want, rb, c["name"])
        self.report["edits"].append({"kind": "choice_menu", "name": c["name"], "member": member,
                                     "given_flag": hex(flag), "var": hex(var), "bits": bits,
                                     "check_site": hex(c["check"]), "menu_sites": [hex(x[0]) for x in c["menu"]],
                                     "give_sites": [hex(x[0]) for x in c["give"]],
                                     "record_sites": [[r[0], hex(r[1])] for r in c.get("record", [])]})

    def choice_starters(self, s, var, no_room):
        member, entry = s["member"], s["entry"]
        m = self.members[member]
        name = s["name"]
        ui = b"".join(bytes(m[a:b]) for a, b in s["ui"])
        if struct.pack("<HH", s["select_cmd"], s["choice"]) not in ui:
            raise PatchError("%s: the selection screen is not in the copied range" % name)
        ga, gb = s["give"]
        give = bytes(m[ga:gb])
        if give[-10:-4] != struct.pack("<HHH", s["add_cmd"], 0x8010, s["species_var"]) or \
                m[gb:gb + 4] != struct.pack("<HH", 35, 0x961):
            raise PatchError("%s: the game's add-Pokemon step is not at member %d 0x%X" % (name, member, gb - 10))
        words = []
        for i, (a, b) in enumerate(s["word"]):
            w = bytes(m[a:b])
            if struct.pack("<H", STARTER_SPECIES[i]) not in w or len(w) not in (5, 10):
                raise PatchError("%s: species word for %d not at member %d 0x%X" % (name, STARTER_SPECIES[i],
                                                                                     member, a))
            words.append(w)
        msg = bytes(m[s["msg"][0]:s["msg"][1]])
        bits = s["bits"]

        def blk(a):
            a.unless_var_goto(s["state"], CMP_GE, s["state_done"], "ch_next")
            for i in range(3):
                a.unless_var_goto(0x4030, CMP_NE, i, "ch_r%d" % i)
                a.goto_if_any_bits(var, 1 << bits[i], "ch_r%d" % i)
                a.VMJump("ch_go")
                a.label("ch_r%d" % i)
            a.VMJump("ch_next")
            a.label("ch_go")
            if s["prelude"]:
                a.raw(m[s["prelude"][0]:s["prelude"][1]])
            else:
                a.ActorsPauseAll()
                a.SEPlay(SE_MESSAGE)
                a.ActorSetEyeToEye()
            a.raw(msg)
            a.PokePartyGetCount(CH_TMP, 0)
            a.unless_var_goto(CH_TMP, CMP_EQ, 6, "ch_room")
            a.ActorMsg(no_room[0], no_room[1], s["actor"], s["pos"], 0)
            a.LastKeyWait()
            a.ActorMsgClose()
            a.VMJump("ch_end")
            a.label("ch_room")
            a.raw(ui)
            for i in range(3):
                a.unless_var_goto(s["choice"], CMP_EQ, i, "ch_n%d" % i)
                a.unless_var_goto(0x4030, CMP_NE, i, "ch_end")
                a.goto_if_any_bits(var, 1 << bits[i], "ch_end")
                a.WorkSetConst(s["species_var"], STARTER_SPECIES[i])
                a.raw(words[i])
                a.raw(give)
                a.WorkOr(var, 1 << bits[i])
                a.VMJump("ch_end")
                a.label("ch_n%d" % i)
            a.label("ch_end")
            a.WorkSetConst(s["choice"], 0)
            a.WorkSetConst(s["species_var"], 0)
            a.FinishAllEvents()
            a.ActorsUnpauseAll()
            a.VMHalt()
        composed = self.ch_entry(member, entry, blk, name)
        self.report["edits"].append({"kind": "choice_starters", "name": name, "member": member, "entry": entry,
                                     "var": hex(var), "bits": bits, "state": [hex(s["state"]), s["state_done"]],
                                     "no_room_message": list(no_room), "composed_with_earlier_hook": composed})

    def choice_monkeys(self, mk, var):
        member = mk["member"]
        m = self.members[member]
        name = mk["name"]
        bits = mk["bits"]
        for off in mk["selector_sites"]:
            pre = bytes(m[off:off + 8])
            if pre[:4] != struct.pack("<HH", 9, 0x4030) or u16(pre, 4) != 8:
                raise PatchError("%s: starter read not at member %d 0x%X" % (name, member, off))

            def sb(a, pre=pre):
                a.unless_var_goto(CH_MODE, CMP_EQ, 1, "ch_raw")
                a.VMStackPush(CH_SEL)
                a.raw(pre[4:8])
                a.VMJump("ch_back")
                a.label("ch_raw")
                a.raw(pre)
            self.ch_site(member, off, pre, sb, name)
        want = struct.pack("<HHH", 40, mk["state"], mk["state_done"])

        def db(a, want=want):
            a.unless_var_goto(CH_MODE, CMP_EQ, 1, "ch_raw")
            for j in range(3):
                a.unless_var_goto(CH_SEL, CMP_EQ, j, "ch_s%d" % j)
                a.WorkOr(var, 1 << bits[j])
                a.label("ch_s%d" % j)
            a.label("ch_raw")
            a.raw(want)
        self.ch_site(member, mk["done_site"], want, db, name)
        sub = mk["sub"]
        if mk["sub"] not in self.flow.setdefault(member, flow_targets(m)):
            raise PatchError("%s: nothing calls the offer at member %d 0x%X" % (name, member, sub))
        prelude = bytes(m[mk["prelude"][0]:mk["prelude"][1]])

        def blk(a):
            a.WorkSetConst(CH_MODE, 0)
            a.unless_var_goto(mk["state"], CMP_EQ, mk["state_done"], "ch_next")
            for j in range(3):
                a.unless_var_goto(0x4030, CMP_NE, j, "ch_r%d" % j)
                a.goto_if_any_bits(var, 1 << bits[j], "ch_r%d" % j)
                a.VMJump("ch_go")
                a.label("ch_r%d" % j)
            a.VMJump("ch_next")
            a.label("ch_go")
            a.raw(prelude)
            for j in range(3):
                a.unless_var_goto(0x4030, CMP_NE, j, "ch_k%d" % j)
                a.goto_if_any_bits(var, 1 << bits[j], "ch_k%d" % j)
                a.WorkSetConst(CH_MODE, 1)
                a.WorkSetConst(CH_SEL, j)
                a.VMCall(("orig", sub))
                a.WorkSetConst(CH_MODE, 0)
                a.goto_if_any_bits(var, 1 << bits[j], "ch_end")
                a.PokePartyGetCount(CH_TMP, 0)
                a.unless_var_goto(CH_TMP, CMP_NE, 6, "ch_end")
                a.label("ch_k%d" % j)
            a.label("ch_end")
            a.FinishAllEvents()
            a.ActorsUnpauseAll()
            a.VMHalt()
        composed = self.ch_entry(member, mk["entry"], blk, name)
        self.report["edits"].append({"kind": "choice_monkeys", "name": name, "member": member, "entry": mk["entry"],
                                     "var": hex(var), "bits": bits, "species_by_selector": list(mk["species"]),
                                     "selector_sites": [hex(x) for x in mk["selector_sites"]],
                                     "done_site": hex(mk["done_site"]), "composed_with_earlier_hook": composed})

    def run_choices(self):
        cfg = CHOICES[self.game]
        self.ch_gates(cfg)
        for c in cfg["menus"]:
            self.choice_menu(c, cfg["var"])
        self.choice_starters(cfg["starters"], cfg["var"], cfg["no_room"])
        if cfg["monkeys"]:
            self.choice_monkeys(cfg["monkeys"], cfg["var"])

    def run(self):
        if self.only_choices:
            self.run_choices()
            self.commit()
            return
        if self.game == "bw1":
            for h in BW1_GATE_HOOKS:
                self.gate_hook(h)
            for it in BW1_RECURRING:
                self.recurring(it)
            self.roamer(BW1_ROAMER)
            self.statues(BW1_STATUES)
            for p in BW1_PLACEMENTS:
                self.placement(p)
            if self.gifts:
                for g in BW1_GIFTS:
                    self.gift(g)
                for s in BW1_STORY_REARM:
                    self.story_rearm(s)
                for s in BW1_STORY_TALKGIVE:
                    self.story_talkgive(s)
                if self.scenes:
                    for s in BW1_SCENE_REPLAYS:
                        self.scene_replay(s)
        else:
            for it in BW2_RECURRING:
                self.recurring(it)
            for p in BW2_PLACEMENTS:
                self.placement(p)
            self.keys(BW2_KEYS)
            if self.gifts:
                for g in BW2_GIFTS:
                    self.gift(g)
                for s in BW2_STORY_REARM:
                    self.story_rearm(s)
                for s in BW2_STORY_TALKGIVE:
                    self.story_talkgive(s)
                if self.scenes:
                    for s in BW2_SCENE_REPLAYS:
                        self.scene_replay(s)
        if self.choices:
            self.run_choices()
        self.finish_onload()
        self.commit()
        if self.game == "bw2" and self.city:
            self.city_key()

    def commit(self):
        members = list(self.members)
        for i, sf in self.files.items():
            members[i] = self._build_file(sf)
        for i, t in self.maps.items():
            members[i] = t.build()
        self.new_members = members
        blob = narc_build(members, self.fntb, self.ver, dedup=True)
        where, at = self.rom.replace_file(self.arc, blob)
        self.report["archive"] = {"path": self.arc, "placed": where, "offset": hex(at), "size": len(blob)}

    def _build_file(self, sf):
        new_n = len(sf.added)
        shift = 4 * new_n
        orig_body = bytearray(sf.data[sf.orig_n * 4:])
        site_hooks = {k[1]: v for k, v in sf.redirects.items() if k[0] == "site"}
        entry_hooks = {k[1]: v for k, v in sf.redirects.items() if k[0] == "entry"}
        base = sf.orig_n * 4 + shift + len(orig_body)
        tail = bytearray()

        def place(asm):
            nonlocal tail
            while (base + len(tail)) % 4:
                tail += b"\x00"
            at = base + len(tail)
            for i, it in enumerate(asm.items):
                if it[0] == "op":
                    args = []
                    for x in it[2]:
                        if isinstance(x, tuple) and x[0] == "orig":
                            x = ("abs", x[1] + shift)
                        elif isinstance(x, tuple) and x[0] == "abs" and len(x) == 3:
                            x = ("abs", sf.entries[x[2] - 1] + shift if x[2] <= sf.orig_n else None, x[2])
                        args.append(x)
                    asm.items[i] = ("op", it[1], tuple(args))
            tail += asm.assemble(at)
            return at

        entry_abs = [e + shift for e in sf.entries]
        added_abs = []
        for a in sf.added:
            added_abs.append(place(a))
        for sid, a in sorted(entry_hooks.items()):
            entry_abs[sid - 1] = place(a)
        for off, a in sorted(site_hooks.items()):
            at = place(a)
            rel_site = off - sf.orig_n * 4
            jmp = struct.pack("<Hi", self.cmds["VMJump"][0], at - (off + shift + 6))
            orig_body[rel_site:rel_site + 6] = jmp
        for i, a in enumerate(sf.added):
            for it in a.items:
                if it[0] == "op":
                    for x in it[2]:
                        if isinstance(x, tuple) and x[0] == "abs" and x[1] is None:
                            raise PatchError("chain target unresolved")
        while (base + len(tail)) % 4:
            tail += b"\x00"
        allabs = entry_abs + added_abs
        head = bytearray()
        for i, t in enumerate(allabs):
            head += struct.pack("<i", t - (4 * i + 4))
        out = bytes(head) + bytes(orig_body) + bytes(tail)
        if u16(out, 4 * len(allabs)) != ENTRIES_END:
            raise PatchError("entry terminator lost")
        return out


def validate(out):
    if crc16(out[0:0x15E]) != u16(out, 0x15E):
        raise PatchError("header CRC does not match")
    if crc16(out[0xC0:0x15C]) != u16(out, 0x15C):
        raise PatchError("logo CRC does not match")
    r = Rom(out)
    spans = sorted(r.fat(i) for i in range(r.fat_sz // 8) if r.fat(i)[1] > r.fat(i)[0])
    for (a1, b1), (a2, b2) in zip(spans, spans[1:]):
        if a2 < b1:
            raise PatchError("files overlap at 0x%X" % a2)
    if spans[-1][1] > len(out):
        raise PatchError("a file runs past the end of the image")
    if len(out) > 0x20000 << out[0x14]:
        raise PatchError("image larger than the header capacity")
    used = u32(out, 0x80)
    twl = out[0x12] & 2
    twl_start = u32(out, 0x1C0) if twl else 0
    past = [s for s, e in spans if twl_start and s >= twl_start]
    for s, e in spans:
        if e > used and not (twl_start and s >= twl_start):
            raise PatchError("file at 0x%X ends past the used-size field" % s)
    return {"header_crc": "%04X" % u16(out, 0x15E), "used": hex(used), "twl_start": hex(twl_start),
            "files_past_twl_start": len(past)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--out")
    ap.add_argument("--report")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-gifts", action="store_true")
    ap.add_argument("--no-city-key", action="store_true")
    ap.add_argument("--scene-replays", action="store_true")
    ap.add_argument("--no-choices", action="store_true")
    ap.add_argument("--choices-only", action="store_true")
    a = ap.parse_args()
    if a.choices_only and a.no_choices:
        raise SystemExit("--choices-only and --no-choices cannot be used together")
    data = open(a.rom, "rb").read()
    rom = Rom(data)
    p = Patcher(rom)
    p.gifts = not a.no_gifts
    p.city = not a.no_city_key
    p.scenes = a.scene_replays and not a.no_gifts
    p.choices = not a.no_choices
    p.only_choices = a.choices_only
    p.report["switches"] = {"gifts": p.gifts, "city_key": p.city, "scene_replays": p.scenes,
                            "choices": p.choices, "choices_only": p.only_choices}
    p.run()
    p.report["input_sha1"] = hashlib.sha1(data).hexdigest()
    out = bytes(rom.d)
    p.report["output_sha1"] = hashlib.sha1(out).hexdigest()
    p.report["output_size"] = len(out)
    p.report["header"] = validate(out)
    check = Rom(out)
    members, _, _ = narc_parse(check.file(p.arc))
    for i, m in enumerate(p.new_members):
        if members[i] != m:
            raise PatchError("member %d did not round-trip" % i)
    for i in list(p.files) + list(p.maps):
        if i in p.files:
            ScriptFile(members[i])
        else:
            MapScripts(members[i])
    if a.report:
        json.dump(p.report, open(a.report, "w"), indent=1, default=str)
    else:
        print(json.dumps(p.report, indent=1, default=str))
    if not a.dry_run:
        if not a.out:
            raise SystemExit("--out is required")
        open(a.out, "wb").write(out)
    print("ok", p.report["game"], "out", p.report["output_sha1"], p.report["archive"]["placed"],
          len(p.report.get("refused", [])), "refused", file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except PatchError as e:
        raise SystemExit("refused: %s" % e)
