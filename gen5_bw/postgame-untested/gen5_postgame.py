#!/usr/bin/env python3
"""Un-Nerf post-game for Pokemon Black/White and Black 2/White 2 (plan 5.8/5.9, owner rulings 2026-12-01).

Applies field-script edits to an Un-Nerf ROM (or a clean one) and writes a new ROM. Python 3 standard library only.

    python3 gen5_postgame.py IN.nds --out OUT.nds [--report report.json] [--dry-run]

What it does, by game (the game code in the header picks the recipe):

Black / White (IRBO / IRAO), field scripts in a/0/5/7
  * Liberty Pass checks (Castelia harbor sailor, Liberty Garden) pass when the player owns the pass OR the
    Champion flag 0x0960 is set: the 8-byte ItemCheckAmount at each site becomes a jump to a stub that runs the
    same ItemCheckAmount and then forces the result to 1 when 0x0960 is set.
  * Mr. Lock's Lock Capsule check (TM95 Snarl) gets the same Champion-or-item stub; he hands TM95 with the game's
    own give-item script (global 2805, which refuses when the bag is full).
  * Recurring legendaries after the Champion: on every entry of the zone, before its actors spawn, the hidden
    and caught flags of its static legendary are cleared (the same reset the game's Hall of Fame script does for
    an uncaught one, without the "not caught" test): Cobalion, Terrakion, Virizion, Volcarona, Kyurem,
    Reshiram/Zekrom at Dragonspiral, Landorus, and Victini (state 0x4091 back to 2).

Black 2 / White 2 (IREO / IRDO), field scripts in a/0/5/6
  * Recurring legendaries after the Champion, the same way, for every static that the game's own post-Hall-of-Fame
    script (global 9602) brings back when uncaught: Cobalion, Terrakion, Virizion, Volcarona, Regirock, Regice,
    Registeel, Regigigas, Haxorus (Nature Preserve), Reshiram/Zekrom (Dragonspiral), Kyurem (Giant Chasm), and the
    state-driven ones (Uxie, Mesprit, Azelf, Cresselia, Heatran: state 3 back to 1 so the native "presence" event
    replays; Latias/Latios: Dreamyard chain back to 0) plus the Seaside Cave Crustle.
  * New placement (R8): Victini (Liberty Garden basement, Lv 15), Keldeo (Pledge Grove rock, Lv 10), Meloetta
    (Castelia melody man, Lv 10), Genesect (P2 Laboratory memo, Lv 10). After the Champion, when the species is
    not in the party, interacting with the reaction site plays the cry and starts a static battle; once per visit
    (a map-local flag, cleared by the game on every zone change). With the species in the party the native
    reaction scene plays as before.
  * Key System: after the Champion, on entering the zone the Hall of Fame returns the player to, the game's own
    CallUnovaLinkKeyUnlock gives the other version's keys with the native animation and text
    (Black 2: Easy + Iceberg, White 2: Challenge + Iron) and the City key. One saved flag records it.

Placement of the rebuilt archive: the rebuilt script NARC goes into 0xFF space, first in the gap below the DSi
(TWL) region if it fits, otherwise after the end of all data; only its FAT entry and the header size fields
change outside the new data.
"""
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
    "FinishAllEvents": (48, []), "ItemCheckAmount": (184, ["u16", "u16", "u16"]),
}
BW2_CMDS = dict(BASE_CMDS, **{
    "SEPlay": (166, ["u16"]), "PVPlay": (171, ["u16", "u16"]), "PVWait": (172, []), "GameGetVersion": (224, ["u16"]),
    "CallWildBattle": (372, ["u16", "u16", "u16"]), "CallWildBattleEnd": (373, []), "CallWildLose": (374, []),
    "WildBattleIsVictory": (375, ["u16"]), "WildBattleGetResult": (376, ["u16"]),
    "PokePartyFindEx": (525, ["u16", "u16", "u16", "u16"]), "CallUnovaLinkKeyUnlock": (688, ["u16"]),
})
BW1_CMDS = dict(BASE_CMDS, **{
    "CallWildBattle": (376, ["u16", "u16", "u16"]), "CallWildBattleEnd": (377, []), "CallWildLose": (378, []),
    "WildBattleIsVictory": (379, ["u16"]), "WildBattleGetResult": (380, ["u16"]),
})
SIZES = {"u8": 1, "u16": 2, "rel": 4}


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
        fid = self.paths[path]
        old_a, old_b = self.fat(fid)
        if len(data) <= old_b - old_a:
            self.d[old_a:old_a + len(data)] = data
            self.d[old_a + len(data):old_b] = b"\xff" * (old_b - old_a - len(data))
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
        raise PatchError("no 0xFF space for %s (%d bytes)" % (path, len(data)))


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


def narc_build(files, fntb, ver):
    fat = bytearray()
    img = bytearray()
    for f in files:
        while len(img) % 4:
            img += b"\xff"
        fat += struct.pack("<II", len(img), len(img) + len(f))
        img += f
    while len(img) % 4:
        img += b"\xff"
    btaf = b"BTAF" + struct.pack("<II", 12 + len(fat), len(files)) + bytes(fat)
    gmif = b"GMIF" + struct.pack("<I", 8 + len(img)) + bytes(img)
    total = 16 + len(btaf) + len(fntb) + len(gmif)
    return b"NARC" + struct.pack("<HHIHH", 0xFFFE, ver, total, 16, 3) + btaf + fntb + gmif


class Asm:
    """A tiny assembler for the field-script VM. Jump targets are label names, or ('abs', offset) for an offset
    in the final script file."""

    def __init__(self, cmds):
        self.cmds = cmds
        self.items = []

    def __getattr__(self, name):
        if name in self.__dict__.get("cmds", {}):
            return lambda *a: self.items.append(("op", name, a))
        raise AttributeError(name)

    def label(self, name):
        self.items.append(("label", name))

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

    def size(self):
        n = 0
        for it in self.items:
            if it[0] == "op":
                n += 2 + sum(SIZES[k] for k in self.cmds[it[1]][1])
        return n

    def assemble(self, base):
        labels = {}
        pc = base
        for it in self.items:
            if it[0] == "label":
                labels[it[1]] = pc
            else:
                pc += 2 + sum(SIZES[k] for k in self.cmds[it[1]][1])
        out = bytearray()
        pc = base
        for it in self.items:
            if it[0] == "label":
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
BW1_ITEM_HOOKS = [
    {"name": "Liberty Pass (Castelia harbor)", "member": 72, "offset": 0x17F, "item": 574},
    {"name": "Liberty Pass (Liberty Garden)", "member": 474, "offset": 0x301, "item": 574},
    {"name": "Lock Capsule (Mr. Lock, TM95)", "member": 100, "offset": 0x267, "item": 533},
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
]
BW2_PLACEMENTS = [
    {"name": "Victini", "member": 474, "species": 494, "level": 15, "entry": 4, "sig": (0x400A,),
     "trigger_var": 0x400A},
    {"name": "Keldeo", "member": 1228, "species": 647, "level": 10, "entry": 1},
    {"name": "Meloetta", "member": 106, "species": 648, "level": 10, "entry": 1},
    {"name": "Genesect", "member": 478, "species": 649, "level": 10, "entry": 2},
]
BW2_KEYS = {"member": 856, "local_var": 0x4018, "given_flag": 0x0448}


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

    def add_onload(self, member, block):
        self.onload.setdefault(member, []).append(block)

    def finish_onload(self):
        for member, blocks in self.onload.items():
            zones = zones_for(self.rom, member)
            if not zones:
                raise PatchError("no zone uses script file %d" % member)
            sf = self.sf(member)
            map_members = sorted(set(ms for _, ms in zones))
            for mm in map_members:
                table = self.ms(mm)
                prev = table.get(2)
                chained = prev[1] if prev is not None else None
                a = self.asm()
                for blk in blocks:
                    blk(a)
                if prev is not None:
                    a.VMJump(("abs", None, prev[1]))
                else:
                    a.VMHalt()
                sid = self._add_script(sf, a)
                if prev is not None:
                    prev[1] = sid
                else:
                    table.entries.insert(0, [2, sid])
                self.report["edits"].append({"kind": "onload", "script_file": member, "map_scripts": mm,
                                             "zones": [z for z, m in zones if m == mm], "new_script": sid,
                                             "chained_to": chained})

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

    def item_hook(self, hook):
        m = self.members[hook["member"]]
        off = hook["offset"]
        want = struct.pack("<HHHH", self.cmds["ItemCheckAmount"][0], hook["item"], 1, 0x8010)
        if m[off:off + 8] != want:
            raise PatchError("%s: pre-bytes differ at member %d 0x%X" % (hook["name"], hook["member"], off))
        sf = self.sf(hook["member"])
        a = self.asm()
        a.ItemCheckAmount(hook["item"], 1, 0x8010)
        a.if_flag_clear_goto(CHAMPION, "back")
        a.WorkSetConst(0x8010, 1)
        a.label("back")
        a.VMJump(("orig", off + 8))
        sf.redirects[("site", off)] = a
        self.report["edits"].append({"kind": "item_or_champion", "name": hook["name"], "member": hook["member"],
                                     "offset": off, "item": hook["item"]})

    def placement(self, p):
        member = p["member"]
        sig = struct.pack("<H", p["species"])
        if p["name"] != "Victini" and struct.pack("<HH", self.cmds["PokePartyFindEx"][0], p["species"]) not in \
                self.members[member]:
            raise PatchError("%s: reaction script not found in member %d" % (p["name"], member))
        if sig not in self.members[member]:
            raise PatchError("%s: species not referenced in member %d" % (p["name"], member))
        sf = self.sf(member)
        lf = pick_local_flag(self.members[member], self.cmds)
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

    def run(self):
        if self.game == "bw1":
            for h in BW1_ITEM_HOOKS:
                self.item_hook(h)
            for it in BW1_RECURRING:
                self.recurring(it)
        else:
            for it in BW2_RECURRING:
                self.recurring(it)
            for p in BW2_PLACEMENTS:
                self.placement(p)
            self.keys(BW2_KEYS)
        self.finish_onload()
        self.commit()

    def commit(self):
        members = list(self.members)
        for i, sf in self.files.items():
            members[i] = self._build_file(sf)
        for i, t in self.maps.items():
            members[i] = t.build()
        self.new_members = members
        blob = narc_build(members, self.fntb, self.ver)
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--out")
    ap.add_argument("--report")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    data = open(a.rom, "rb").read()
    rom = Rom(data)
    p = Patcher(rom)
    p.run()
    p.report["input_sha1"] = hashlib.sha1(data).hexdigest()[:12]
    out = bytes(rom.d)
    p.report["output_sha1"] = hashlib.sha1(out).hexdigest()[:12]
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
    print("ok", p.report["game"], "out", p.report["output_sha1"], file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except PatchError as e:
        raise SystemExit("refused: %s" % e)
