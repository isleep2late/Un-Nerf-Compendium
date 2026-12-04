#!/usr/bin/env python3
"""UNTESTED DRAFT (2026-12-02, lane K2 from X2 from H3; K2: trigger legendaries in PIECES, Pike/Pyramid finder in FACILITY255). REMATCH, FACILITY255 and FACILITYHACKMONS for Emerald-based Gen 3 hacks.

    python3 -I h3.py --gen out/gen --out out/source/<combo> --blocks "REMATCH FACILITY255 FACILITYHACKMONS" <hack...>

Each block owns one free region (marker + code + data) taken from the TOP of the hack's free space (the LEVEL255
lanes R8b/H1 take caves from the bottom, first fit from 0x400000), checked free in the plain hack and in its Un-Nerf
build with no ROM word pointing into it, and its own hook and script sites, so blocks never share a byte and the
IPS files stack in any order on the plain hack or on its Un-Nerf build."""
import argparse
import hashlib
import json
import os
import re
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-r8b/tools")
import hackdata as H  # noqa: E402
import funcs as F  # noqa: E402
import g3text  # noqa: E402
import caps_hack as ch  # noqa: E402
from sigs import caps  # noqa: E402

romio = caps.romio
GBA = 0x08000000
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-live-q13/tools")
import livecommon as LC  # noqa: E402
MODES = LC.modes_from_env()   # lane K3: LIVE / POOL sub-switch of REMATCH and FACILITYHACKMONS
BLOCK_ORDER = ["PIECES", "REMATCH", "FACILITY255", "FACILITYHACKMONS"]
MARKER = {"PIECES": b"IS2L-K2-PIECES\0\0", "REMATCH": b"IS2L-X2-REMATCH\0", "FACILITY255": b"IS2L-K2-FAC255\0\0",
          "FACILITYHACKMONS": b"IS2L-X2-FACHACK\0"}
REGION_SIZE = {"PIECES": 0x3000, "REMATCH": 0x10000, "FACILITY255": 0x1000, "FACILITYHACKMONS": 0xB000}


def region_size(hk, b):
    """legacy FacilityMon pools need 0x6000; expansion TrainerMon pools 0xB000; REMATCH: 24-byte sets x 6 x 8 teams per
    leader plus the scripts (X2: sized from the roster, up to 30 leaders)"""
    if b == "REMATCH":
        try:
            n = len(json.load(open(os.path.join(hk.gen_dir, hk.key + ".rematch.json")))["leaders"])
        except (OSError, KeyError, ValueError):
            n = 15
        return (0x2000 + n * REMATCH_TEAMS * 6 * 24 + 0xFFF) & ~0xFFF
    if b == "FACILITYHACKMONS" and hk.plan["fac"] == "legacy":
        return 0x6000
    return REGION_SIZE[b]
REMATCH_LADDER = [100, 100, 150, 200, 250, 255]
REMATCH_AFTER = 255
REMATCH_TEAMS = 8
REMATCH_TEXT = "Up for a rematch against\nmy hacked team?"
FH_SEED = "is2l-unc-h3"
EV_KEYS = ("hp", "atk", "def", "spe", "spa", "spd")

# per hack: what this lane builds, the engine group, MON_DATA shift against the reference enum (read from the hack's
# own TryIncrementMonLevel / GetMonData call sites: species, level and experience ids), and what is left out and why
# X2: every hack gets all four blocks. "fac": the Frontier set record (legacy 16-byte FacilityMon with the held-item
# table, or expansion TrainerMon read by CreateFacilityMon: Super MarioMon's own CreateFacilityMon at 0x081A0E90 reads
# 32-byte TrainerMon records, item ids direct, so it needs no held-item table). "cnp": CreateNPCTrainerParty where the
# refsym table has none: the function CB2_InitBattleInternal calls for opponents A and B before SetWildMonHeldItem,
# whose literal is the gTrainers table (x2gen.TRAINERS). "ai": where the rematch AI flags go.
ALL4 = ["PIECES", "REMATCH", "FACILITY255", "FACILITYHACKMONS"]
PLAN = {
    "inclement": {"blocks": ALL4, "eng": "legacy", "fac": "legacy", "md": 0, "ai": ("setup", 0x081550B4)},
    "lazarus": {"blocks": ALL4, "eng": "e19", "fac": "trainermon", "md": 0, "ai": ("getaiflags", 0x0801534C),
                "cfm": 0x080AF048},
    "seaglass": {"blocks": ALL4, "eng": "e19", "fac": "trainermon", "md": 0, "ai": ("getaiflags", 0x08014E88),
                 "cfm": 0x080AE244},
    "scorched-silver": {"blocks": ALL4, "eng": "legacy", "fac": "legacy", "md": 0, "cnp": 0x08038478,
                        "ai": ("setup", 0x08150714)},
    "tre-johto": {"blocks": ALL4, "eng": "legacy", "fac": "legacy", "md": 0, "cnp": 0x0804D3D0,
                  "ai": ("setup", 0x0816D830)},
    "super-mariomon": {"blocks": ALL4, "eng": "legacy", "fac": "trainermon", "md": 2, "cnp": 0x0803D4A0,
                       "ai": ("setup", 0x08162AF0), "cfm": 0x081A0E90},
}
MD_LEGACY = {"SPECIES": 11, "HELD_ITEM": 12, "EXP": 25, "HP_EV": 26, "FRIENDSHIP": 32, "HP_IV": 39, "ABILITY_NUM": 46,
             "LEVEL": 56}
MD_E19 = {"SPECIES": 18, "HELD_ITEM": 19, "EXP": 32, "HP_EV": 33, "FRIENDSHIP": 39, "HP_IV": 46, "ABILITY_NUM": 53,
          "LEVEL": 62, "HIDDEN_NATURE": 12}


class H3Error(Exception):
    pass


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        raise H3Error("%s failed: %s" % (cmd[0], (p.stderr or p.stdout)[-1500:]))
    return p.stdout


# ------------------------------------------------------------------ free regions from the top
STRAY = {}
def top_regions(roms, sizes, avoid):
    """One 0x1000-aligned 0xFF region per size, highest first, free in every ROM, 0x100 0xFF bytes on each side,
    no ROM word pointing into it, not overlapping `avoid` (other lanes' caves)."""
    base = roms[0]
    words = [ch.pointer_set(r) for r in roms]
    out = []
    taken = list(avoid)
    o = (len(base) - 0x1000) & ~0xFFF
    for need in sizes:
        found = None
        while o > 0x400000:
            lo, hi = o - 0x100, o + need + 0x100
            if hi <= len(base) and all(r[lo:hi] == b"\xff" * (hi - lo) for r in roms) and \
                    not any(a < hi and lo < b for a, b in taken):
                plo, phi = GBA + lo, GBA + hi
                # a word that points into an 0xFF run is stray data in these 32 MiB hacks (tens of thousands of
                # 0x09xxxxxx words); up to two are tolerated and listed in the report
                stray = sum(int(((w >= plo) & (w < phi)).sum()) for w in words)
                if stray <= 2:
                    found = o
                    STRAY[o] = stray
                    break
            o -= 0x1000
        if found is None:
            raise H3Error("no free region of 0x%X bytes" % need)
        out.append(found)
        taken.append((found - 0x1000, found + need + 0x1000))
        o = found - 0x1000 - ((need + 0xFFF) & ~0xFFF)
    return out


# ------------------------------------------------------------------ hooks (prologue from the hack's own bytes)
def disasm_thumb(rom, addr, n=24):
    o = (addr & ~1) - GBA
    tmp = os.path.join(os.environ.get("TMPDIR", "/tmp"), "h3_%x.bin" % o)
    open(tmp, "wb").write(rom[o:o + n])
    out = run(["arm-none-eabi-objdump", "-D", "-b", "binary", "-marm", "-Mforce-thumb", "--adjust-vma=0x%X" % (addr & ~1), tmp])
    os.unlink(tmp)
    ins = []
    for line in out.splitlines():
        m = re.match(r"^\s*([0-9a-f]+):\s+([0-9a-f]{4})(?: ([0-9a-f]{4}))?\s+(\S+)\s*(.*)$", line)
        if m:
            ins.append({"a": int(m.group(1), 16), "h": [int(m.group(2), 16)] + ([int(m.group(3), 16)] if m.group(3) else []),
                        "m": m.group(4), "o": m.group(5)})
    return ins


def hook_site(rom, name, addr, kind):
    A = addr & ~1
    need = (8 if A % 4 == 0 else 10) if kind != "wrap16" else (16 if A % 4 == 0 else 18)
    tramp, n = [], 0
    for ins in disasm_thumb(rom, A):
        if n >= need:
            break
        m, o = ins["m"], ins["o"]
        if kind in ("wrap", "wrap16"):
            mc = re.match(r"^b(eq|ne|cs|cc|mi|pl|vs|vc|hi|ls|ge|lt|gt|le)(\.n)?$", m)
            if mc:
                # X2: a conditional branch in the displaced prologue is relocated: taken -> the original target
                tgt = int(o.split()[0], 16)
                lab = "%s_c%d" % (name, len(tramp))
                tramp += ["\tb%s %s_t" % (mc.group(1), lab), "\tb %s_n" % lab, "%s_t:" % lab, "\tpush {r0, r1}",
                          "\tldr r0, =0x%08X" % (tgt | 1), "\tstr r0, [sp, #4]", "\tpop {r0, pc}", "\t.pool", "%s_n:" % lab]
                n += 2
                continue
            if m in ("bl", "blx", "bx") or re.match(r"^b(al|\.n|\.w)?$", m) or "pc" in o.split(",")[0]:
                raise H3Error("%s: %s %s in the displaced prologue" % (name, m, o))
            if "[pc" in o:
                mm = re.match(r"(r\d), \[pc, #(\d+)\]", o)
                if m != "ldr" or not mm:
                    raise H3Error("%s: pc-relative %s %s" % (name, m, o))
                lit = ((ins["a"] + 4) & ~3) + int(mm.group(2))
                tramp.append("\tldr %s, =0x%08X" % (mm.group(1), struct.unpack_from("<I", rom, lit - GBA)[0]))
            elif m.startswith("add") and "pc" in o:
                raise H3Error("%s: pc-relative add" % name)
            else:
                tramp += ["\t.hword 0x%04X  @ %s %s" % (h, m, o) for h in ins["h"]]
        n += 2 * len(ins["h"])
    return {"name": name, "addr": A, "len": n, "kind": kind, "tramp": tramp}


def hook_bytes(addr, target, n=0, kind="wrap"):
    if kind == "wrap16":
        if addr % 4 == 0:
            b = struct.pack("<6HI", 0xB408, 0x4B02, 0x469C, 0xBC08, 0x4760, 0x46C0, target | 1)
        else:
            b = struct.pack("<7HI", 0xB408, 0x4B02, 0x469C, 0xBC08, 0x4760, 0x46C0, 0x46C0, target | 1)
        return b + b"\xc0\x46" * ((n - len(b)) // 2)
    if addr % 4 == 0:
        return struct.pack("<HHI", 0x4B00, 0x4718, target | 1)
    return struct.pack("<HHHI", 0x4B01, 0x4718, 0x46C0, target | 1)


def asm_bytes(label, data, align=2):
    out = ["\t.align %d" % align, "\t.global %s" % label, "%s:" % label]
    for i in range(0, len(data), 16):
        out.append("\t.byte " + ", ".join("0x%02X" % b for b in data[i:i + 16]))
    return out


def ai_flag_bits(ref):
    path = os.path.join(H.REFTREE, ref, "include", "constants", "battle_ai.h")
    out = {}
    for m in re.finditer(r"#define\s+AI_FLAG_(\w+)\s+\(1\s*<<\s*(\d+)\)", open(path).read()):
        out[m.group(1)] = 1 << int(m.group(2))
    return out


def ai_flags_offset(rom, addr):
    """the aiFlags offset: the commonest `str rX, [rY, #imm]` in the hack's BattleAI_SetupFlags (every branch stores
    the flags word there)."""
    import collections
    c = collections.Counter()
    for ins in disasm_thumb(rom, addr, 0x180):
        mm = re.match(r"(r\d), \[(r\d), #(\d+)\]", ins["o"])
        if ins["m"] == "str" and mm:
            c[int(mm.group(3))] += 1
        if ins["m"] == "bx" or (ins["m"] == "pop" and "pc" in ins["o"]):
            break
    if not c:
        raise H3Error("aiFlags store not found at 0x%08X" % addr)
    return c.most_common(1)[0][0]


def starter_level(rom, cb2):
    """the level CB2_GiveStarter passes to ScriptGiveMon: the last `movs r1, #imm` before its first BL."""
    lvl = None
    for ins in disasm_thumb(rom, cb2, 0x40):
        mm = re.match(r"r1, #(\d+)", ins["o"])
        if ins["m"] == "movs" and mm:
            lvl = int(mm.group(1))
        if ins["m"] == "bl" and lvl:
            return lvl
    return 5


def find_show_bag_full(rom):
    """Common_EventScript_ShowBagIsFull: msgbox <'Too bad!...BAG is full'>, MSGBOX_DEFAULT; release; end."""
    for m in re.finditer(rb"\x0f\x00(....)\x09\x04\x6c\x02", rom, re.S):
        p = struct.unpack("<I", m.group(1))[0] - GBA
        if 0 <= p < len(rom) and g3text.dec(rom, p, 40).upper().replace("\n", " ").startswith("TOO BAD!") and \
                "FULL" in g3text.dec(rom, p, 40).upper():
            return GBA + m.start()
    return None


class Block:
    def __init__(self, name):
        self.name = name
        self.defs = {}
        self.asm = []
        self.hooks = []
        self.targets = {}
        self.script_sites = []
        self.ptr_sites = []
        self.info = {}
        self.live = False


# ------------------------------------------------------------------ per hack context
class Hack:
    def __init__(self, key, gen_dir):
        self.key = key
        self.plan = PLAN[key]
        self.hd = H.HackData(key)
        self.rom = self.hd.rom
        self.A = F.Addr(self.hd)
        self.h = self.hd.h
        self.unnerf = open(self.h["unnerf"], "rb").read() if self.h.get("unnerf") and os.path.exists(self.h["unnerf"]) else None
        self.gen_dir = gen_dir
        md = dict(MD_E19 if self.plan["eng"] == "e19" else MD_LEGACY)
        for k in md:
            if k != "HIDDEN_NATURE":
                md[k] += self.plan["md"]
        self.md = md
        self.addr = {}

    def need(self, name, func=True):
        a = self.A.func(name, allow_weak=True) if func else self.A.obj(name)
        if a is None:
            raise H3Error("%s: %s not found" % (self.key, name))
        self.addr[name] = (a, self.A.how.get(name))
        return a

    def opt(self, name):
        a = self.A.func(name, allow_weak=False)
        if a is not None:
            self.addr[name] = (a, self.A.how.get(name))
        return a

    def common(self):
        d = {}
        for n in ("CreateMon", "SetMonData", "CalculateMonStats", "SetMonMoveSlot", "ZeroEnemyPartyMons", "VarGet", "VarSet"):
            d["A_" + n] = "0x%08Xu" % self.need(n)
        g = self.A.func("GetMonData3", allow_weak=True) or self.A.func("GetMonData", allow_weak=True)
        if not g:
            raise H3Error("GetMonData not found")
        self.addr["GetMonData"] = (g, self.A.how.get("GetMonData3") or self.A.how.get("GetMonData"))
        d["A_GetMonData"] = "0x%08Xu" % g
        if self.plan["eng"] == "e19":
            d["A_Random32"] = "0x%08Xu" % self.need("Random32")
            d["RANDOM32"] = "1"
        else:
            d["A_Random"] = "0x%08Xu" % self.need("Random")
        d["A_gEnemyParty"] = "0x%08Xu" % self.need("gEnemyParty", func=False)
        for k, v in self.md.items():
            d["MD_" + k] = str(v)
        d["PROBE_SPECIES"] = "1"
        d["VAR_FRONTIER_BATTLE_MODE"] = "0x40CE"
        return d

    # ------------------------------------------------ REMATCH
    def free_vars(self, count=3):
        """three consecutive saved vars the reference names VAR_UNUSED_*, with the fewest uses in the hack: script
        commands that name a var (setvar, addvar, subvar, copyvar, setorcopyvar, compare) and aligned code literals"""
        un = sorted(v for k, v in self.hd.c["vars"].items() if k.startswith("VAR_UNUSED_") and 0x4000 <= v < 0x4100)
        best = None
        for v in un:
            if all(v + j in un for j in range(count)):
                hits = 0
                for x in range(v, v + count):
                    b = struct.pack("<H", x)
                    hits += sum(1 for m in re.finditer(re.escape(b), self.rom)
                                if m.start() >= 1 and self.rom[m.start() - 1] in (0x16, 0x17, 0x18, 0x19, 0x1A, 0x21, 0x22))
                    hits += len(self.word_refs(x))
                if best is None or hits < best[0]:
                    best = (hits, v)
        if best is None:
            raise H3Error("no %d consecutive VAR_UNUSED_ vars in the reference" % count)
        self.var_hits = best[0]
        return best[1]

    def leader_object(self, L, off):
        import emlib as E
        import pieces as P
        import scripts as S
        rom = self.rom
        if not hasattr(self, "_ev"):
            E.setup(self.key)
            E.setup_rom(rom)
            mp = E.maps(self.hd)
            self._ev, self._targets = [], set()
            for g, n, kind, e, s0 in E.every_script(rom, mp):
                cmds = E.disasm(rom, s0, limit=600)
                self._targets.add(s0)
                for o, op, b in cmds:
                    if b and op in E.L.JUMPS:
                        self._targets.add(struct.unpack_from("<I", b, E.L.JUMPS[op])[0] - GBA)
                self._ev.append(((g, n), kind, e, s0, {o for o, op, b in cmds}, [(o, b) for o, op, b in cmds if b and op == 0x5C]))
        cands = [x for x in self._ev if x[1] == "objects" and off in x[4]]
        maps = {x[0] for x in self._ev if off in x[4]}
        if not cands:
            # an event-driven leader (coord or map script): the gym map's object that holds a battle, else any
            # object of that map, else its signs (bg events)
            cands = [x for x in self._ev if x[1] == "objects" and x[0] in maps and x[5]] + \
                [x for x in self._ev if x[1] == "objects" and x[0] in maps] + \
                [x for x in self._ev if x[1] == "bgs" and x[0] in maps]
        if not cands:
            # a gym with no event to talk to: the objects of the rooms its warps lead to (the gym's entrance)
            idx = {(g, n): h for g, n, h in E.maps(self.hd)}
            near = set()
            for m in maps:
                near |= set(E.L.map_links(rom, idx[m]))
            cands = [x for x in self._ev if x[1] == "objects" and x[0] in near and x[0] not in maps]
        for x in cands:
            n = P.entry_site(rom, x[3], self._targets)
            if n:
                return (x[3], n)
        return None

    def rematch(self):
        js = json.load(open(os.path.join(self.gen_dir, self.key + ".rematch.json")))
        if js.get("error"):
            raise H3Error("REMATCH roster: %s" % js["error"])
        leaders = js["leaders"]
        blk = Block("REMATCH")
        blk.defs.update(self.common())
        if len(leaders) > 30:
            raise H3Error("too many leaders")
        ncv = (len(leaders) + 4) // 5
        rmv = self.free_vars(ncv + 1)
        nids = max(len(L["trainer_ids"]) for L in leaders)
        blk.defs.update({"RM_LEADERS": len(leaders), "RM_TEAMS": REMATCH_TEAMS, "RM_VAR0": "0x%04X" % rmv,
                         "RM_NCV": ncv, "RM_IDS": nids,
                         "A_gSpecialVar_0x8004": "0x%08Xu" % self.need("gSpecialVar_0x8004", func=False)})
        cnp = self.plan.get("cnp") or self.A.func("CreateNPCTrainerParty", allow_weak=True)
        if not cnp:
            raise H3Error("CreateNPCTrainerParty not found")
        self.addr["CreateNPCTrainerParty"] = (cnp, "x2: CB2_InitBattleInternal callee with the gTrainers literal"
                                              if self.plan.get("cnp") else self.A.how.get("CreateNPCTrainerParty"))
        blk.hooks = [hook_site(self.rom, "CreateNPCTrainerParty", cnp, "wrap")]
        blk.targets = {"CreateNPCTrainerParty": "rm_CreateNPCTrainerParty"}
        # strongest AI flags of the hack's reference (bits that exist there): bad-move check, try to faint, viability,
        # setup first turn, HP aware, smart switching, omniscient, smart mon choices, powerful status
        aib = ai_flag_bits(self.hd.ref)
        strong = 0
        for nm in ("CHECK_BAD_MOVE", "TRY_TO_FAINT", "CHECK_VIABILITY", "SETUP_FIRST_TURN", "HP_AWARE", "SMART_SWITCHING",
                   "OMNISCIENT", "SMART_MON_CHOICES", "POWERFUL_STATUS"):
            strong |= aib.get(nm, 0)
        kind, aaddr = self.plan["ai"]
        blk.defs["RM_AI_FLAGS"] = "0x%Xu" % strong
        if kind == "setup":
            ofs = ai_flags_offset(self.rom, aaddr)
            blk.defs.update({"RM_AI_SETUPFLAGS": "1", "RM_AI_OFS": "0x%X" % ofs,
                             "A_gBattleResources": "0x%08Xu" % self.need("gBattleResources", func=False),
                             "A_gTrainerBattleOpponent_A": "0x%08Xu" % self.need("gTrainerBattleOpponent_A", func=False)})
            blk.hooks.append(hook_site(self.rom, "BattleAI_SetupFlags", aaddr, "wrap"))
            blk.targets["BattleAI_SetupFlags"] = "rm_BattleAI_SetupFlags"
            self.addr["BattleAI_SetupFlags"] = (aaddr, "x2: read from the hack (stores to [gBattleResources->ai, #0x%X])" % ofs)
            aiwhere = "BattleAI_SetupFlags wrapped: aiFlags word at AI struct + 0x%X (the store offset in the hack's own " \
                      "code) |= 0x%X when the rematch leader is opponent A" % (ofs, strong)
        else:
            blk.defs["RM_AI_GETAIFLAGS"] = "1"
            blk.hooks.append(hook_site(self.rom, "GetAiFlags", aaddr, "wrap"))
            blk.targets["GetAiFlags"] = "rm_GetAiFlags"
            self.addr["GetAiFlags"] = (aaddr, "x2: the callee BattleAI_SetupFlags stores per battler (refsym/code)")
            aiwhere = "GetAiFlags wrapped: |= 0x%X for the rematch leader's trainer ids" % strong
        bagfull_common = find_show_bag_full(self.rom)
        game_clear = self.hd.c["flags"]["FLAG_SYS_GAME_CLEAR"]
        teams, ids, slots, scripts, rows = b"", [], [], [], []
        missing = []
        rec = struct.Struct("<HH4H6BBBBB")
        for i, L in enumerate(leaders):
            for t in L["teams"][:REMATCH_TEAMS]:
                for m in t["party"]:
                    mv = [x["id"] for x in m["moves"]] + [0] * (4 - len(m["moves"]))
                    if None in mv or m["species"]["id"] is None:
                        raise H3Error("%s: unresolved id in %s" % (L["key"], m["species"]["name"]))
                    fr = 0 if "Frustration" in [x["name"] for x in m["moves"]] else 255
                    slot = (m.get("ability_natural") or {}).get("slot") or 0
                    teams += rec.pack(m["species"]["id"], (m.get("item") or {}).get("id") or 0, *mv,
                                      *[m["evs"][k] for k in EV_KEYS], m["nature"]["id"], slot, 31, fr)
            ids += L["trainer_ids"] + [0xFFFF] * (nids - len(L["trainer_ids"]))
            slots += [i // 5, (i % 5) * 3]
            tm = (L.get("reward") or {}).get("item_id")
            bagfull = int(L["bagfull_script"], 16) if L.get("bagfull_script") else bagfull_common
            sites = []
            for s in L["sites"]:
                off, typ, tid = int(s["off"], 16), s["type"], s["tid"]
                n = {0: 2, 1: 3, 2: 3, 3: 1, 4: 3, 6: 4, 8: 4, 10: 2}[typ]
                ln = 6 + 4 * n
                ptrs = struct.unpack_from("<%dI" % n, self.rom, off + 6)
                defeat = ptrs[0] if typ == 3 else ptrs[1]
                if typ == 10:
                    # SET_TRAINER_A, SET_TRAINER_B, dotrainerbattle (a two-trainer league room): the rematch is a
                    # single battle against trainer A; the site spans the three commands
                    if self.rom[off + 14:off + 16] != b"\x5c\x0b" or self.rom[off + 28] != 0x5D:
                        missing.append("%s: SET_TRAINER_A at 0x%06X not followed by SET_TRAINER_B + dotrainerbattle" % (L["key"], off))
                        continue
                    ln = 29
                if L["role"] == "gym" and typ == 3:
                    if any(x["type"] != 3 for x in L["sites"]):
                        continue            # a difficulty variant of a leader that has a talk-script battle
                    # battle command reached only before the badge: offer at the talk script start (lock, faceplayer,
                    # then one command of known length), the nearest one before the battle, as D3 did for Norman
                    best = None
                    for pat, ln5 in ((b"\x6a\x5a\x2b", 5), (b"\x6a\x5a\x19", 7), (b"\x6a\x5a\x21", 7), (b"\x6a\x5a\x16", 7)):
                        k = self.rom.rfind(pat, max(0, off - 0x800), off)
                        if k >= 0 and (best is None or k > best[0]):
                            best = (k, ln5)
                    if best is None:
                        # X2: the entry of the map object whose talk script reaches this battle, else the gym
                        # map's object whose script holds a battle with this leader's trainer class
                        ob = self.leader_object(L, off)
                        if ob is None:
                            missing.append("%s: no talk object reaches the no-intro battle at 0x%06X" % (L["key"], off))
                            continue
                        best = ob
                    if any(x["off"] == best[0] for x in sites):
                        continue
                    sites.append({"off": best[0], "len": best[1], "tid": tid, "defeat": defeat, "cont": "orig",
                                  "where": "talk start"})
                elif L["role"] == "gym":
                    sites.append({"off": off, "len": ln, "tid": tid, "defeat": defeat, "cont": "orig",
                                  "where": "trainerbattle type %d" % typ})
                else:
                    if typ not in (3, 10):
                        continue
                    sites.append({"off": off, "len": ln, "tid": tid, "defeat": defeat, "cont": "after",
                                  "where": "trainerbattle_no_intro" if typ == 3 else "two-trainer room (A's id)"})
            seen = set()
            for k2, s in enumerate(sites):
                if s["off"] in seen:
                    continue
                seen.add(s["off"])
                lab = "rm_s%d_%d" % (i, k2)
                body = ["\t.align 2", "%s:" % lab, "\t.byte 0x2B; .2byte 0x%04X" % game_clear,
                        "\t.byte 0x06, 0x00; .4byte %s_d" % lab]
                if L["role"] == "gym":
                    body.append("\t.byte 0x6A, 0x5A")
                body += ["\t.byte 0x0F, 0x00; .4byte rm_text_q; .byte 0x09, 0x05",
                         "\t.byte 0x21; .2byte 0x800D, 0x0000", "\t.byte 0x06, 0x01; .4byte %s_n" % lab,
                         "\t.byte 0x68", "\t.byte 0x16; .2byte 0x8004, %d" % i, "\t.byte 0x23; .4byte rm_begin",
                         "\t.byte 0x5C, 0x03; .2byte %d, 0; .4byte 0x%08X" % (s["tid"], s["defeat"]),
                         "\t.byte 0x23; .4byte rm_won"]
                if tm:
                    body += ["\t.byte 0x1A; .2byte 0x8000, %d" % tm, "\t.byte 0x1A; .2byte 0x8001, 1", "\t.byte 0x09, 0x00"]
                    if bagfull:
                        body += ["\t.byte 0x21; .2byte 0x800D, 0x0000", "\t.byte 0x06, 0x01; .4byte 0x%08X" % bagfull]
                if s["cont"] == "after":
                    body.append("\t.byte 0x05; .4byte 0x%08X" % (GBA + s["off"] + s["len"]))
                else:
                    body.append("\t.byte 0x6C, 0x02")
                body += ["%s_n:" % lab, "\t.byte 0x23; .4byte rm_clear", "\t.byte 0x68", "%s_d:" % lab]
                orig = self.rom[s["off"]:s["off"] + s["len"]]
                body.append("\t.byte " + ", ".join("0x%02X" % b for b in orig))
                body.append("\t.byte 0x05; .4byte 0x%08X" % (GBA + s["off"] + s["len"]))
                scripts += body
                blk.script_sites.append({"off": s["off"], "len": s["len"], "label": lab, "pre": orig,
                                         "what": "%s (%d): %s -> goto rematch wrapper" % (L["name"], s["tid"], s["where"])})
            rows.append({"key": L["key"], "name": L["name"], "role": L["role"], "theme": L["types"],
                         "trainer_ids": L["trainer_ids"], "tm_item": tm, "bagfull_script": L.get("bagfull_script"),
                         "sites": ["0x%06X" % s["off"] for s in sites]})
        ladder = REMATCH_LADDER + [REMATCH_AFTER]
        if MODES["REMATCH"] == "LIVE":
            blk.live = True
            themes = [LC.theme_id(self.key, L["types"][0]) if L["types"] else 0xFF for L in leaders]
            for r_, t_ in zip(rows, themes):
                r_["theme_type_id"] = t_
            blk.asm += asm_bytes("rm_theme", bytes(themes), 0)
        else:
            blk.asm += asm_bytes("rm_teams", teams, 2)
        blk.asm += asm_bytes("rm_ids", struct.pack("<%dH" % len(ids), *ids), 1)
        blk.asm += asm_bytes("rm_ladder", struct.pack("<%dH" % len(ladder), *ladder), 1)
        blk.asm += asm_bytes("rm_slot", bytes(slots), 0)
        blk.asm += asm_bytes("rm_text_q", g3text.enc(REMATCH_TEXT), 0)
        blk.asm += scripts
        blk.info = {"leaders": rows, "vars": ["0x%04X" % (rmv + k) for k in range(ncv + 1)],
                    "var_layout": "vars 0..%d: 3-bit win counters, 5 leaders per var; var %d: active leader + 1" % (ncv - 1, ncv),
                    "vars_check": "reference VAR_UNUSED_*; %d byte-pattern hits in the hack (data noise included)" % self.var_hits, "ladder": REMATCH_LADDER,
                    "after": REMATCH_AFTER, "teams_per_leader": REMATCH_TEAMS, "game_clear_flag": "0x%X" % game_clear,
                    "level_cap": "run time: CreateMon at 255 read back (the hack's own maximum)",
                    "leaders_without_site": missing,
                    "ai": aiwhere, "bag_full": "the leader's own bag-full script where its TM give has one, else the "
                    "hack's Common_EventScript_ShowBagIsFull at %s (the game's own 'The BAG is full' message)" %
                    ("0x%08X" % bagfull_common if bagfull_common else "not found")}
        if blk.live:
            blk.info.pop("teams_per_leader")
            blk.info["mode"] = "LIVE"
            blk.info["live_model"] = ("LIVE: the team is generated in the game when the rematch party is built (after "
                                      "the hack's CreateNPCTrainerParty returns): the livegen blob over the hack's own "
                                      "table (tables/%s.lgt), team mode, theme = the leader's type id (0xFF mixed for "
                                      "the Champion), size 6, seed from the game's Random; built through the hack's own "
                                      "CreateMon / SetMonData / SetMonMoveSlot at the ladder level" % self.key)
        return blk

    # ------------------------------------------------ PIECES
    def pieces(self):
        import pieces as P
        import x2gen
        ids = x2gen.Ids(self.hd)
        pl = P.plan(self.hd, ids, self.need)
        rom = self.rom
        blk = Block("PIECES")
        blk.defs.update(self.common())
        fl = self.hd.c["flags"]
        blk.defs.update({"PC_HOOK_FLAGGET": "1", "A_FlagGet": "0x%08Xu" % self.need("FlagGet"),
                         "GAME_CLEAR": "0x%X" % fl["FLAG_SYS_GAME_CLEAR"],
                         "FLAG_SYS_POKEMON_GET": "0x%X" % fl["FLAG_SYS_POKEMON_GET"],
                         "VAR_STARTER_MON": "0x%X" % self.hd.c["vars"]["VAR_STARTER_MON"]})
        fg = self.need("FlagGet")
        blk.hooks = [hook_site(rom, "FlagGet", fg, "wrap")]
        blk.targets = {"FlagGet": "pc_FlagGet"}
        createmon = P.E.CREATEMON.get("addr")
        free = list(pl["free_flags"])
        targets = pl["targets"]
        groups, notes, seen_scripts, used_sites = [], [], set(), set()
        lines = []
        show, taken = [], []
        legend = sorted({(L["flag"], L["flag"]) for L in pl["legends"]})
        # K2: trigger/cutscene legendaries (coord, bg and frame-script events) and the static re-encounter objects
        import k2legend
        k2 = k2legend.plan(self.hd)
        legend += [p2 for p2 in k2["pairs"] if p2 not in legend]
        bag_level = None

        def b_(*xs):
            return "\t.byte " + ", ".join("0x%02X" % x for x in xs)

        def h_(v):
            return [v & 0xFF, v >> 8]

        def give_bytes(species_or_var, level):
            if createmon:
                return list(struct.pack("<BIBBHHI", 0x23, createmon, 0, 6, species_or_var, level, 0))
            return list(struct.pack("<BHBHIIB", 0x79, species_or_var, level, 0, 0, 0, 0))

        def offer_mon(lab, sp, level, tflag, hide_flag, remove):
            """yes/no; givemon; mark taken; game's text for the result"""
            out = ["%s:" % lab, b_(0x7D, 0, *h_(sp)),                                  # bufferspeciesname STR_VAR_1
                   b_(0x0F, 0) + "; .4byte pc_text_take", b_(0x09, 5),                # msgbox yes/no
                   b_(0x21, *h_(0x800D), 0, 0) + "; " + b_(0x06, 1) + "; .4byte %s_x" % lab,
                   b_(*give_bytes(sp, level)),
                   b_(0x21, *h_(0x800D), 2, 0) + "; " + b_(0x06, 1) + "; .4byte %s_f" % lab,
                   b_(0x29, *h_(tflag)), b_(0x0F, 0) + "; .4byte pc_text_got", b_(0x09, 4)]
            if hide_flag:
                out.append(b_(0x29, *h_(hide_flag)))
            if remove:
                out.append(b_(0x53, *h_(0x800F)))                                     # removeobject VAR_LAST_TALKED
            out += [b_(0x05) + "; .4byte %s_x" % lab, "%s_f:" % lab, b_(0x0F, 0) + "; .4byte pc_text_full", b_(0x09, 4),
                    "%s_x:" % lab]
            return out

        def offer_item(lab, item, tflag, hide_flag):
            bf = find_show_bag_full(rom)
            out = ["%s:" % lab, b_(0x1A, *h_(0x8000), *h_(item)), b_(0x1A, *h_(0x8001), 1, 0), b_(0x09, 0),
                   b_(0x21, *h_(0x800D), 0, 0) + "; " + b_(0x06, 1) + "; .4byte 0x%08X" % bf if bf else
                   b_(0x21, *h_(0x800D), 0, 0) + "; " + b_(0x06, 1) + "; .4byte %s_x" % lab,
                   b_(0x29, *h_(tflag))]
            if hide_flag:
                out.append(b_(0x29, *h_(hide_flag)))
            out += [b_(0x53, *h_(0x800F)), "%s_x:" % lab]
            return out

        def entry_wrap(s, gi, body):
            n = P.entry_site(rom, s, targets)
            if not n:
                return "entry 0x%06X: no 5-byte command run free of jump targets" % s
            if any(s <= u < s + n or u <= s < u + 15 for u in used_sites):
                return "entry 0x%06X shared with another site" % s
            used_sites.add(s)
            lab = "pc_e%X" % s
            orig = rom[s:s + n]
            lines.extend(["\t.align 2", "%s:" % lab, b_(0x16, *h_(0x8005), *h_(gi)), b_(0x23) + "; .4byte pc_state",
                          b_(0x21, *h_(0x800D), 0, 0) + "; " + b_(0x06, 1) + "; .4byte %s_n" % lab,
                          b_(0x21, *h_(0x800D), 2, 0) + "; " + b_(0x06, 1) + "; .4byte %s_q" % lab, b_(0x6A)]
                         + body + [b_(0x6C, 0x02), "%s_q:" % lab, b_(0x02), "%s_n:" % lab,
                                   b_(*orig), b_(0x05) + "; .4byte 0x%08X" % (GBA + s + n)])
            blk.script_sites.append({"off": s, "len": n, "label": lab, "pre": orig,
                                     "what": "event 0x%06X entry -> PIECES wrapper (native run until the choice is made)" % s})
            return None

        def mark(off, ln, tflag, item):
            if any(off <= u < off + ln or u <= off < u + 15 for u in used_sites):
                return "give 0x%06X overlaps another site" % off
            used_sites.add(off)
            lab = "pc_m%X" % off
            orig = rom[off:off + ln]
            back = GBA + off + ln
            lines.extend(["\t.align 2", "%s:" % lab, b_(*orig),
                          b_(0x21, *h_(0x800D), 0 if item else 2, 0) + "; " + b_(0x06, 1) + "; .4byte 0x%08X" % back,
                          b_(0x29, *h_(tflag)), b_(0x05) + "; .4byte 0x%08X" % back])
            blk.script_sites.append({"off": off, "len": ln, "label": lab, "pre": orig,
                                     "what": "native give 0x%06X -> marks taken flag 0x%X when the game gave it" % (off, tflag)})
            return None

        for gr in pl["groups"]:
            key = (gr["kind"], tuple(sorted(o["s"] for o in gr["objects"])))
            if key in seen_scripts:
                continue
            seen_scripts.add(key)
            gi = len(groups)
            if gr["kind"] == "starter-bag":
                if bag_level is None:
                    bag_level = starter_level(rom, self.need("CB2_GiveStarter"))
                blk.defs["A_GetStarterPokemon"] = "0x%08Xu" % self.need("GetStarterPokemon")
                tf = [free.pop(0) for _ in range(3)]
                ob = gr["objects"][0]
                body = []
                for i in range(3):
                    lab = "pc_b%d_%d" % (gi, i)
                    body += [b_(0x21, *h_(self.hd.c["vars"]["VAR_STARTER_MON"]), i, 0) + "; " + b_(0x06, 1) + "; .4byte %s_x" % lab,
                             b_(0x2B, *h_(tf[i])) + "; " + b_(0x06, 1) + "; .4byte %s_x" % lab,
                             b_(0x16, *h_(0x8005), i, 0), b_(0x23) + "; .4byte pc_bag_species"]
                    o2 = offer_mon(lab + "_o", 0x8004, bag_level, tf[i], 0, False)
                    o2[1] = b_(0x7D, 0, *h_(0x8004))
                    body += o2 + ["%s_x:" % lab]
                err = entry_wrap(ob["s"], gi, body)
                if err:
                    notes.append("starter bag %s: %s" % (gr["map"], err))
                    free[:0] = tf
                    continue
                if ob["e"]["flag"]:
                    show.append((ob["e"]["flag"], gi))
                groups.append({"kind": "starter-bag", "map": gr["map"], "first": len(taken), "n": 3, "bag": 1,
                               "level": bag_level, "object_flag": "0x%X" % ob["e"]["flag"], "taken_flags": ["0x%X" % x for x in tf]})
                taken += tf
                continue
            if gr["kind"] == "menu":
                ob = gr["objects"][0]
                mem = gr["members"]
                tf = [free.pop(0) for _ in mem]
                body, errs = [], []
                for j, m in enumerate(mem):
                    lab = "pc_u%d_%d" % (gi, j)
                    body += [b_(0x2B, *h_(tf[j])) + "; " + b_(0x06, 1) + "; .4byte %s_s" % lab]
                    body += offer_mon(lab, m["species"], m["level"], tf[j], 0, False) + ["%s_s:" % lab]
                    for gv in m["give"]:
                        e = mark(gv["off"], gv["len"], tf[j], False)
                        if e:
                            errs.append(e)
                err = entry_wrap(ob["s"], gi, body)
                if err or errs:
                    notes.append("menu %s: %s" % (gr["map"], "; ".join(filter(None, [err] + errs))))
                if ob["e"]["flag"]:
                    show.append((ob["e"]["flag"], gi))
                groups.append({"kind": "menu", "map": gr["map"], "first": len(taken), "n": len(mem), "bag": 0,
                               "members": [(pl["spn"].get(m["species"]), m["level"]) for m in mem],
                               "taken_flags": ["0x%X" % x for x in tf]})
                taken += tf
                continue
            # ball group / fossil pair: each object offers its own gift
            obs = gr["objects"]
            tf = [free.pop(0) for _ in obs]
            errs = []
            for j, ob in enumerate(obs):
                lab = "pc_o%d_%d" % (gi, j)
                body = [b_(0x2B, *h_(tf[j])) + "; " + b_(0x06, 1) + "; .4byte %s_x" % lab]
                if gr["kind"] == "ball":
                    gv = ob["gives"][0]
                    body += offer_mon(lab + "_o", gv["species"], gv["level"], tf[j], ob["e"]["flag"], True)
                    for g2 in ob["gives"]:
                        errs.append(mark(g2["off"], g2["len"], tf[j], False))
                else:
                    it = ob["items"][0]
                    body += offer_item(lab + "_o", it["item"], tf[j], ob["e"]["flag"])
                    for i2 in ob["items"]:
                        errs.append(mark(i2["off"], 12, tf[j], True))
                body += ["%s_x:" % lab]
                errs.append(entry_wrap(ob["s"], gi, body))
                if ob["e"]["flag"]:
                    show.append((ob["e"]["flag"], gi))
            errs = [e for e in errs if e]
            if errs:
                notes.append("%s %s: %s" % (gr["kind"], gr["map"], "; ".join(errs)))
            groups.append({"kind": gr["kind"], "map": gr["map"], "first": len(taken), "n": len(obs), "bag": 0,
                           "members": [(pl["spn"].get(o["gives"][0]["species"]) if gr["kind"] == "ball" else
                                        pl["itn"].get(o["items"][0]["item"])) for o in obs],
                           "object_flags": ["0x%X" % o["e"]["flag"] for o in obs], "taken_flags": ["0x%X" % x for x in tf]})
            taken += tf
        # a hide flag shared by several objects of a group appears once per group
        show = sorted(set(show))
        blk.asm += asm_bytes("pc_legend", struct.pack("<%dH" % (2 * len(legend) + 1), *[x for p2 in legend for x in p2], 0xFFFF), 1)
        # K2: static re-encounter scripts for legend objects of welded story cutscenes (template script pointer)
        ctrl = self.hd.c["flags"]["FLAG_SYS_CTRL_OBJ_DELETE"]
        for i, st in enumerate(k2["statics"]):
            lab = "pc_static%d" % i
            lines.extend(["\t.align 2", "%s:" % lab, b_(0x6A, 0x5A), b_(*st["cry"]), b_(0xC5), b_(*st["wild"]),
                          b_(0x29, *h_(ctrl)), b_(*st["special"]), b_(0x27), b_(0x2A, *h_(ctrl)), b_(*st["outcome"]),
                          b_(0x21, *h_(0x800D), 1, 0) + "; " + b_(0x06, 1) + "; .4byte %s_g" % lab,
                          b_(0x21, *h_(0x800D), 7, 0) + "; " + b_(0x06, 1) + "; .4byte %s_g" % lab,
                          b_(0x6C, 0x02), "%s_g:" % lab, b_(0x53, *h_(0x800F)), b_(0x6C, 0x02)])
            blk.ptr_sites.append({"off": st["template_off"], "label": lab,
                                  "what": "%s: legend object template script -> static re-encounter" % st["name"]})
        blk.asm += asm_bytes("pc_show", struct.pack("<%dH" % (2 * len(show) + 1), *[x for p2 in show for x in p2], 0xFFFF), 1)
        blk.asm += asm_bytes("pc_groups", b"".join(struct.pack("<HHH", g["first"], g["n"], g["bag"]) for g in groups) or b"\0" * 6, 1)
        blk.asm += asm_bytes("pc_taken", struct.pack("<%dH" % max(1, len(taken)), *(taken or [0])), 1)
        blk.asm += asm_bytes("pc_text_take", P.text("Take {V1}?"), 0)
        blk.asm += asm_bytes("pc_text_got", P.text("{V1} joined the team!"), 0)
        blk.asm += asm_bytes("pc_text_full", P.text("There is no room for more\nPokemon."), 0)
        blk.asm += lines
        blk.info = {"groups": groups, "legend_flags": [{"flag": "0x%X" % L["flag"], "map": L["map"], "why": L["why"]}
                                                       for L in pl["legends"]],
                    "trigger_legends": k2["info"], "legend_pairs": ["0x%X<-0x%X" % p2 for p2 in legend],
                    "static_reencounters": [{"name": st["name"], "map": st["map"], "at": st["at"],
                                             "template_script_ptr": "0x%06X" % st["template_off"],
                                             "hide_flag": "0x%X" % st["hide"], "battled_flag": "0x%X" % st["battled"]}
                                            for st in k2["statics"]],
                    "native_returns": k2["native"],
                    "notes": notes, "free_flags_used": ["0x%X" % x for x in taken],
                    "rule": "FlagGet wrapped: a legend's hide flag, and a trigger legendary's done flag when its battled flag is "
                            "set, reads clear after FLAG_SYS_GAME_CLEAR; a gift object's "
                            "hide flag reads clear while its group is started and not complete; nothing is written"}
        return blk

    # ------------------------------------------------ FACILITY255
    def f255(self):
        blk = Block("FACILITY255")
        blk.defs.update(self.common())
        g = self.need("GetFrontierEnemyMonLevel")
        blk.hooks = [hook_site(self.rom, "GetFrontierEnemyMonLevel", g, "wrap")]
        blk.targets = {"GetFrontierEnemyMonLevel": "f255_GetFrontierEnemyMonLevel"}
        wild = []
        # K2: where the refsym table has no Pike/Pyramid generator (Seaglass, TRE Johto, Super MarioMon; Inclement's
        # Pyramid), they are found from their callers (tools/wildfind.py); where it has them they must agree
        import wildfind
        try:
            wf, wev = wildfind.find(self.hd, self.hd.sym)
        except ValueError as e:
            wf, wev = {}, {"error": str(e)}
        for n in ("GenerateBattlePyramidWildMon", "TryGenerateBattlePikeWildMon"):
            a = self.opt(n)
            if a and wf.get(n) and (a & ~1) != wf[n]:
                raise H3Error("%s: refsym %s 0x%X but its callers give 0x%X" % (self.key, n, a, wf[n]))
            if not a and wf.get(n):
                a = wf[n]
                self.addr[n] = (a, "callers: " + wev[n])
            if a:
                blk.defs["A_" + n] = "0x%08Xu" % a
                blk.hooks.append(hook_site(self.rom, n, a, "wrap"))
                blk.targets[n] = "f255_" + n
                wild.append(n)
        blk.info = {"facilities": "every Battle Frontier facility in singles/doubles (VAR_FRONTIER_BATTLE_MODE 0/1): "
                                  "GetFrontierEnemyMonLevel returns the hack's maximum level when it is above 100",
                    "wild_relevel": wild, "wild_finder": wev, "multi": "multis and link multis keep the hack's rule",
                    "needs": "LEVEL255 (or any build whose maximum level is above 100); otherwise the hack's rule"}
        return blk

    # ------------------------------------------------ FACILITYHACKMONS
    def word_refs(self, value):
        w = struct.pack("<I", value)
        out = []
        p = self.rom.find(w)
        while p >= 0:
            if p % 4 == 0:
                out.append(p)
            p = self.rom.find(w, p + 1)
        return out

    def fh(self):
        fac = json.load(open(os.path.join(self.gen_dir, self.key + ".facility.json")))
        pool = fac["pool"]
        blk = Block("FACILITYHACKMONS")
        blk.defs.update(self.common())
        fm_a = self.need("gBattleFrontierMons", func=False)
        blk.defs.update({"A_gBattleFrontierMons": "0x%08Xu" % fm_a,
                         "A_gFacilityTrainerMons": "0x%08Xu" % self.need("gFacilityTrainerMons", func=False)})
        sfp = self.need("SetFacilityPtrsGetLevel")
        blk.hooks = [hook_site(self.rom, "SetFacilityPtrsGetLevel", sfp, "wrap")]
        blk.targets = {"SetFacilityPtrsGetLevel": "fh_SetFacilityPtrsGetLevel"}
        refs = self.word_refs(fm_a)
        if not 3 <= len(refs) <= 40:
            raise H3Error("%d literal references to gBattleFrontierMons" % len(refs))
        for o in refs:
            blk.ptr_sites.append({"off": o, "label": "fh_mons", "what": "literal &gBattleFrontierMons -> fh_mons (pool sets)"})
        if self.plan["fac"] == "legacy":
            self.fh_legacy(blk, pool, fm_a)
        else:
            self.fh_e19(blk, pool, fm_a)
        extra = self.fh_brains_wild(blk, pool)
        blk.info["covered_also"] = extra
        blk.info.pop("not_covered", None)
        if MODES["FACILITYHACKMONS"] == "LIVE":
            # lane K3: the POOL routing above stays (the hack's own pickers, clauses and screens read pool sets); at
            # battle start every solo Tower/Palace/Arena/Pike/Pyramid opponent (trainers, Frontier Brains, Pike and
            # Pyramid wild Pokemon) is replaced by a set generated in the game
            blk.live = True
            cb = self.need("CB2_InitBattle")
            # the callback pointer is repointed where the game stores it (every aligned literal word &CB2_InitBattle|1),
            # so no prologue is displaced and no other block's hook is touched
            crefs = self.word_refs(cb | 1)
            if not 1 <= len(crefs) <= 40:
                raise H3Error("%d literal references to CB2_InitBattle" % len(crefs))
            for o in crefs:
                blk.ptr_sites.append({"off": o, "label": "fh_CB2_InitBattle", "thumb": True,
                                      "what": "literal &CB2_InitBattle -> fh_CB2_InitBattle (LIVE sets at battle start)"})
            blk.defs["A_CB2_InitBattle"] = "0x%08Xu" % cb
            blk.defs["A_gBattleTypeFlags"] = "0x%08Xu" % self.need("gBattleTypeFlags", func=False)
            blk.info["mode"] = "LIVE"
            blk.info["live_model"] = (
                "LIVE: the game's CB2_InitBattle callback pointers lead to a wrapper; when the battle is a solo Battle Tower, Palace, Arena, Pike or Pyramid "
                "battle (gBattleTypeFlags; not Dome, Factory, link, multi, partner or recorded; Pike/Pyramid trainers "
                "and Tower/Palace/Arena need the pool active) every opponent in gEnemyParty is replaced by a set "
                "generated in the game (one call: facility mode, item clause, the hack's own table) at the level the "
                "hack gave it. Dome and Factory keep the pool sets (lane W2's owner question: their sets are shown "
                "and saved before battle). The pool routing stays so the hack's pickers and clauses keep working.")
        return blk

    # ------------------------------------------------ X2: Frontier Brain sets, Pike and Pyramid wild sets
    def table_at(self, name, size, ref_find=True):
        """ROM offset of a reference data table in the hack: refsym, else the reference's bytes found once."""
        s = self.hd.rs.get(name) or {}
        if s.get("addr") and s.get("conf") not in ("none", "ambiguous", "conflict"):
            return int(s["addr"], 16) - GBA, "refsym:%s" % s.get("conf")
        syms, rrom = F.ref_syms(self.hd.ref)
        if ref_find and name in syms:
            ra, rs = syms[name]
            b = rrom[ra - GBA:ra - GBA + rs]
            p = self.rom.find(b)
            if p >= 0 and self.rom.find(b, p + 1) < 0:
                return p, "the reference's bytes (%d) found once" % rs
        return None, "not found"

    def fh_brains_wild(self, blk, pool):
        rom = self.rom
        out = {}
        sp_ok = lambda x: 0 < x < 3000
        # Frontier Brains: struct FrontierBrainMon {u16 species, heldItem; u8 fixedIV, nature, evs[6]; u16 moves[4]}
        # [7 brains][2 symbols][3]; the table is found by refsym, by the reference's bytes, or (Super MarioMon) by the
        # literal its CreateFrontierBrainPokemon loads: the 840-byte run of 42 records that read as sets
        bo, how = self.table_at("sFrontierBrainsMons", 840)
        if bo is None:
            bo, how = self.scan_brains()
        if bo is not None and len(self.word_refs(GBA + bo)) >= 1:
            recs = b""
            for i in range(42):
                m = pool[(i * 7 + 3) % len(pool)]
                mv = [x["id"] for x in m["moves"]] + [0] * (4 - len(m["moves"]))
                it = (m.get("item") or {}).get("id") or 0
                recs += struct.pack("<HHBB6B4H", m["species"]["id"], it, 31, m["nature"]["id"], *([255] * 6), *mv)
            blk.asm += asm_bytes("fh_brains", recs, 2)
            for o in self.word_refs(GBA + bo):
                blk.ptr_sites.append({"off": o, "label": "fh_brains", "what": "literal &sFrontierBrainsMons -> fh_brains"})
            out["frontier_brains"] = "sFrontierBrainsMons at 0x%08X (%s): 42 pool sets, IVs 31, EVs 255 x 6, %d "\
                                     "literal(s) moved" % (GBA + bo, how, len(self.word_refs(GBA + bo)))
        else:
            out["frontier_brains"] = "not changed: sFrontierBrainsMons %s" % how
        # Pike: 8 tables of 3 PikeWildMon {u16 species; u8 levelDelta; u16 moves[4]} (12 bytes), via pointer arrays
        # Pyramid: 40 tables of 8 PyramidWildMon {u16 species; u8 lvl; u8 abilityNum; u16 moves[4]} (12 bytes)
        k = 0
        for kind, names, per in (("pike", ["sLvl50_Mons%d" % i for i in range(1, 5)] + ["sLvlOpen_Mons%d" % i for i in range(1, 5)], 3),
                                 ("pyramid", ["sLevel50WildMons_Round%d" % i for i in range(1, 21)] +
                                  ["sOpenLevelWildMons_Round%d" % i for i in range(1, 21)], 8)):
            done, miss = 0, []
            offs = []
            runs = None
            for i, nm in enumerate(names):
                o, how = self.table_at(nm, per * 12)
                if o is None and kind == "pyramid":
                    o, how = self.pyramid_by_layout(nm)
                if o is None and kind == "pyramid":
                    # the hack's own pointer arrays sLevel50WildMons / sOpenLevelWildMons: 20 words, 96 bytes apart
                    if runs is None:
                        runs = self.pointer_runs(20, 96)
                    have = {x[1] for x in offs if x[1] is not None}
                    for arr in runs:
                        cand = arr - GBA + 96 * (i % 20)
                        if cand not in have and all(0 < struct.unpack_from("<H", self.rom, cand + 12 * j)[0] < 3000
                                                    for j in range(8)):
                            o, how = cand, "the hack's pointer array of 20 tables 96 bytes apart (0x%08X)" % arr
                            break
                offs.append((nm, o, how))
            for nm, o, how in offs:
                refs = self.word_refs(GBA + o) if o is not None else []
                if o is None or not refs:
                    miss.append(nm)
                    continue
                recs = bytearray(rom[o:o + per * 12])
                for i in range(per):
                    m = pool[(k * 13 + 5) % len(pool)]
                    k += 1
                    mv = [x["id"] for x in m["moves"]] + [0] * (4 - len(m["moves"]))
                    if not sp_ok(struct.unpack_from("<H", recs, 12 * i)[0]):
                        continue
                    struct.pack_into("<H", recs, 12 * i, m["species"]["id"])
                    if kind == "pyramid":
                        recs[12 * i + 3] = min(int((m.get("ability_natural") or {}).get("slot") or 0), 1)
                    struct.pack_into("<4H", recs, 12 * i + 4, *mv)
                lab = "fh_%s_%d" % (kind, done)
                blk.asm += asm_bytes(lab, bytes(recs), 2)
                for r in refs:
                    blk.ptr_sites.append({"off": r, "label": lab, "what": "pointer to %s -> %s (pool species and moves; "
                                          "levels kept)" % (nm, lab)})
                done += 1
            dup = ""
            if miss and kind == "pyramid":
                # the hack's arrays may point several rounds at one table: count the array slots now holding our tables
                slots = [s2["off"] for s2 in blk.ptr_sites if s2["label"].startswith("fh_pyramid_")]
                if len(slots) >= 40:
                    dup = " (the hack's two arrays hold %d pointers, all to the %d distinct tables repointed here; its " \
                          "rounds without their own table reuse these)" % (len(slots), done)
                    miss = []
            out[kind] = "%d of %d wild-set tables repointed to pool sets%s%s" % (
                done, len(names), "; not found: %s" % ", ".join(miss) if miss else "", dup)
        return out

    def pointer_runs(self, count, step):
        """first table address of every aligned run of `count` ROM words w[i] = w[0] + step * i."""
        import numpy as np
        w = np.frombuffer(self.rom[:len(self.rom) // 4 * 4], dtype="<u4").astype(np.int64)
        ok = (w >= GBA) & (w < GBA + len(self.rom)) & (w % 2 == 0)
        d = np.zeros(len(w), dtype=bool)
        d[:-1] = (w[1:] - w[:-1]) == step
        out = []
        for i in np.nonzero(ok[:-count] & d[:-count])[0]:
            if d[i:i + count - 1].all():
                out.append(int(w[i]))
        return out

    def scan_brains(self):
        """an 840-byte run of 42 FrontierBrainMon records (species 1..2000, item < 2000, fixedIV <= 31, nature < 25,
        EV sum <= 510, four moves 1..1000) referenced by a code literal."""
        rom = self.rom
        rec = struct.Struct("<HHBB6B4H")
        for p in range(0x100000, len(rom) - 840, 4):
            sp, it, iv, nat, *rest = rec.unpack_from(rom, p)
            if not (0 < sp <= 2000 and it < 2000 and iv <= 31 and nat < 25):
                continue
            ok = True
            for i in range(42):
                sp, it, iv, nat, e1, e2, e3, e4, e5, e6, m1, m2, m3, m4 = rec.unpack_from(rom, p + 20 * i)
                if not (0 < sp <= 2000 and it < 2000 and iv <= 31 and nat < 25 and e1 + e2 + e3 + e4 + e5 + e6 <= 510
                        and all(0 < m <= 1000 for m in (m1, m2, m3, m4))):
                    ok = False
                    break
            if ok and self.word_refs(GBA + p):
                return p, "scan: 42 FrontierBrainMon records at a code literal"
        return None, "not found (refsym, reference bytes, record scan)"

    def pyramid_by_layout(self, nm):
        """Pyramid round tables sit 0xFA0 / 0x7D0 before sPyramidFloorTemplates in every other build of this family:
        accept the hack's 96-byte table there when all 8 records read as wild sets."""
        o, how = self.table_at("sPyramidFloorTemplates", 256)
        if o is None:
            return None, "sPyramidFloorTemplates not found"
        lvl50 = nm.startswith("sLevel50")
        r = int(re.search(r"Round(\d+)", nm).group(1)) - 1
        base = o - (0xFA0 if lvl50 else 0x7D0) + 96 * r
        ok = all(0 < struct.unpack_from("<H", self.rom, base + 12 * i)[0] < 3000 and self.rom[base + 12 * i + 2] <= 100
                 for i in range(8))
        return (base, "layout: sPyramidFloorTemplates - 0x%X + 96 x round" % (0xFA0 if lvl50 else 0x7D0)) if ok else \
            (None, "layout check failed")

    def fh_legacy(self, blk, pool, fm_a):
        blk.defs["ENG_LEGACY"] = "1"
        hi_a = self.need("gBattleFrontierHeldItems", func=False)
        # retail held-item table: the run of u16 item ids up to the next object (count = refsym size / 2 of the reference)
        hi_n = (self.hd.rs["gBattleFrontierHeldItems"].get("size") or 126) // 2
        retail_items = list(struct.unpack_from("<%dH" % hi_n, self.rom, hi_a - GBA))
        items = sorted({(m.get("item") or {}).get("id") or 0 for m in pool} - {0})
        if hi_n + len(items) > 256:
            items = items[:256 - hi_n]
        tab = retail_items + items
        idx = {it: hi_n + i for i, it in enumerate(items)}
        blk.asm += asm_bytes("fh_items", struct.pack("<%dH" % len(tab), *tab), 2)
        for o in self.word_refs(hi_a):
            blk.ptr_sites.append({"off": o, "label": "fh_items", "what": "literal &gBattleFrontierHeldItems -> fh_items"})
        fm_n = (self.hd.rs["gBattleFrontierMons"].get("size") or 14112) // 16
        out = b""
        for i in range(fm_n):
            m = pool[i % len(pool)]
            mv = [x["id"] for x in m["moves"]] + [0] * (4 - len(m["moves"]))
            it = (m.get("item") or {}).get("id") or 0
            slot = min(int((m.get("ability_natural") or {}).get("slot") or 0), 1)
            out += struct.pack("<H4HBBB3x", m["species"]["id"], *mv, idx.get(it, 0), 0x3F | 0x80 | (0x40 if slot else 0),
                               m["nature"]["id"])
        blk.asm += asm_bytes("fh_mons", out, 2)
        blk.defs.update({"POOL_MARK": "0x80", "POOL_SLOT": "0x40"})
        cm = self.need("CreateMonWithEVSpreadNatureOTID")
        blk.hooks.append(hook_site(self.rom, "CreateMonWithEVSpreadNatureOTID", cm, "wrap16"))
        blk.targets["CreateMonWithEVSpreadNatureOTID"] = "fh_CreateMonWithEVSpreadNatureOTID"
        sp = self.opt("SetPlayerAndOpponentParties")
        factory = "not hooked (SetPlayerAndOpponentParties not found): Factory parties rebuilt from saved rentals get " \
                  "the hack's own IV/EV rule for pool sets"
        if sp:
            blk.defs.update({"RENTAL_OFS": "0xE4C", "RENTAL_SIZE": "12",
                             "A_gSaveBlock2Ptr": "0x%08Xu" % self.need("gSaveBlock2Ptr", func=False),
                             "A_gPlayerParty": "0x%08Xu" % self.need("gPlayerParty", func=False)})
            blk.hooks.append(hook_site(self.rom, "SetPlayerAndOpponentParties", sp, "wrap"))
            blk.targets["SetPlayerAndOpponentParties"] = "fh_SetPlayerAndOpponentParties"
            factory = "SetPlayerAndOpponentParties wrapped (rentals at SaveBlock2+0xE4C, the reference layout)"
        blk.info = {"model": "legacy FacilityMon: own table fh_mons (%d sets, set i = pool[i mod %d]) and fh_items (%d retail + "
                             "%d pool items); literal references moved" % (fm_n, len(pool), hi_n, len(items)),
                    "pool_sets": "evSpread bit 7 marks a pool set, bit 6 its ability slot; CreateMonWithEVSpreadNatureOTID "
                                 "(wrapped) gives IVs 31, EVs 255 per stat and the slot", "factory": factory,
                    "multi": "SetFacilityPtrsGetLevel (wrapped) puts the retail table back in multis and link multis",
                    "not_covered": "Frontier Brain sets, Pike and Pyramid wild sets keep the hack's own data"}

    def fh_e19(self, blk, pool, fm_a):
        """expansion TrainerMon: ev pointer, ability id, held item and nature are fields; the record size is the hack's
        own (the distance between the first two ev pointers: Seaglass 32, Lazarus 36); CreateFacilityMon is wrapped
        so that pool sets get IVs 31 (the game passes the facility's fixedIV)."""
        blk.defs["ENG_E19"] = "1"
        o = fm_a - GBA
        st = None
        for cand in (32, 36, 40, 44):
            ok = True
            for i in range(8):
                r = o + cand * i
                nick, ev = struct.unpack_from("<II", self.rom, r)
                sp = struct.unpack_from("<H", self.rom, r + 20)[0]
                mv = struct.unpack_from("<4H", self.rom, r + 12)
                if nick != 0 or not (ev == 0 or GBA <= ev < GBA + len(self.rom)) or not 0 < sp <= 2000 or \
                        not all(m <= 1000 for m in mv) or not mv[0]:
                    ok = False
                    break
            if ok:
                st = cand
                break
        if st is None:
            raise H3Error("TrainerMon record size not read")
        # the set count is the reference's (882): its table size over its record size (TrainerMon 32 / FacilityMon 16)
        fm_n = (self.hd.rs["gBattleFrontierMons"].get("size") or 28224) // (32 if self.plan["eng"] == "e19" else 16)
        tmpl = self.rom[o:o + st]
        blk.asm += asm_bytes("fh_ev255", bytes([255] * 6) + b"\0\0", 2)
        lines = ["\t.align 2", "\t.global fh_mons", "fh_mons:"]
        for i in range(fm_n):
            m = pool[i % len(pool)]
            mv = [x["id"] for x in m["moves"]] + [0] * (4 - len(m["moves"]))
            it = (m.get("item") or {}).get("id") or 0
            ab = (m.get("ability_natural") or {}).get("id") or 0
            b = bytearray(tmpl)
            struct.pack_into("<I", b, 8, 0x3FFFFFFF)
            struct.pack_into("<4HHHH", b, 12, *mv, m["species"]["id"], it, ab)
            b[28] = 255 if "Frustration" not in [x["name"] for x in m["moves"]] else 0
            b[29] = (b[29] & ~0x1F) | (m["nature"]["id"] & 0x1F)
            lines.append("\t.4byte 0; .4byte fh_ev255; .byte " + ", ".join("0x%02X" % x for x in b[8:st]))
        lines += ["\t.global fh_mons_end", "fh_mons_end:"]
        blk.asm += lines
        cfm = self.plan.get("cfm")
        if cfm:
            chk = [i for i in disasm_thumb(self.rom, cfm, 0x30) if i["m"] == "ldrb" and "#27]" in i["o"]]
            if not chk:
                raise H3Error("CreateFacilityMon 0x%08X: no ldrb [fmon, #27] (ball) in its first instructions" % cfm)
            blk.defs["A_CreateFacilityMon"] = "0x%08Xu" % cfm
            blk.hooks.append(hook_site(self.rom, "CreateFacilityMon", cfm, "wrap16"))
            blk.targets["CreateFacilityMon"] = "fh_CreateFacilityMon"
            self.addr["CreateFacilityMon"] = (cfm, "x2: refsym / the function FillTrainerParty calls with the record "
                                                   "(checked: reads the ball byte at +27)")
        blk.info = {"model": "expansion TrainerMon (%d-byte records, the hack's own): own table fh_mons (%d sets, set i = "
                             "pool[i mod %d]): ev -> 255 x 6, the set's ability id, held item, nature; literal references "
                             "moved; CreateFacilityMon wrapped: IVs 31 for pool sets" % (st, fm_n, len(pool)),
                    "template": "the hack's entry 0's ball/gender/tera bytes", "multi":
                    "SetFacilityPtrsGetLevel (wrapped) puts the hack's table back in multis and link multis"}


# ------------------------------------------------------------------ compile and place a block
def compile_block(hk, blk, base, build_dir):
    d = os.path.join(build_dir, hk.key, blk.name)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "game.h"), "w").write("/* generated by h3.py */\n" + "".join(
        "#define %s %s\n" % (k, v) for k, v in sorted(blk.defs.items())))
    mk = LC.MARKER_LIVE[blk.name] if blk.live else MARKER[blk.name]
    s = ["\t.syntax unified", "\t.thumb", "\t.section .marker,\"a\"",
         "\t.ascii \"%s\"" % mk.decode().replace("\0", "\\0"), "\t.section .text.hooks,\"ax\"", "\t.align 2"]
    for r in range(8):
        s += ["\t.global _call_via_r%d" % r, "\t.thumb_func", "_call_via_r%d:" % r, "\tbx r%d" % r, "\tnop"]
    for h in blk.hooks:
        ret = h["addr"] + h["len"]
        s += ["\t.align 2", "\t.global orig_%s" % h["name"], "\t.thumb_func", "orig_%s:" % h["name"]] + h["tramp"] + [
            "\tpush {r0, r1}", "\tldr r0, =0x%08X" % (ret | 1), "\tstr r0, [sp, #4]", "\tpop {r0, pc}", "\t.pool"]
    s += ["\t.section .rodata.blockdata,\"a\""] + blk.asm
    if blk.live:
        s += LC.lg_asm(hk.key)
    open(os.path.join(d, "hooks.s"), "w").write("\n".join(s) + "\n")
    open(os.path.join(d, "link.ld"), "w").write(
        "SECTIONS {\n . = 0x%08X;\n .text : { KEEP(*(.marker)) *(.text*) *(.rodata*) }\n" % (GBA + base) +
        (" . = 0x%08X;\n .lg : { KEEP(*(.lg)) }\n" % (GBA + blk.lg_base) if blk.live else "") +
        " .bad : { *(.data*) *(.bss*) *(COMMON) }\n /DISCARD/ : { *(.comment) *(.ARM.attributes) *(.note*) }\n}\n")
    bdef = {"PIECES": "BLOCK_PIECES", "REMATCH": "BLOCK_REMATCH", "FACILITY255": "BLOCK_F255", "FACILITYHACKMONS": "BLOCK_FH"}[blk.name]
    run(["arm-none-eabi-gcc", "-c", "-mthumb", "-mcpu=arm7tdmi", "-Os", "-ffreestanding", "-fno-builtin", "-nostdlib",
         "-fno-common", "-fno-pic", "-Wall", "-Werror", "-Wno-unused-function", "-D" + bdef, "-I", d] +
        (["-DLIVE", "-fno-tree-loop-distribute-patterns"] if blk.live else []) +
        [os.path.join(ROOT, "src", "blocks_x2.c"), "-o", os.path.join(d, "blocks.o")])
    run(["arm-none-eabi-as", "-mthumb", "-mcpu=arm7tdmi", os.path.join(d, "hooks.s"), "-o", os.path.join(d, "hooks.o")])
    run(["arm-none-eabi-ld", "-T", os.path.join(d, "link.ld"), "-o", os.path.join(d, "block.elf"),
         os.path.join(d, "blocks.o"), os.path.join(d, "hooks.o")])
    for line in run(["arm-none-eabi-objdump", "-h", os.path.join(d, "block.elf")]).splitlines():
        p = line.split()
        if len(p) > 3 and p[1] == ".bad" and int(p[2], 16):
            raise H3Error("%s %s: writable data in the block" % (hk.key, blk.name))
    run(["arm-none-eabi-objcopy", "-O", "binary", "-j", ".text", os.path.join(d, "block.elf"), os.path.join(d, "block.bin")])
    blob = open(os.path.join(d, "block.bin"), "rb").read()
    blk.lg = None
    if blk.live:
        run(["arm-none-eabi-objcopy", "-O", "binary", "-j", ".lg", os.path.join(d, "block.elf"), os.path.join(d, "block.lg.bin")])
        blk.lg = open(os.path.join(d, "block.lg.bin"), "rb").read()
        if not LC.lg_check(hk.key, blk.lg):
            raise H3Error("%s %s: .lg is not the blob + table" % (hk.key, blk.name))
    if len(blob) > region_size(hk, blk.name):
        raise H3Error("%s %s: %d bytes, region holds %d" % (hk.key, blk.name, len(blob), region_size(hk, blk.name)))
    syms = {}
    for line in run(["arm-none-eabi-nm", os.path.join(d, "block.elf")]).splitlines():
        p = line.split()
        if len(p) == 3:
            syms[p[2]] = int(p[0], 16)
    open(os.path.join(d, "block.dis"), "w").write(run(["arm-none-eabi-objdump", "-d", "-j", ".text", os.path.join(d, "block.elf")]))
    return blob, syms


def finish(hk, blk, base, build_dir):
    blob, syms = compile_block(hk, blk, base, build_dir)
    rom = hk.rom
    sites = [{"off": base, "pre": b"\xff" * len(blob), "post": blob, "what": "%s region (marker, code, data)" % blk.name,
              "kind": "region"}]
    if blk.lg:
        sites.append({"off": blk.lg_base, "pre": b"\xff" * len(blk.lg), "post": blk.lg,
                      "what": "%s LIVE: livegen blob + the hack's table" % blk.name, "kind": "region"})
    for h in blk.hooks:
        post = hook_bytes(h["addr"], syms[blk.targets[h["name"]]], h["len"], h["kind"])
        o = h["addr"] - GBA
        sites.append({"off": o, "pre": rom[o:o + len(post)], "post": post, "kind": "hook",
                      "what": "%s entry -> %s (%s)" % (h["name"], blk.targets[h["name"]], hk.addr.get(h["name"], ("", "?"))[1])})
    for s in blk.script_sites:
        post = b"\x05" + struct.pack("<I", syms[s["label"]]) + b"\x00" * (s["len"] - 5)
        sites.append({"off": s["off"], "pre": s["pre"], "post": post, "what": s["what"], "kind": "script"})
    for s in blk.ptr_sites:
        sites.append({"off": s["off"], "pre": rom[s["off"]:s["off"] + 4], "post": struct.pack("<I", syms[s["label"]] | (1 if s.get("thumb") else 0)),
                      "what": s["what"], "kind": "literal"})
    for lab in ("rm_begin", "rm_won", "rm_clear"):
        if lab in syms and struct.pack("<I", syms[lab] | 1) not in blob:
            raise H3Error("callnative %s not stored with the Thumb bit" % lab)
    # every site must be the plain hack's bytes in the Un-Nerf build too (no clash with the hack's Un-Nerf)
    if hk.unnerf:
        for s in sites:
            if hk.unnerf[s["off"]:s["off"] + len(s["post"])] != (s["pre"] if s["kind"] != "region" else b"\xff" * len(s["post"])):
                raise H3Error("%s %s: site 0x%X differs in the Un-Nerf build" % (hk.key, blk.name, s["off"]))
    return {"base": base, "size": len(blob), "sha1": sha1(blob), "sites": sites,
            "syms": {k: "0x%08X" % v for k, v in syms.items() if not k.startswith(("_call_via", "rm_s"))}}


def apply_sites(rom, sites):
    out = bytearray(rom)
    for s in sites:
        out[s["off"]:s["off"] + len(s["post"])] = s["post"]
    return bytes(out)


H1_OUT = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-h1/out/hacks"
R8B_OUT = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-r8b/out/hacks"
R8B_CAVES = {"inclement": 0x1AE9000, "scorched-silver": 0x1813C00, "super-mariomon": 0x1419C00}


def build_hack(key, gen_dir, build_dir):
    hk = Hack(key, gen_dir)
    blocks = hk.plan["blocks"]
    roms = [hk.rom] + ([hk.unnerf] if hk.unnerf else [])
    avoid = [(R8B_CAVES[key] - 0x1000, R8B_CAVES[key] + 0x3000)] if key in R8B_CAVES else []
    regs = top_regions(roms, [region_size(hk, b) for b in blocks], avoid)
    out = {}
    lgb = {}
    if any(MODES[b] == "LIVE" for b in LC.LIVE_BLOCKS):
        # lane K3: the LIVE data (blob + table) below every K2 region, the R8b caves and lane H1's LEVEL255/EVTOTAL bytes
        av = list(avoid) + [(r - 0x1000, r + region_size(hk, b) + 0x1000) for b, r in zip(blocks, regs)]
        for p_ in (os.path.join(H1_OUT, key), os.path.join(R8B_OUT, key)):
            for root, _, fs in os.walk(p_):
                for f in fs:
                    if f.endswith(".ips"):
                        av += LC.ips_ranges(os.path.join(root, f))
        for b in LC.LIVE_BLOCKS:
            o = LC.find_region(roms, LC.lg_size(key), av, key)
            lgb[b] = o
            av.append((o - 0x1000, o + LC.lg_size(key) + 0x1000))
    for b, base in zip(blocks, regs):
        blk = {"PIECES": hk.pieces, "REMATCH": hk.rematch, "FACILITY255": hk.f255, "FACILITYHACKMONS": hk.fh}[b]()
        blk.lg_base = lgb.get(b)
        r = finish(hk, blk, base, build_dir)
        r["info"] = blk.info
        r["region"] = "0x%06X-0x%06X" % (base, base + region_size(hk, b))
        if blk.live:
            r["lg_region"] = "0x%06X-0x%06X (livegen.bin + tables/%s.lgt)" % (blk.lg_base, blk.lg_base + LC.lg_size(key), key)
        r["stray_words_into_region"] = STRAY.get(base, 0)
        out[b] = r
    allr = sorted((s["off"], s["off"] + len(s["post"]), b) for b in out for s in out[b]["sites"])
    for (a1, b1, n1), (a2, b2, n2) in zip(allr, allr[1:]):
        if a2 < b1:
            raise H3Error("%s: %s and %s share bytes at 0x%X" % (key, n1, n2, a2))
    return hk, out


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("hacks", nargs="+")
    ap.add_argument("--gen", required=True)
    ap.add_argument("--build", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--blocks", default=" ".join(BLOCK_ORDER))
    ap.add_argument("--rematch-mode", default=MODES["REMATCH"], choices=["LIVE", "POOL"])
    ap.add_argument("--fh-mode", default=MODES["FACILITYHACKMONS"], choices=["LIVE", "POOL"])
    a = ap.parse_args(argv)
    MODES["REMATCH"], MODES["FACILITYHACKMONS"] = a.rematch_mode, a.fh_mode
    want = [b for b in a.blocks.replace(",", " ").split() if b]
    rc = 0
    for key in a.hacks:
        try:
            hk, out = build_hack(key, a.gen, a.build)
            chosen = [s for b in BLOCK_ORDER if b in want and b in out for s in out[b]["sites"]]
            rom = apply_sites(hk.rom, chosen)
            od = os.path.join(a.out, key)
            os.makedirs(od, exist_ok=True)
            stem = os.path.basename(hk.h["plain"])[:-4]
            if chosen:
                caps.wr(os.path.join(od, stem + " [K2].gba"), rom)
            rep = {"hack": key, "plainSha1": sha1(hk.rom), "blocks": [b for b in BLOCK_ORDER if b in want and b in out],
                   "modes": dict(MODES),
                   "resultSha1": sha1(rom), "identity": rom == hk.rom,
                   "addresses": {k: {"addr": "0x%08X" % v[0], "how": v[1]} for k, v in hk.addr.items()},
                   "blocks_detail": {b: {"region": out[b]["region"], "size": out[b]["size"], "sha1": out[b]["sha1"],
                                         "info": out[b]["info"], "syms": out[b]["syms"],
                                         "sites": [{"off": "0x%06X" % s["off"], "len": len(s["post"]), "what": s["what"],
                                                    "kind": s["kind"],
                                                    "pre": s["pre"].hex() if len(s["pre"]) <= 24 else "len %d sha1 %s" % (len(s["pre"]), sha1(s["pre"])),
                                                    "post": s["post"].hex() if len(s["post"]) <= 24 else "len %d sha1 %s" % (len(s["post"]), sha1(s["post"]))}
                                                   for s in out[b]["sites"]]} for b in out}}
            caps.wr(os.path.join(od, "x2-report.json"), (json.dumps(rep, indent=1) + "\n").encode())
            print("%s %s OK %s" % (key, "+".join(rep["blocks"]) or "none", rep["resultSha1"][:8]))
        except (H3Error, H.__dict__.get("RuntimeError", RuntimeError)) as e:
            print("%s REFUSED: %s" % (key, e), file=sys.stderr)
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
