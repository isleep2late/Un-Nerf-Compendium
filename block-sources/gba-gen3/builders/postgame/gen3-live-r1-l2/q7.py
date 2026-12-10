#!/usr/bin/env python3
"""UNTESTED DRAFT (2026-12-02). Gen 3 Un-Nerf blocks, round 7 (lane D3-gen3; Emerald FACILITYHACKMONS revised by lane E2;
LIVE/POOL sub-switch for REMATCH and FACILITYHACKMONS by lane W2-gen3, quant9).

Blocks (each one line in build.sh; any mix, any order):
  LEVEL255, EVTOTAL      round 6 blocks, sites taken from gen3-caps/caps.py (unchanged)
  REMATCH                post-Champion Gym Leader / Elite Four / Champion rematches with generated teams
  FACILITY255            solo battle facilities at level 255 when LEVEL255 is in the game
  FACILITYHACKMONS       facility opponents drawn from the generated hackmons pool

Each new block owns one free-space region (marker + code + data) and its own hook sites, so the
blocks never share a byte.  REMATCH and FACILITY255 look for LEVEL255 at run time (the extended
experience table word for level 101), so they also work, at retail levels, without it.

    python3 q7.py <games...> --blocks "LEVEL255 EVTOTAL REMATCH FACILITY255 FACILITYHACKMONS" --out DIR
"""
import argparse
import hashlib
import json
import os
import random
import re
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PG = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(PG, "gen3-caps"))
import caps  # noqa: E402  (round 6 source: LEVEL255 / EVTOTAL sites, ROM paths, romio)
romio = caps.romio

# ======================================================================== REMATCH settings
# The ladder and the team count sit here, at the top of the REMATCH block, so they can be edited.
# Level by the leader's count of won rematches: round 1, 2, 3, 4, 5, 6, then every later round.
# Rounds above 100 apply only when LEVEL255 is in the game (else 100).
REMATCH_LADDER = [100, 100, 150, 200, 250, 255]
REMATCH_AFTER = 255
REMATCH_TEAMS = 8                 # teams per leader taken from rematch/out/<game>.json (power of two not needed)
# Gen 3 trainer AI for rematch battles (DESIGN.md section 5): CHECK_BAD_MOVE | TRY_TO_FAINT |
# CHECK_VIABILITY | SETUP_FIRST_TURN | PREFER_POWER_EXTREMES | HP_AWARE
REMATCH_AI_FLAGS = 0x1 | 0x2 | 0x4 | 0x8 | 0x20 | 0x100
REMATCH_TEXT = "Up for a rematch against\nmy hacked team?"
# ======================================================================== FACILITYHACKMONS settings
FH_POOL = 300
FH_SEED = "is2l-unc-gen3-q7"
# ======================================================================== LIVE / POOL (lane W2-gen3)
# REMATCH and FACILITYHACKMONS each have a sub-switch: LIVE (default) builds every team/set at battle start with
# the in-game generator (rematch/livegen, the Thumb blob byte for byte, with the game's own table) seeded from the
# game's Random(); POOL is the round 7-8 build (baked teams/pool), byte for byte. Set in build.sh.
DEFAULT_MODES = {"REMATCH": "LIVE", "FACILITYHACKMONS": "LIVE"}
LG_DIR = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/livegen-q14"
LG_BLOB = os.path.join(LG_DIR, "build", "gba-thumb", "livegen.bin")
MARKER_LIVE = {"REMATCH": b"IS2L-G3-REMATCHL", "FACILITYHACKMONS": b"IS2L-G3-FACHACKL"}

BLOCK_ORDER = ["LEVEL255", "EVTOTAL", "REMATCH", "FACILITY255", "FACILITYHACKMONS"]
NEW_BLOCKS = ["REMATCH", "FACILITY255", "FACILITYHACKMONS"]
GBA = 0x08000000
REMATCH_DIR = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/out"
FR_SRC = "/home/gyarados/AI/Games/Pokemon/pret decomps/src/pokefirered-master"
RU_SRC = "/home/gyarados/AI/pret/pokeruby"
EM_SRC = caps.EM_ROOT

FAM_SRC = {"frlg": FR_SRC, "rs": RU_SRC, "em": EM_SRC}
JSON_NAME = {"fr": "firered", "lg": "leafgreen", "ruby": "ruby", "sapphire": "sapphire", "emerald": "emerald"}
# saved vars for REMATCH (3 vars: 13 counters x 3 bits + the active leader in var 2 bits 12-15).
# FRLG: 0x40AB-0x40AD are the only numbers vars.h leaves undefined; R/S: 0x407C-0x407E are undefined
# (only the debug menu names them); Emerald: VAR_UNUSED_0x40F7-0x40F9.
RM_VARS = {"frlg": 0x40AB, "rs": 0x407C, "em": 0x40F7}
GAME_CLEAR = {"frlg": 0x82C, "rs": 0x804, "em": 0x864}
# region layout, relative to the round 6 LEVEL255 cave (caps.GAMES[g]["cave"], 0x2000 long)
REGION = {"REMATCH": (0x2000, 0x6000), "FACILITY255": (0x8000, 0x0800), "FACILITYHACKMONS": (0x8800, 0x4000)}
EM_FH_SIZE = 0xC000
MARKER = {"REMATCH": b"IS2L-G3-REMATCH\0", "FACILITY255": b"IS2L-G3-FAC255\0\0", "FACILITYHACKMONS": b"IS2L-G3-FACHACK\0"}
TB_NPTR = {0: 2, 1: 3, 2: 3, 3: 1, 4: 3, 5: 2, 6: 4, 7: 3, 8: 4}


class Q7Error(Exception):
    pass


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def run(cmd, **kw):
    p = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if p.returncode:
        raise Q7Error("%s failed: %s" % (cmd[0], (p.stderr or p.stdout)[-2000:]))
    return p.stdout


# ------------------------------------------------------------------------------ text
CHARMAP = {" ": 0x00, "!": 0xAB, "?": 0xAC, ".": 0xAD, "-": 0xAE, ",": 0xB8, "'": 0xB4, "\n": 0xFE}
for i, c in enumerate("0123456789"):
    CHARMAP[c] = 0xA1 + i
for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
    CHARMAP[c] = 0xBB + i
for i, c in enumerate("abcdefghijklmnopqrstuvwxyz"):
    CHARMAP[c] = 0xD5 + i


def gtext(s):
    return bytes(CHARMAP[c] for c in s) + b"\xff"


# ------------------------------------------------------------------------------ ELF helpers
class Elf:
    def __init__(self, path, build_dir, tag):
        self.path = path
        self.syms = caps.symbols(path)
        self.funcs = {f["name"]: f for f in caps.disasm(path, os.path.join(build_dir, tag + ".dis"))}
        out = run(["arm-none-eabi-nm", "-S", path])
        self.size = {}
        for line in out.splitlines():
            p = line.split()
            if len(p) == 4:
                self.size.setdefault(p[3], int(p[1], 16))

    def a(self, name):
        if name not in self.syms:
            raise Q7Error("symbol %s missing in %s" % (name, self.path))
        return self.syms[name]


def hook_site(elf, clean, name, kind):
    """kind 'wrap': entry jump + trampoline orig_<name>; 'replace': entry jump only."""
    A = elf.a(name)
    f = elf.funcs.get(name)
    if not f:
        raise Q7Error("no disassembly for %s" % name)
    need = (8 if A % 4 == 0 else 10) if kind != "wrap16" else (16 if A % 4 == 0 else 18)
    disp, n = [], 0
    for ins in f["ins"]:
        if n >= need:
            break
        size = 4 if ins["m"] in ("bl", "blx") else 2
        disp.append(ins)
        n += size
    tramp = []
    if kind in ("wrap", "wrap16"):
        for ins in disp:
            m, o = ins["m"], ins["o"]
            off = ins["a"] - GBA
            hw = struct.unpack_from("<H", clean, off)[0]
            if m in ("bl", "blx", "bx") or m.startswith("b") and m not in ("bic", "bics") and re.match(r"^b(\.n|\.w|eq|ne|cs|cc|mi|pl|vs|vc|hi|ls|ge|lt|gt|le|al)?(\.n)?$", m):
                raise Q7Error("%s: branch %s in the displaced prologue" % (name, m))
            if "pc" in o.split(",")[-1] or re.search(r"\[pc", o):
                mm = re.match(r"(r\d), \[pc, #(\d+)\]", o)
                if m != "ldr" or not mm:
                    raise Q7Error("%s: pc-relative %s %s" % (name, m, o))
                lit = ((ins["a"] + 4) & ~3) + int(mm.group(2))
                val = struct.unpack_from("<I", clean, lit - GBA)[0]
                tramp.append("\tldr %s, =0x%08X" % (mm.group(1), val))
            else:
                tramp.append("\t.hword 0x%04X  @ %s %s" % (hw, m, o))
    return {"name": name, "addr": A, "len": n, "kind": kind, "tramp": tramp}


def hook_bytes(addr, target, n=0, kind="wrap"):
    if kind == "wrap16":
        if addr % 4 == 0:
            b = struct.pack("<6HI", 0xB408, 0x4B02, 0x469C, 0xBC08, 0x4760, 0x46C0, target | 1)
        else:
            b = struct.pack("<7HI", 0xB408, 0x4B02, 0x469C, 0xBC08, 0x4760, 0x46C0, 0x46C0, target | 1)
        return b + b"\xc0\x46" * ((n - len(b)) // 2)
    if addr % 4 == 0:
        return struct.pack("<HHI", 0x4B00, 0x4718, target | 1)       # ldr r3,[pc,#0]; bx r3; .word
    return struct.pack("<HHHI", 0x4B01, 0x4718, 0x46C0, target | 1)  # ldr r3,[pc,#4]; bx r3; nop; .word


# ------------------------------------------------------------------------------ records
REC = struct.Struct("<HH4H6BBBBB")
EV_KEYS = ("hp", "atk", "def", "spe", "spa", "spd")
FRUSTRATION = 218


def rec_of(m):
    moves = [x["id"] for x in m["moves"]] + [0] * (4 - len(m["moves"]))
    evs = [m.get("evs", {}).get(k, 0) for k in EV_KEYS]
    ivs = set(m.get("ivs", {}).values()) or {31}
    if len(ivs) != 1:
        raise Q7Error("mixed IVs not supported: %s" % m["species"]["name"])
    fr = 0 if FRUSTRATION in moves else 255
    return REC.pack(m["species"]["id"], (m.get("item") or {}).get("id", 0) or 0, *moves, *evs,
                    m["nature"]["id"], m["ability_natural"]["slot"], ivs.pop(), fr)


def asm_bytes(label, data, align=2):
    out = ["\t.align %d" % align, "\t.global %s" % label, "%s:" % label]
    for i in range(0, len(data), 16):
        out.append("\t.byte " + ", ".join("0x%02X" % b for b in data[i:i + 16]))
    return out


# ------------------------------------------------------------------------------ build one block
class Block:
    def __init__(self, name, base):
        self.name = name
        self.base = base
        self.c_defs = {}
        self.asm = []
        self.hooks = []           # hook_site dicts
        self.hook_targets = {}    # name -> C function
        self.script_sites = []    # (off, bytes-asm-label-expression) patched after link
        self.data_sites = []      # {"off","post","what"} plain data patches outside the region
        self.ptr_sites = []       # {"off","label","what"} literal-pool words set to a linked label's address
        self.info = {}
        self.live = False


def lg_asm(g):
    """The generator blob and the game's table, included unchanged (SHA-1s recorded in the block info)."""
    tab = os.path.join(LG_DIR, "tables", JSON_NAME[g] + ".lgt")
    return ["\t.align 2", "\t.global lg_code", "lg_code:", "\t.incbin \"%s\"" % LG_BLOB,
            "\t.align 2", "\t.global lg_table", "lg_table:", "\t.incbin \"%s\"" % tab], {
        "generator": LG_BLOB, "generator_sha1": sha1(open(LG_BLOB, "rb").read()), "generator_bytes": os.path.getsize(LG_BLOB),
        "table": tab, "table_sha1": sha1(open(tab, "rb").read()), "table_bytes": os.path.getsize(tab)}


def compile_block(g, G, fam, blk, build_dir):
    """Write game.h + hooks.s, compile blocks.c, link at the region base. Returns (blob, syms)."""
    d = os.path.join(build_dir, g, blk.name + ("-LIVE" if blk.live else ""))
    os.makedirs(d, exist_ok=True)
    hdr = ["/* generated by q7.py */"]
    for k, v in sorted(blk.c_defs.items()):
        hdr.append("#define %s %s" % (k, v))
    open(os.path.join(d, "game.h"), "w").write("\n".join(hdr) + "\n")
    s = ["\t.syntax unified", "\t.thumb", "\t.section .marker,\"a\"", "\t.ascii \"%s\"" % (MARKER_LIVE[blk.name] if blk.live else MARKER[blk.name]).decode().replace("\0", "\\0"),
         "\t.section .text.hooks,\"ax\"", "\t.align 2"]
    for r in range(8):
        s += ["\t.global _call_via_r%d" % r, "\t.thumb_func", "_call_via_r%d:" % r, "\tbx r%d" % r, "\tnop"]
    for h in blk.hooks:
        if h["kind"] not in ("wrap", "wrap16"):
            continue
        ret = h["addr"] + h["len"]
        s += ["\t.align 2", "\t.global orig_%s" % h["name"], "\t.thumb_func", "orig_%s:" % h["name"]] + h["tramp"] + [
            "\tpush {r0, r1}", "\tldr r0, =0x%08X" % (ret | 1), "\tstr r0, [sp, #4]", "\tpop {r0, pc}", "\t.pool"]
    s += ["\t.section .rodata.blockdata,\"a\""] + blk.asm
    open(os.path.join(d, "hooks.s"), "w").write("\n".join(s) + "\n")
    lo, size = REGION[blk.name]
    if fam == "em" and blk.name == "FACILITYHACKMONS":
        size = EM_FH_SIZE           # Emerald keeps the retail set table and adds its own pool table here
    base = GBA + G["cave"] + lo
    open(os.path.join(d, "link.ld"), "w").write(
        "SECTIONS {\n . = 0x%08X;\n .text : { KEEP(*(.marker)) *(.text*) *(.rodata*) }\n"
        " .bad : { *(.data*) *(.bss*) *(COMMON) }\n /DISCARD/ : { *(.comment) *(.ARM.attributes) *(.note*) }\n}\n" % base)
    fam_def = {"frlg": "FAM_FRLG", "rs": "FAM_RS", "em": "FAM_EM"}[fam]
    bdef = {"REMATCH": "BLOCK_REMATCH", "FACILITY255": "BLOCK_F255", "FACILITYHACKMONS": "BLOCK_FH"}[blk.name]
    run(["arm-none-eabi-gcc", "-c", "-mthumb", "-mcpu=arm7tdmi", "-Os", "-ffreestanding", "-fno-builtin", "-nostdlib",
         "-fno-common", "-fno-pic", "-Wall", "-Werror", "-Wno-unused-function", "-D" + fam_def, "-D" + bdef]
        + (["-DLIVE", "-fno-tree-loop-distribute-patterns"] if blk.live else []) + [
         "-I", d, os.path.join(HERE, "src", "blocks.c"), "-o", os.path.join(d, "blocks.o")])
    run(["arm-none-eabi-as", "-mthumb", "-mcpu=arm7tdmi", os.path.join(d, "hooks.s"), "-o", os.path.join(d, "hooks.o")])
    run(["arm-none-eabi-ld", "-T", os.path.join(d, "link.ld"), "-o", os.path.join(d, "block.elf"),
         os.path.join(d, "blocks.o"), os.path.join(d, "hooks.o")])
    hd = run(["arm-none-eabi-objdump", "-h", os.path.join(d, "block.elf")])
    for line in hd.splitlines():
        p = line.split()
        if len(p) > 3 and p[1] == ".bad" and int(p[2], 16):
            raise Q7Error("%s %s: writable data in the block" % (g, blk.name))
    run(["arm-none-eabi-objcopy", "-O", "binary", "-j", ".text", os.path.join(d, "block.elf"), os.path.join(d, "block.bin")])
    blob = open(os.path.join(d, "block.bin"), "rb").read()
    if len(blob) > size:
        raise Q7Error("%s %s: %d bytes, region holds %d" % (g, blk.name, len(blob), size))
    syms = {}
    for line in run(["arm-none-eabi-nm", os.path.join(d, "block.elf")]).splitlines():
        p = line.split()
        if len(p) == 3:
            syms[p[2]] = int(p[0], 16)
    run(["arm-none-eabi-objdump", "-d", os.path.join(d, "block.elf")], ) and open(os.path.join(d, "block.dis"), "w").write(
        run(["arm-none-eabi-objdump", "-d", "-j", ".text", os.path.join(d, "block.elf")]))
    return base, blob, syms


def common_defs(fam, elf, G):
    c = {"L255_TABLE": "0x%08Xu" % (GBA + G["cave"])}
    for n in ("CreateMonWithNature", "SetMonData", "GetMonData", "CalculateMonStats", "SetMonMoveSlot", "ZeroEnemyPartyMons",
              "Random", "VarGet", "VarSet", "gEnemyParty", "gSpecialVar_0x8004"):
        sym = "GetMonData3" if (n == "GetMonData" and fam != "rs") else n   # E/FRLG: GetMonData is a macro over GetMonData3
        c["A_" + n] = "0x%08Xu" % elf.a(sym)
    c["A_gTrainerBattleOpponent"] = "0x%08Xu" % elf.a("gTrainerBattleOpponent" if fam == "rs" else "gTrainerBattleOpponent_A")
    c["A_gBaseStats"] = "0x%08Xu" % elf.a("gBaseStats" if fam == "rs" else "gSpeciesInfo")
    if fam == "rs":
        c["AI_FLAGS_PTR"] = "(*(volatile u32 *)(0x%08Xu + 0x16800 + 0x0C))" % elf.a("gSharedMem")
    else:
        # lane K4 (X1's finding, pret pokefirered/pokeemerald include/battle.h): gBattleResources is a POINTER variable
        # (extern struct BattleResources *gBattleResources); ai is its 6th pointer (+0x14) and aiFlags sits at +0x0C of
        # AI_ThinkingStruct (u8, u8, u16, s8[4], u32 funcResult, then u32 aiFlags). So three loads: the variable, ai, the field.
        # (The old form read the word at &gBattleResources + 0x14, a different variable, and OR'ed the flags into memory
        # the battle AI never reads.)
        c["AI_FLAGS_PTR"] = "(*(volatile u32 *)(*(volatile u32 *)(*(volatile u32 *)0x%08Xu + 0x14) + 0x0C))" % elf.a("gBattleResources")
    return c


# ------------------------------------------------------------------------------ REMATCH
def find_trainerbattles(rom, tid):
    """Every trainerbattle command (types 0-8, not 5/7) for trainer tid: (off, type, len, ptrs)."""
    out = []
    pat = re.compile(re.escape(b"\x5c") + b"[\x00-\x08]" + re.escape(struct.pack("<H", tid)))
    for m in pat.finditer(rom):
        off = m.start()
        t = rom[off + 1]
        if t in (5, 7):
            continue
        n = TB_NPTR[t]
        if rom[off + 4:off + 6] != b"\x00\x00":
            continue
        ptrs = struct.unpack_from("<%dI" % n, rom, off + 6)
        if not all(GBA <= p < GBA + 0x1000000 for p in ptrs):
            continue
        out.append({"off": off, "type": t, "len": 6 + 4 * n, "ptrs": ptrs})
    return out


def src_trainerbattle_count(fam, const):
    root = os.path.join(FAM_SRC[fam], "data", "maps")
    n, files = 0, set()
    rx = re.compile(r"^\s*trainerbattle(?!_rematch)\w*\s+%s\b" % re.escape(const))
    for dp, dn, fn in os.walk(root):
        for f in fn:
            if f == "scripts.inc":
                for line in open(os.path.join(dp, f), errors="replace"):
                    if rx.match(line):
                        n += 1
                        files.add(os.path.join(dp, f))
    return n, sorted(files)


def leader_tm_check(fam, files, tm, move):
    """The TM the leader's own map script gives (cross-check of the JSON reward)."""
    found = set()
    for f in files:
        t = open(f, errors="replace").read()
        for m in re.finditer(r"(?:giveitem\w*|checkitemspace)\s+(?:[A-Za-z_0-9]+,\s*)?ITEM_TM(\d\d|_[A-Z_]+)", t):
            found.add(m.group(1))
    want = {"%02d" % tm, "_" + move.upper().replace(" ", "_").replace("-", "_")}
    return bool(found & want), sorted(found)


def build_rematch(g, G, fam, elf, clean, data_json, live=False):
    blk = Block("REMATCH", None)
    blk.live = live
    leaders = data_json["leaders"]
    if len(leaders) > 15:
        raise Q7Error("too many leaders")
    blk.c_defs.update(common_defs(fam, elf, G))
    blk.c_defs.update({"RM_LEADERS": len(leaders), "RM_TEAMS": REMATCH_TEAMS, "RM_VAR0": "0x%04X" % RM_VARS[fam],
                       "RM_AI_FLAGS": "0x%Xu" % REMATCH_AI_FLAGS})
    blk.hooks = [hook_site(elf, clean, "CreateNPCTrainerParty", "wrap"), hook_site(elf, clean, "BattleAI_SetupAIData", "wrap")]
    blk.hook_targets = {"CreateNPCTrainerParty": "rm_CreateNPCTrainerParty", "BattleAI_SetupAIData": "rm_BattleAI_SetupAIData"}
    teams, ids, slots, scripts, rows = b"", [], [], [], []
    bagfull_common = elf.syms.get("Common_EventScript_ShowBagIsFull")
    for i, L in enumerate(leaders):
        if len(L["teams"]) < REMATCH_TEAMS:
            raise Q7Error("%s: %d teams" % (L["key"], len(L["teams"])))
        for t in L["teams"][:REMATCH_TEAMS]:
            if len(t["party"]) != 6:
                raise Q7Error("%s team %d size" % (L["key"], t["index"]))
            teams += b"".join(rec_of(m) for m in t["party"])
        const = L["trainer_ref"]["constant"]
        tids = [L["trainer_ref"]["value"]]
        consts = [const]
        if fam == "frlg" and L["role"] == "champion":
            consts = ["TRAINER_CHAMPION_FIRST_SQUIRTLE", "TRAINER_CHAMPION_FIRST_BULBASAUR", "TRAINER_CHAMPION_FIRST_CHARMANDER"]
            tids = [438, 439, 440]
        ids += tids + [0xFFFF] * (4 - len(tids))
        slots += [i // 5, (i % 5) * 3]
        role = "gym" if L["role"].startswith("gym") else L["role"]
        reward = L.get("reward") or None
        tm_item = None
        sites = []
        for tid, cn in zip(tids, consts):
            found = find_trainerbattles(clean, tid)
            nsrc, files = src_trainerbattle_count(fam, cn)
            if len(found) != nsrc:
                raise Q7Error("%s %s: ROM scan %d commands, source %d" % (g, cn, len(found), nsrc))
            if reward and reward.get("tm"):
                ok, seen = leader_tm_check(fam, files, reward["tm"], reward["move"])
                if not ok or reward["item_id"] != 288 + reward["tm"]:
                    raise Q7Error("%s %s: reward TM%s not in the leader's script (%s)" % (g, cn, reward["tm"], seen))
                tm_item = reward["item_id"]
            for c in found:
                defeat = c["ptrs"][0] if c["type"] == 3 else c["ptrs"][1]
                if L["key"] == "norman":
                    # Norman's battle command (no intro) is only reached before his badge; intercept the start
                    # of his talk script instead: lock, faceplayer, copyvar 0x8000 (switch).
                    lab = "PetalburgCity_Gym_EventScript_Norman"
                    so = elf.a(lab) - GBA
                    pre = clean[so:so + 7]
                    if pre[:5] != b"\x6a\x5a\x19\x00\x80":
                        raise Q7Error("%s Norman script start %s" % (g, pre.hex()))
                    sites.append({"off": so, "len": 7, "tid": tid, "defeat": defeat, "where": lab, "cont": "orig"})
                elif role == "gym":
                    if c["type"] == 3:
                        raise Q7Error("%s %s: gym command type 3 not at the script start" % (g, cn))
                    sites.append({"off": c["off"], "len": c["len"], "tid": tid, "defeat": defeat,
                                  "where": "trainerbattle type %d" % c["type"], "cont": "orig"})
                else:
                    if c["type"] != 3:
                        raise Q7Error("%s %s: league command type %d" % (g, cn, c["type"]))
                    sites.append({"off": c["off"], "len": c["len"], "tid": tid, "defeat": defeat,
                                  "where": "trainerbattle_no_intro", "cont": "after"})
        if role == "gym" and not tm_item:
            raise Q7Error("%s %s: gym leader without TM" % (g, L["key"]))
        bagfull = bagfull_common
        if fam == "frlg" and tm_item:
            cand = [n for n in elf.syms if n.endswith("_EventScript_NoRoomForTM%02d" % reward["tm"])]
            if len(cand) != 1:
                raise Q7Error("%s: no-room script for TM%02d: %s" % (g, reward["tm"], cand))
            bagfull = elf.a(cand[0])
        for k, s in enumerate(sites):
            lab = "rm_s%d_%d" % (i, k)
            body = ["\t.align 2", "%s:" % lab,
                    "\t.byte 0x2B; .2byte 0x%04X" % GAME_CLEAR[fam],             # checkflag FLAG_SYS_GAME_CLEAR
                    "\t.byte 0x06, 0x00; .4byte %s_d" % lab]                     # goto_if_unset -> original
            if role == "gym":
                body.append("\t.byte 0x6A, 0x5A")                                # lock, faceplayer
            body += ["\t.byte 0x0F, 0x00; .4byte rm_text_q; .byte 0x09, 0x05",   # msgbox YESNO
                     "\t.byte 0x21; .2byte 0x800D, 0x0000",                       # compare VAR_RESULT, NO
                     "\t.byte 0x06, 0x01; .4byte %s_n" % lab,                     # goto_if_eq -> no
                     "\t.byte 0x68",                                              # closemessage
                     "\t.byte 0x16; .2byte 0x8004, %d" % i,                       # setvar VAR_0x8004, leader
                     "\t.byte 0x23; .4byte rm_begin",                             # callnative rm_begin
                     "\t.byte 0x5C, 0x03; .2byte %d, 0; .4byte 0x%08X" % (s["tid"], s["defeat"]),  # trainerbattle_no_intro
                     "\t.byte 0x23; .4byte rm_won"]                               # callnative rm_won (win only)
            if tm_item:
                body += ["\t.byte 0x1A; .2byte 0x8000, %d" % tm_item,             # giveitem TM (ADD, game routine)
                         "\t.byte 0x1A; .2byte 0x8001, 1",
                         "\t.byte 0x09, 0x00",                                     # callstd STD_OBTAIN_ITEM
                         "\t.byte 0x21; .2byte 0x800D, 0x0000",
                         "\t.byte 0x06, 0x01; .4byte 0x%08X" % bagfull]           # the game's own no-room script
            if s["cont"] == "after":
                body.append("\t.byte 0x05; .4byte 0x%08X" % (GBA + s["off"] + s["len"]))  # continue as beaten
            else:
                body.append("\t.byte 0x6C, 0x02")                                # release, end
            body += ["%s_n:" % lab, "\t.byte 0x23; .4byte rm_clear", "\t.byte 0x68",
                     "%s_d:" % lab]
            orig = clean[s["off"]:s["off"] + s["len"]]
            body.append("\t.byte " + ", ".join("0x%02X" % b for b in orig))
            body.append("\t.byte 0x05; .4byte 0x%08X" % (GBA + s["off"] + s["len"]))
            scripts += body
            blk.script_sites.append({"off": s["off"], "len": s["len"], "label": lab, "pre": orig,
                                     "what": "%s (%s): %s -> goto rematch wrapper" % (L["name"], s["tid"], s["where"])})
        rows.append({"key": L["key"], "name": L["name"], "role": L["role"], "trainer_ids": tids, "tm_item": tm_item,
                     "sites": ["0x%06X" % s["off"] for s in sites]})
    ladder = REMATCH_LADDER + [REMATCH_AFTER]
    if live:
        themes = bytes([(L["theme_types"][0]["id"] if isinstance(L.get("theme_types"), list) and L["theme_types"] else 0xFF) for L in leaders])
        blk.asm += asm_bytes("rm_theme", themes, 0)
        la, linfo = lg_asm(g)
        blk.asm += la
        blk.c_defs["A_ZeroMonData"] = "0x%08Xu" % elf.a("ZeroMonData")
    else:
        blk.asm += asm_bytes("rm_teams", teams, 2)
    blk.asm += asm_bytes("rm_ids", struct.pack("<%dH" % len(ids), *ids), 1)
    blk.asm += asm_bytes("rm_ladder", struct.pack("<%dH" % len(ladder), *ladder), 1)
    blk.asm += asm_bytes("rm_slot", bytes(slots), 0)
    blk.asm += asm_bytes("rm_text_q", gtext(REMATCH_TEXT), 0)
    blk.asm += scripts
    blk.info = {"leaders": rows, "vars": ["0x%04X" % (RM_VARS[fam] + k) for k in range(3)], "ladder": REMATCH_LADDER,
                "after": REMATCH_AFTER, "teams_per_leader": REMATCH_TEAMS, "ai_flags": "0x%X" % REMATCH_AI_FLAGS,
                "team_table_bytes": len(teams)}
    if live:
        blk.info.pop("teams_per_leader")
        blk.info.pop("team_table_bytes")
        blk.info["mode"] = "LIVE"
        blk.info["live"] = dict(linfo, request="mode 0 (team), theme = the leader's type (game id; 0xFF mixed for the Champion), "
                                "size 6, seed = Random()<<16 | Random() at battle start",
                                themes={L["key"]: (L["theme_types"][0]["name"] if isinstance(L.get("theme_types"), list) and L["theme_types"] else "mixed") for L in leaders})
    else:
        blk.info["mode"] = "POOL"
    return blk


# ------------------------------------------------------------------------------ FACILITY255
def build_f255(g, G, fam, elf, clean):
    blk = Block("FACILITY255", None)
    blk.c_defs.update(common_defs(fam, elf, G))
    if fam == "rs":
        blk.hooks = [hook_site(elf, clean, "StartSpecialBattle", "wrap")]
        blk.hook_targets = {"StartSpecialBattle": "f255_StartSpecialBattle"}
        blk.info = {"facilities": ["Battle Tower (single, Lv. 50 and Lv. 100): the three opponents are re-levelled to 255 "
                                   "after StartSpecialBattle builds them (record-mixing and e-Reader trainers included)"],
                    "player_rule": "unchanged: Lv. 50 entry still refuses Pokemon above 50; R/S never scales the player's team"}
    elif fam == "frlg":
        blk.hooks = [hook_site(elf, clean, "GetPartyMaxLevel", "wrap")]
        blk.hook_targets = {"GetPartyMaxLevel": "f255_GetPartyMaxLevel"}
        blk.info = {"facilities": ["Trainer Tower (single, double, knockout, mixed; all solo): enemy level 255 instead of "
                                   "the player's highest level (GetPartyMaxLevel is only called by BuildEnemyParty)"],
                    "player_rule": "unchanged: Trainer Tower has no player level rule"}
    else:
        blk.c_defs["A_GetHighestLevelInPlayerParty"] = "0x%08Xu" % elf.a("GetHighestLevelInPlayerParty")
        blk.c_defs["VAR_FRONTIER_BATTLE_MODE"] = "0x40CE"
        blk.hooks = [hook_site(elf, clean, "GetFrontierEnemyMonLevel", "replace"),
                     hook_site(elf, clean, "GenerateBattlePyramidWildMon", "wrap"),
                     hook_site(elf, clean, "TryGenerateBattlePikeWildMon", "wrap")]
        blk.hook_targets = {"GetFrontierEnemyMonLevel": "f255_GetFrontierEnemyMonLevel",
                            "GenerateBattlePyramidWildMon": "f255_GenerateBattlePyramidWildMon",
                            "TryGenerateBattlePikeWildMon": "f255_TryGenerateBattlePikeWildMon"}
        blk.info = {"facilities": ["Battle Tower, Dome, Palace, Arena, Factory, Pike, Pyramid: GetFrontierEnemyMonLevel returns 255 "
                                   "in singles/doubles (trainers, Frontier Brains, both sides' Factory rentals)",
                                   "Pike and Pyramid wild Pokemon re-levelled to 255 after the game builds them"],
                    "multi": "VAR_FRONTIER_BATTLE_MODE multis (2) and link multis (3) keep the retail rule",
                    "player_rule": "Factory rentals of the player follow the same rule (255); Lv. 50 entry checks unchanged",
                    "tents": "Battle Tents (Slateport, Verdanturf, Fallarbor) are not Frontier facilities and are unchanged"}
    return blk


# ------------------------------------------------------------------------------ FACILITYHACKMONS
def build_fh(g, G, fam, elf, clean, fac, live=False):
    blk = Block("FACILITYHACKMONS", None)
    blk.live = live
    blk.c_defs.update(common_defs(fam, elf, G))
    pool = fac["pool"]
    if len(pool) != FH_POOL:
        raise Q7Error("%s pool size %d" % (g, len(pool)))
    blk.c_defs["FH_POOL"] = FH_POOL
    linfo = None
    if live:
        la, linfo = lg_asm(g)
        blk.c_defs["A_ZeroMonData"] = "0x%08Xu" % elf.a("ZeroMonData")
    if fam in ("rs", "frlg") and not live:
        blk.asm += asm_bytes("fh_pool", b"".join(rec_of(m) for m in pool), 2)
    if fam == "rs":
        blk.hooks = [hook_site(elf, clean, "FillBattleTowerTrainerParty", "wrap")]
        blk.hook_targets = {"FillBattleTowerTrainerParty": "fh_FillBattleTowerTrainerParty"}
        blk.info = {"facility": "Battle Tower", "model": "pool: three random pool sets (unique species and items) at the "
                    "level the retail builder chose; IVs 31, EVs 255, nature and ability slot from the set"}
    elif fam == "frlg":
        f = [x for x in fac["facilities"] if x["key"] == "trainer_tower"][0]
        tt = []
        for t in f["teams"]:
            if len(t["pool_indices"]) < 3:
                raise Q7Error("team size")
            tt += t["pool_indices"][:3]
        blk.c_defs["FH_TEAMS"] = len(f["teams"])
        blk.c_defs["A_sTrainerTowerState"] = "0x%08Xu" % elf.a("sTrainerTowerState")
        if not live:
            blk.asm += asm_bytes("fh_teams", struct.pack("<%dH" % len(tt), *tt), 1)
        blk.hooks = [hook_site(elf, clean, "BuildEnemyParty", "wrap")]
        blk.hook_targets = {"BuildEnemyParty": "fh_BuildEnemyParty"}
        blk.info = {"facility": "Trainer Tower", "model": "per trainer: teams[rand %% %d]; slots per floor from BuildEnemyParty: "
                    "single and mixed 2 (members 0-1 of one team), double 1 per trainer (two teams), knockout 1" % len(f["teams"])}
    else:
        em_fh_data(blk, elf, clean, pool, live)
    if live:
        blk.asm += la
        blk.info["mode"] = "LIVE"
        blk.info["live"] = dict(linfo)
        if fam == "rs":
            blk.info["model"] = ("LIVE: after the retail builder ran, the three opponents are generated at battle start "
                                 "(facility single-set mode, size 3, item clause) at the level the retail builder chose; "
                                 "IVs 31, EVs 255, nature and ability slot from the generator")
        elif fam == "frlg":
            blk.info["model"] = ("LIVE: per-trainer mixed teams generated at battle start (mode 0, theme mixed): single and mixed "
                                 "floors one call for the trainer's slots (1-2), double floors one member per trainer (the second "
                                 "excludes the first's species), knockout floors one member")
    else:
        blk.info["mode"] = "POOL"
    return blk


def em_single_ability(clean, elf, species):
    """True when the species has one ability (or both slots are the same), so any personality gives the stated one."""
    a = elf.a("gSpeciesInfo") - GBA + 28 * species
    return clean[a + 23] == 0 or clean[a + 23] == clean[a + 22]


def em_words(clean, value):
    """4-aligned words equal to value (literal-pool references)."""
    w = struct.pack("<I", value)
    return [o for o in range(0, len(clean) - 3, 4) if clean[o:o + 4] == w]


EM_POOL_MARK = 0x80          # evSpread bit 7: a pool set (the game only reads bits 0-5)
EM_POOL_SLOT = 0x40          # evSpread bit 6: the pool set's ability slot


def lgt_items(game):
    """Every held item the generator can give in this game: the general items and the type items of its table (SPEC.md)."""
    t = open(os.path.join(LG_DIR, "tables", game + ".lgt"), "rb").read()
    offs = struct.unpack_from("<8H", t, 16)
    o, n = offs[5], t[6]
    h, tl = t[o], t[o + 1]
    ids = list(struct.unpack_from("<%dH" % (h + tl + 2 * n), t, o + 4))
    return sorted(set(ids) - {0})


# ======================================================================== lane Z3 (quant10): Emerald Battle Dome / Factory LIVE
Z3_LC_BASE = 0x0203F000           # RAM cache: free EWRAM after the game's last EWRAM variable (checked against the ELF)
Z3_LC_SIZE = 48 + 160 * 16 + 120  # header + 160 sets + generator output buffer (3 members)
Z3_CACHE_FUNCS = {"SetFacilityTrainerAndMonPtrs", "CreateFrontierFactorySelectableMons", "SetRentalsToOpponentParty",
                  "SetPlayerAndOpponentParties", "GenerateInitialRentalMons", "GetOpponentMostCommonMonType",
                  "GetOpponentBattleStyle", "RestorePlayerPartyHeldItems"}
Z3_RETAIL_FUNCS = {"SetFacilityPtrsGetLevel", "SetTentPtrsGetLevel"}
Z3_HOOKS = {"CallBattleDomeFunction": "fh_CallBattleDomeFunction", "CallBattleFactoryFunction": "fh_CallBattleFactoryFunction",
            "DoBattleFactorySelectScreen": "fh_DoBattleFactorySelectScreen", "DoBattleFactorySwapScreen": "fh_DoBattleFactorySwapScreen",
            "GetRandomFrontierMonFromSet": "fh_GetRandomFrontierMonFromSet", "GetFactoryMonId": "fh_GetFactoryMonId",
            "GetFrontierBrainMonSpecies": "fh_GetFrontierBrainMonSpecies", "GetFrontierBrainMonMove": "fh_GetFrontierBrainMonMove",
            "GetFrontierBrainMonNature": "fh_GetFrontierBrainMonNature", "GetFrontierBrainMonEvs": "fh_GetFrontierBrainMonEvs"}


def em_frontier_offsets():
    """SaveBlock2 offsets from the pret source (pokeemerald include/global.h), compiled with the game's own compiler (agbcc,
    pret's tools/agbcc): lane R1 (quant14). Lane Z3 compiled them with arm-none-eabi-gcc, whose AAPCS layout differs from
    agbcc's (struct BattleDomeTrainer is 2 bytes there and 4 in the game; a struct before challengeStatus is 4 bytes shorter),
    so every Z3 offset was 4 or 0x24 bytes short of the game's. The values are checked against pret's offset comments and
    against the literals the game's own code loads (TrainerIdToDomeTournamentId: domeTrainers, stride 4).
    Spare saved bytes (named unused, or compiler padding before a 2-aligned field; no code reads or writes them):
      Dome seed (32 bits)    frontier.unused_DC4 (u16), frontier.unused_EFA, frontier.unused_EFB
      Factory seed (24 bits) padding2 (after the Pike hint bitfield byte), padding3 (after pyramidTrainerFlags),
                             padding4 (after pyramidLightRadius)
      Factory pick counter   frontier.domeUnused"""
    fields = ["unused_DC4", "unused_EFA", "unused_EFB", "domeUnused", "challengeStatus", "domeTrainers", "domeMonIds", "domeLvlMode",
              "rentalMons", "pikeTotalStreaks", "pikeHeldItemsBackup", "pyramidTrainerFlags", "pyramidBag", "pyramidLightRadius",
              "verdanturfTentPrize", "selectedPartyMons"]
    src = ['#include "global.h"', "#define OF(f) ((int)&((struct SaveBlock2 *)0)->frontier.f)", "const int o[] = {"]
    src += ["OF(%s)," % f for f in fields]
    src += ["sizeof(struct RentalMon), sizeof(struct BattleDomeTrainer) };"]
    d = os.path.join(HERE, "build", "r1-offsets")
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "off.c"), "w").write("\n".join(src) + "\n")
    agb = os.path.join(EM_SRC, "tools", "agbcc")
    run(["cpp", "-nostdinc", "-undef", "-P", "-I", os.path.join(agb, "include"), "-iquote", os.path.join(EM_SRC, "include"),
         "-iquote", os.path.join(EM_SRC, "gflib"), "-Wno-trigraphs", "-DMODERN=0", os.path.join(d, "off.c"), "-o", os.path.join(d, "off.i")])
    run([os.path.join(agb, "bin", "agbcc"), "-mthumb-interwork", "-O2", "-fhex-asm", os.path.join(d, "off.i"), "-o", os.path.join(d, "off.s")])
    words = [int(l.split()[1], 16) for l in open(os.path.join(d, "off.s")).read().split("\no:", 1)[1].splitlines()
             if l.strip().startswith(".word")]
    if len(words) != len(fields) + 2:
        raise Q7Error("Emerald frontier offsets: agbcc output has %d words" % len(words))
    o = dict(zip(fields + ["s_rental", "s_dometr"], words))
    pret_comments = {"challengeStatus": 0xCA8, "selectedPartyMons": 0xCAA, "domeUnused": 0xD09, "domeLvlMode": 0xD0A,
                     "domeTrainers": 0xD24, "domeMonIds": 0xD64, "unused_DC4": 0xDC4, "pikeTotalStreaks": 0xE0C,
                     "pikeHeldItemsBackup": 0xE12, "pyramidTrainerFlags": 0xE2A, "pyramidBag": 0xE2C, "pyramidLightRadius": 0xE68,
                     "verdanturfTentPrize": 0xE6A, "rentalMons": 0xE70, "unused_EFA": 0xEFA, "unused_EFB": 0xEFB}
    pad2, pad3, pad4 = o["pikeHeldItemsBackup"] - 1, o["pyramidBag"] - 1, o["verdanturfTentPrize"] - 1
    checks = [all(o[k] == v for k, v in pret_comments.items()), o["s_rental"] == 12, o["s_dometr"] == 4,
              o["domeMonIds"] - o["domeTrainers"] == 16 * o["s_dometr"], o["selectedPartyMons"] == o["challengeStatus"] + 2]
    if not all(checks):
        raise Q7Error("Emerald frontier offsets: unexpected layout %s %s" % (o, checks))
    o.update({"pad2": pad2, "pad3": pad3, "pad4": pad4, "lvlMode_byte": o["challengeStatus"] + 1})
    return o


def em_offsets_in_rom(elf, clean, o):
    """The game's own code loads these offsets: TrainerIdToDomeTournamentId's literal pool holds domeTrainers and it steps the
    array by 4 (lsls r1, r2, #2); some function's literal pool holds domeMonIds."""
    a = elf.a("TrainerIdToDomeTournamentId") - GBA
    body = clean[a:a + 0x48]
    lit = struct.pack("<I", o["domeTrainers"]) in body
    stride = bytes.fromhex("9100") in body
    mons = struct.pack("<I", o["domeMonIds"]) in clean
    if not (lit and stride and mons):
        raise Q7Error("Emerald frontier offsets not seen in the game's code: domeTrainers literal %s, stride-4 step %s, domeMonIds literal %s" % (lit, stride, mons))
    return {"TrainerIdToDomeTournamentId_literal": "0x%X" % o["domeTrainers"], "stride_step": "lsls r1, r2, #2", "domeMonIds_literal": "0x%X" % o["domeMonIds"]}


def z3_src_unused():
    """No pret source line names the spare fields (only their declarations in global.h)."""
    hits = {}
    for f in ("unused_DC4", "unused_EFA", "unused_EFB", "domeUnused"):
        p = subprocess.run(["grep", "-rlw", f, os.path.join(EM_SRC, "src"), os.path.join(EM_SRC, "include")], capture_output=True, text=True)
        hits[f] = sorted(x.replace(EM_SRC + "/", "") for x in p.stdout.split())
    if any(v != ["include/global.h"] for v in hits.values()):
        raise Q7Error("Emerald: a spare frontier field is used in the source: %s" % hits)
    return hits


def z3_live(blk, elf, clean, fm_refs):
    """Lane Z3: the Dome and Factory read their sets from the RAM cache. Literal &gBattleFrontierMons in the Dome/Factory
    functions -> the cache; the two shared setters keep the retail table (SetFacilityPtrsGetLevel is wrapped)."""
    starts = []      # every text symbol by address (static functions may share a name, e.g. GenerateInitialRentalMons)
    for line in run(["arm-none-eabi-nm", "-n", elf.path]).splitlines():
        p = line.split()
        if len(p) == 3 and p[1] in "tT" and p[0].startswith("08") and not p[2].startswith("$"):
            starts.append((int(p[0], 16), p[2]))
    import bisect
    keys = [a for a, _ in starts]
    seen = {}
    for o in fm_refs:
        fn = starts[bisect.bisect_right(keys, GBA + o) - 1][1]
        seen[o] = fn
        if fn in Z3_CACHE_FUNCS:
            blk.ptr_sites.append({"off": o, "label": "lc_mons", "what": "literal &gBattleFrontierMons in %s -> RAM cache 0x%08X (Dome/Factory LIVE)" % (fn, Z3_LC_BASE + 48)})
        elif fn not in Z3_RETAIL_FUNCS:
            raise Q7Error("Emerald: &gBattleFrontierMons in unexpected function %s" % fn)
    if set(seen.values()) != Z3_CACHE_FUNCS | Z3_RETAIL_FUNCS:
        raise Q7Error("Emerald: literal map %s" % seen)
    ew = [l for l in run(["arm-none-eabi-readelf", "-S", elf.path]).splitlines() if " ewram " in l][0].split()
    i = ew.index("ewram")
    ew_end = int(ew[i + 2], 16) + int(ew[i + 4], 16)
    if not (ew_end <= Z3_LC_BASE and Z3_LC_BASE + Z3_LC_SIZE <= 0x02040000):
        raise Q7Error("Emerald: RAM cache 0x%08X not in free EWRAM (game ends at 0x%08X)" % (Z3_LC_BASE, ew_end))
    o = em_frontier_offsets()
    blk.z3 = {"offsets": {k: "0x%X" % v for k, v in o.items()}, "rom_evidence": em_offsets_in_rom(elf, clean, o), "ewram_end": "0x%08X" % ew_end, "src_unused": z3_src_unused(),
              "literal_map": {"0x%X" % k: v for k, v in seen.items()}, "cache": "0x%08X-0x%08X" % (Z3_LC_BASE, Z3_LC_BASE + Z3_LC_SIZE)}
    blk.info["z3"] = blk.z3
    blk.info["model"] = ("LIVE: no pool set table; fh_items = the retail item table + every item the generator can give (%d entries); "
                         "every literal &gBattleFrontierHeldItems points at it" % (len(blk.asm) and int(blk.c_defs["FH_NITEMS"].rstrip("u"))))
    blk.asm += ["\t.global lc_mons", "\t.set lc_mons, 0x%08X" % (Z3_LC_BASE + 48)]
    blk.c_defs.update({"LC_BASE": "0x%08Xu" % Z3_LC_BASE, "LC_MONS": "0x%08Xu" % (Z3_LC_BASE + 48),
                       "SB_DSEED0": "0x%Xu" % o["unused_DC4"], "SB_DSEED2": "0x%Xu" % o["unused_EFA"], "SB_DSEED3": "0x%Xu" % o["unused_EFB"],
                       "SB_FSEED0": "0x%Xu" % o["pad2"], "SB_FSEED1": "0x%Xu" % o["pad3"], "SB_FSEED2": "0x%Xu" % o["pad4"],
                       "SB_FCOUNT": "0x%Xu" % o["domeUnused"], "SB_LVLMODE": "0x%Xu" % o["lvlMode_byte"],
                       "SB_DOMETR": "0x%Xu" % o["domeTrainers"], "SB_DOMETR_SIZE": "%du" % o["s_dometr"], "SB_DOMEMONS": "0x%Xu" % o["domeMonIds"], "SB_DOMELVL": "0x%Xu" % o["domeLvlMode"],
                       "DOME_FUNC_INIT_RESULTS_TREE": "21u", "DOME_FUNC_INIT_TRAINERS": "22u", "FACTORY_FUNC_GENERATE_RENTAL_MONS": "13u",
                       "A_GetDomeTrainerSelectedMons": "0x%08Xu" % elf.a("GetDomeTrainerSelectedMons"),
                       "A_TrainerIdToDomeTournamentId": "0x%08Xu" % elf.a("TrainerIdToDomeTournamentId"),
                       "A_SetFacilityPtrsGetLevel": "0x%08Xu" % elf.a("SetFacilityPtrsGetLevel")})
    for name, tgt in Z3_HOOKS.items():
        blk.hooks.append(hook_site(elf, clean, name, "wrap"))
        blk.hook_targets[name] = tgt


def em_fh_data(blk, elf, clean, pool, live=False):
    """Lane E2: the retail gBattleFrontierMons and gBattleFrontierHeldItems stay as they are (Battle Tower multis and
    link multis use them); the pool gets its own set table and a longer item table in the block region, every literal
    reference to the two retail tables points at the new ones, and SetFacilityPtrsGetLevel puts the retail table back
    when the Tower runs a multi or link multi. Pool sets carry a marker in evSpread bits 6-7, which
    CreateMonWithEVSpreadNatureOTID (hooked) and the Factory's party rebuild (hooked) turn into IVs 31, EVs 255 per
    flagged stat and the set's own ability slot. Retail sets keep the retail IVs, 510/count EVs and ability rule."""
    rng = random.Random(FH_SEED + "|emerald")
    # 1. item table: retail entries first (same indexes), pool items after
    hi_a = elf.a("gBattleFrontierHeldItems")
    hi_n = elf.size["gBattleFrontierHeldItems"] // 2
    retail_items = list(struct.unpack_from("<%dH" % hi_n, clean, hi_a - GBA))
    items = sorted({(m.get("item") or {}).get("id", 0) or 0 for m in pool} - {0})
    if live:     # lane Z3: LIVE has no pool sets; the item table holds every item the generator can give
        items = sorted(set(lgt_items("emerald")) - set(struct.unpack_from("<%dH" % (elf.size["gBattleFrontierHeldItems"] // 2), clean,
                                                                            elf.a("gBattleFrontierHeldItems") - GBA)))
    if hi_n + len(items) > 256:
        raise Q7Error("Emerald: %d retail + %d pool items do not fit a u8 index" % (hi_n, len(items)))
    tab = retail_items + items
    if retail_items[0] != 0:
        raise Q7Error("Emerald: gBattleFrontierHeldItems[0] is not ITEM_NONE")
    idx = {it: hi_n + i for i, it in enumerate(items)}
    blk.c_defs["FH_NITEMS"] = "%du" % len(tab)
    blk.asm += asm_bytes("fh_items", struct.pack("<%dH" % len(tab), *tab), 2)
    hi_refs = em_words(clean, hi_a)
    if not hi_refs:
        raise Q7Error("Emerald: no reference to gBattleFrontierHeldItems")
    for o in hi_refs:
        blk.ptr_sites.append({"off": o, "label": "fh_items", "what": "literal &gBattleFrontierHeldItems -> fh_items (retail entries + pool items)"})
    # 2. pool set table, same count as the retail table (set ids stay valid)
    fm_a = elf.a("gBattleFrontierMons")
    fm_n = elf.size["gBattleFrontierMons"] // 16
    out = b""
    slots = 0
    for i in range(0 if live else fm_n):
        m = pool[i % len(pool)]
        mv = [x["id"] for x in m["moves"]] + [0] * (4 - len(m["moves"]))
        it = (m.get("item") or {}).get("id", 0) or 0
        slot = min(int(m["ability_natural"]["slot"]), 1)
        slots += slot
        out += struct.pack("<H4HBBB3x", m["species"]["id"], *mv, idx.get(it, 0),
                           0x3F | EM_POOL_MARK | (EM_POOL_SLOT if slot else 0), m["nature"]["id"])
    fm_refs = em_words(clean, fm_a)
    if not 5 <= len(fm_refs) <= 10:
        raise Q7Error("Emerald: %d references to gBattleFrontierMons (source has 10 assignments)" % len(fm_refs))
    if not live:
        blk.asm += asm_bytes("fh_mons", out, 2)
        for o in fm_refs:
            blk.ptr_sites.append({"off": o, "label": "fh_mons", "what": "literal &gBattleFrontierMons -> fh_mons (pool sets)"})

    blk.c_defs.update({"A_gBattleFrontierMons": "0x%08Xu" % fm_a,
                       "A_gFacilityTrainerMons": "0x%08Xu" % elf.a("gFacilityTrainerMons"),
                       "A_gSaveBlock2Ptr": "0x%08Xu" % elf.a("gSaveBlock2Ptr"),
                       "A_gPlayerParty": "0x%08Xu" % elf.a("gPlayerParty"),
                       "VAR_FRONTIER_BATTLE_MODE": "0x40CE", "RENTAL_OFS": "0x%Xu" % em_frontier_offsets()["rentalMons"], "RENTAL_SIZE": "12",
                       "POOL_MARK": "0x%02X" % EM_POOL_MARK, "POOL_SLOT": "0x%02X" % EM_POOL_SLOT})
    blk.hooks = [hook_site(elf, clean, "SetFacilityPtrsGetLevel", "wrap"),
                 hook_site(elf, clean, "CreateMonWithEVSpreadNatureOTID", "wrap16"),
                 hook_site(elf, clean, "SetPlayerAndOpponentParties", "wrap"),
                 hook_site(elf, clean, "CalcDomeMonStats", "wrap16")]
    blk.hook_targets = {"SetFacilityPtrsGetLevel": "fh_SetFacilityPtrsGetLevel",
                        "CreateMonWithEVSpreadNatureOTID": "fh_CreateMonWithEVSpreadNatureOTID",
                        "SetPlayerAndOpponentParties": "fh_SetPlayerAndOpponentParties",
                        "CalcDomeMonStats": "fh_CalcDomeMonStats"}    # lane R8a: Dome preview uses the pool spread
    blk.c_defs.update({"A_ModifyStatByNature": "0x%08Xu" % elf.a("ModifyStatByNature"),
                       "A___divsi3": "0x%08Xu" % elf.a("__divsi3"),
                       "A_gSpeciesInfo": "0x%08Xu" % elf.a("gSpeciesInfo"),
                       "SPECIES_INFO_SIZE": "28u"})
    single = [k for k, m in enumerate(pool) if em_single_ability(clean, elf, m["species"]["id"])]
    if len(single) < 20:
        raise Q7Error("Emerald: only %d single-ability pool sets" % len(single))
    # 3. Frontier Brains, in place (solo only): single-ability species so the stated ability always holds
    fb_a = elf.a("sFrontierBrainsMons")
    fb_n = elf.size["sFrontierBrainsMons"] // 20
    out = b""
    for k in range(fb_n):
        m = pool[single[rng.randrange(len(single))]]
        mv = [x["id"] for x in m["moves"]] + [0] * (4 - len(m["moves"]))
        out += struct.pack("<HHBB6B4H", m["species"]["id"], (m.get("item") or {}).get("id", 0) or 0, 31, m["nature"]["id"],
                           *[m["evs"][e] for e in EV_KEYS], *mv)
    if not live:     # lane Z3: LIVE generates every Brain's sets (W2: Anabel, Spenser, Greta, Lucy, Brandon; Z3: Tucker, Noland)
        blk.data_sites.append({"off": fb_a - GBA, "post": out, "what": "sFrontierBrainsMons: %d Brain sets from the pool (single-ability species)" % fb_n})
    # 4. Pike wild sets (species, levelDelta, pad, moves[4]); the game rolls the ability, so single-ability species only
    #    (LIVE: the wild Pokemon are generated at battle start instead; the retail tables stay, see below)
    for name in () if live else ("sLvl50_Mons1", "sLvl50_Mons2", "sLvl50_Mons3", "sLvlOpen_Mons1", "sLvlOpen_Mons2", "sLvlOpen_Mons3"):
        a = elf.a(name) - GBA
        n = elf.size[name] // 12
        o2 = bytearray(clean[a:a + 12 * n])
        for k in range(n):
            m = pool[single[rng.randrange(len(single))]]
            mv = [x["id"] for x in m["moves"]] + [0] * (4 - len(m["moves"]))
            struct.pack_into("<H", o2, 12 * k, m["species"]["id"])
            struct.pack_into("<4H", o2, 12 * k + 4, *mv)
        blk.data_sites.append({"off": a, "post": bytes(o2), "what": "%s: Pike wild sets from the pool (single-ability species)" % name})
    # 5. Pyramid wild sets (species, lvl, abilityNum, moves[4]): the set's own ability slot
    for ptrs in () if live else ("sLevel50WildMonPointers", "sOpenLevelWildMonPointers"):
        pa = elf.a(ptrs) - GBA
        npt = elf.size[ptrs] // 4
        tabs = [struct.unpack_from("<I", clean, pa + 4 * k)[0] - GBA for k in range(npt)]
        srt = sorted(set(tabs))
        for k, a in enumerate(srt):
            nxt = srt[k + 1] if k + 1 < len(srt) else None
            end = nxt if nxt is not None else pa
            n = (end - a) // 12
            if n <= 0 or n > 16:
                raise Q7Error("Pyramid table size %d at 0x%X" % (n, a))
            o2 = bytearray(clean[a:a + 12 * n])
            for j in range(n):
                m = pool[rng.randrange(len(pool))]
                mv = [x["id"] for x in m["moves"]] + [0] * (4 - len(m["moves"]))
                struct.pack_into("<H", o2, 12 * j, m["species"]["id"])
                o2[12 * j + 3] = min(int(m["ability_natural"]["slot"]), 1)
                struct.pack_into("<4H", o2, 12 * j + 4, *mv)
            blk.data_sites.append({"off": a, "post": bytes(o2), "what": "%s table %d: Pyramid wild sets from the pool" % (ptrs, k)})
    blk.info = {"model": "pool table fh_mons (%d sets, set i = pool[i mod 300]) and item table fh_items (%d retail + %d pool items) "
                "in the block region; %d literal references to gBattleFrontierMons and %d to gBattleFrontierHeldItems point at "
                "them; retail tables unchanged" % (fm_n, hi_n, len(items), len(fm_refs), len(hi_refs)),
                "multi": "SetFacilityPtrsGetLevel (wrapped): VAR_FRONTIER_BATTLE_MODE multis (2) and link multis (3) get the "
                         "retail gBattleFrontierMons back, so Tower multis (opponents and the NPC partner) keep retail sets, "
                         "IVs, EVs and abilities",
                "pool_sets": "evSpread bit 7 marks a pool set, bit 6 its ability slot (%d of %d sets use slot 1); "
                             "CreateMonWithEVSpreadNatureOTID (wrapped) gives such sets IVs 31, EVs 255 per flagged stat and the "
                             "stated ability slot; SetPlayerAndOpponentParties (wrapped, the Factory's rebuild from saved "
                             "rentals) does the same for rentals of pool sets" % (slots, fm_n),
                "brains_pike": "Frontier Brain and Pike wild sets use only single-ability species from the pool, so the "
                               "game's own ability roll always gives the stated ability; Pyramid sets carry the slot",
                "retail_kept": "fixed-IV helpers and the 510/count EV split are retail again (round 7 changed them for every mode)",
                "facilities": ["Battle Tower (singles, doubles)", "Battle Dome", "Battle Palace", "Battle Arena",
                               "Battle Factory (rentals of both sides)", "Battle Pike (trainers and wild rooms)",
                               "Battle Pyramid (trainers and wild floors)"],
                "not_covered": "Battle Dome's tourney-preview stat estimate (battle_dome.c, display only) still computes "
                               "510/count EVs for pool sets",
                "pool_items": len(items)}
    if live:
        def ret_after_last_bl(fn, callee):
            bls = [i for i in elf.funcs[fn]["ins"] if i["m"] == "bl" and ("<%s>" % callee) in i["o"]]
            if not bls:
                raise Q7Error("Emerald: no bl %s in %s" % (callee, fn))
            return bls[-1]["a"] + 4
        rp, ry = ret_after_last_bl("TryGenerateBattlePikeWildMon", "CalculateMonStats"), ret_after_last_bl("GenerateBattlePyramidWildMon", "CalculateMonStats")
        blk.c_defs.update({"RET_PIKE_WILD": "0x%08Xu" % rp, "RET_PYRAMID_WILD": "0x%08Xu" % ry, "FRONTIER_TRAINERS_COUNT": "300u",
                           "A_GetLevelFromMonExp": "0x%08Xu" % elf.a("GetLevelFromMonExp")})
        blk.hooks += [hook_site(elf, clean, "FillTrainerParty", "wrap"), hook_site(elf, clean, "CreateFrontierBrainPokemon", "wrap"),
                      hook_site(elf, clean, "CalculateMonStats", "wrap")]
        blk.hook_targets.update({"FillTrainerParty": "fh_FillTrainerParty", "CreateFrontierBrainPokemon": "fh_CreateFrontierBrainPokemon",
                                 "CalculateMonStats": "fh_CalculateMonStats"})
        z3_live(blk, elf, clean, fm_refs)
        blk.info["live_model"] = ("LIVE: generated in the game (facility single-set mode, item clause). At battle start "
                                  "(exclusions = the party so far): every regular Frontier trainer built by FillTrainerParty (Battle "
                                  "Tower singles/doubles, Palace, Arena, Pike and Pyramid trainers), the Frontier Brains built by "
                                  "CreateFrontierBrainPokemon, and the Pike and Pyramid wild Pokemon (CalculateMonStats called from "
                                  "0x%08X / 0x%08X). Lane Z3: the Battle Dome and Battle Factory sets are generated when the facility "
                                  "picks them (the Dome's tourney draw through GetRandomFrontierMonFromSet, Tucker through "
                                  "GetFrontierBrainMon*; every Factory GetFactoryMonId pick: rentals, opponents, Noland) into a RAM "
                                  "cache at 0x%08X (160 sets) keyed by the set id the game saves; every literal &gBattleFrontierMons "
                                  "in the Dome/Factory functions points at the cache. Each set = f(challenge seed, id); the seeds are "
                                  "kept in spare saved frontier bytes, so the cache is rebuilt from the save after a reset. No pool "
                                  "set table in LIVE." % (rp - 4, ry - 4, Z3_LC_BASE + 48))
        blk.info["facilities_live"] = ["Battle Tower (singles, doubles)", "Battle Palace", "Battle Arena", "Battle Pike (trainers, wild rooms, Lucy)",
                                       "Battle Pyramid (trainers, wild floors, Brandon)", "Frontier Brains Anabel, Spenser, Greta",
                                       "Battle Dome (tourney entrants and Tucker; lane Z3)",
                                       "Battle Factory (rentals of both sides, opponents, Noland; lane Z3)"]
        blk.info["facilities_pool"] = []


# ------------------------------------------------------------------------------ assemble a block into sites
def finish(g, G, fam, blk, build_dir, clean, bases):
    base, blob, syms = compile_block(g, G, fam, blk, build_dir)
    sites = []
    region_off = base - GBA
    sites.append({"off": region_off, "pre": b"\xff" * len(blob), "post": blob, "what": "%s region (marker, code, data)" % blk.name})
    for h in blk.hooks:
        tgt = syms.get(blk.hook_targets[h["name"]])
        if tgt is None:
            raise Q7Error("hook target %s not linked" % blk.hook_targets[h["name"]])
        post = hook_bytes(h["addr"], tgt, h["len"], h["kind"])
        off = h["addr"] - GBA
        sites.append({"off": off, "pre": clean[off:off + len(post)], "post": post, "what": "%s entry -> %s" % (h["name"], blk.hook_targets[h["name"]]),
                      "func": h["name"]})
    for s in blk.script_sites:
        post = b"\x05" + struct.pack("<I", syms[s["label"]]) + b"\x00" * (s["len"] - 5)
        sites.append({"off": s["off"], "pre": s["pre"], "post": post, "what": s["what"], "func": "script"})
    for s in blk.data_sites:
        sites.append({"off": s["off"], "pre": clean[s["off"]:s["off"] + len(s["post"])], "post": s["post"], "what": s["what"],
                      "func": "code" if s.get("code") else "data"})
    for s in blk.ptr_sites:
        sites.append({"off": s["off"], "pre": clean[s["off"]:s["off"] + 4], "post": struct.pack("<I", syms[s["label"]]),
                      "what": s["what"], "func": "code"})
    # callnative targets must be Thumb (bit 0 set) - checked on the linked blob
    for lab in ("rm_begin", "rm_won", "rm_clear"):
        if lab in syms:
            w = struct.pack("<I", syms[lab] | 1)
            if w not in blob:
                raise Q7Error("callnative %s not stored with the Thumb bit" % lab)
    # pre-images: code/script sites must be retail in every base (data sites may be overwritten)
    for s in sites:
        for bk, b in bases.items():
            cur = b[s["off"]:s["off"] + len(s["post"])]
            if s.get("func") in ("script", "code") or s["what"].endswith("entry -> " + blk.hook_targets.get(s.get("func", ""), "?")):
                if cur != s["pre"]:
                    raise Q7Error("%s %s: %s differs in base %s at 0x%X" % (g, blk.name, s["what"], bk, s["off"]))
            if s["what"].startswith(blk.name + " region") and set(cur) != {0xFF}:
                raise Q7Error("%s: region not free in %s" % (g, bk))
            if s.get("func") == "data" and cur != s["pre"]:
                s.setdefault("base_changed", []).append(bk)
    return {"base": base, "size": len(blob), "sha1": sha1(blob), "syms": {k: "0x%08X" % v for k, v in syms.items()
                                                                          if not k.startswith(("_call_via", "rm_s"))},
            "sites": sites}


def apply_sites(rom, sites):
    out = bytearray(rom)
    for s in sites:
        out[s["off"]:s["off"] + len(s["post"])] = s["post"]
    return bytes(out)


def ranges(sites):
    return [(s["off"], s["off"] + len(s["post"])) for s in sites]


# ------------------------------------------------------------------------------ main per game
# ------------------------------------------------------------------------------ lane R8a: numbers wider than their field
R8A_HELPER_OFS = 0x1F00      # inside the LEVEL255 cave (the extended table ends at +0x1804; REMATCH starts at +0x2000)
R8A_HELPER = r"""
	.syntax unified
	.thumb
	.text
	.global r8a_width
	.thumb_func
r8a_width:                  @ r3 = n << 24, r6 = value (s32); returns r0 = 10^(max(n, digits(value)) - 1)
	push {r1, r2}
	lsrs r3, r3, #24
	adr r2, r8a_pow10
1:	cmp r3, #10
	bhs 2f
	lsls r1, r3, #2
	ldr r1, [r2, r1]
	cmp r6, r1
	blt 2f
	adds r3, r3, #1
	b 1b
2:	subs r3, r3, #1
	lsls r3, r3, #2
	ldr r0, [r2, r3]
	pop {r1, r2}
	bx lr
	.align 2
r8a_pow10:
	.word 1, 10, 100, 1000, 10000, 100000, 1000000, 10000000, 100000000, 1000000000
"""


def r8a_digit_sites(g, G, clean, elf, build_dir):
    """LEVEL255 (lane R8a): ConvertIntToDecimalStringN grows the field when the value has more digits than asked
    (retail printed '?' for a first digit above 9: stats of 1000+, experience of 10,000,000+). The game's own
    _call_via_r0 (libgcc, within BL range) calls a helper in the LEVEL255 cave."""
    F = elf.a("ConvertIntToDecimalStringN")
    cv = elf.a("_call_via_r0")
    o = F - GBA
    want = [0x061B, None, 0x0D9B, 0x3B04, 0x181B, 0x6818]
    got = list(struct.unpack_from("<6H", clean, o + 0x0A))
    if any(w is not None and w != x for w, x in zip(want, got)) or (got[1] & 0xFF00) != 0x4800:
        raise Q7Error("%s ConvertIntToDecimalStringN: code shape %s" % (g, " ".join("%04x" % x for x in got)))
    lit = ((F + 0x0C + 4) & ~3) + (got[1] & 0xFF) * 4
    old_lit = clean[lit - GBA:lit - GBA + 4]
    d = os.path.join(build_dir, g, "R8A")
    os.makedirs(d, exist_ok=True)
    base = GBA + G["cave"] + R8A_HELPER_OFS
    open(os.path.join(d, "width.s"), "w").write(R8A_HELPER)
    run(["arm-none-eabi-as", "-mthumb", "-mcpu=arm7tdmi", os.path.join(d, "width.s"), "-o", os.path.join(d, "width.o")])
    run(["arm-none-eabi-ld", "-Ttext=0x%08X" % base, "-e", "0", "-o", os.path.join(d, "width.elf"), os.path.join(d, "width.o")])
    run(["arm-none-eabi-objcopy", "-O", "binary", "-j", ".text", os.path.join(d, "width.elf"), os.path.join(d, "width.bin")])
    blob = open(os.path.join(d, "width.bin"), "rb").read()
    if len(blob) > 0x100 or set(clean[G["cave"] + R8A_HELPER_OFS:G["cave"] + R8A_HELPER_OFS + len(blob)]) != {0xFF}:
        raise Q7Error("%s: R8a helper slot not free" % g)
    at = F + 0x0E
    off = cv - (at + 4)
    if not -0x400000 <= off < 0x400000:
        raise Q7Error("%s: _call_via_r0 out of BL range" % g)
    off >>= 1
    bl = struct.pack("<HH", 0xF000 | ((off >> 11) & 0x7FF), 0xF800 | (off & 0x7FF))
    return [
        {"off": G["cave"] + R8A_HELPER_OFS, "pre": b"\xff" * len(blob), "post": blob, "func": "r8a_width",
         "what": "R8a: field-width helper (cave+0x1F00)", "r8a": True},
        {"off": at - GBA, "pre": clean[at - GBA:at - GBA + 8], "post": bl + b"\xc0\x46\xc0\x46", "func": "ConvertIntToDecimalStringN",
         "what": "R8a: ConvertIntToDecimalStringN takes its largest power of ten from r8a_width (bl _call_via_r0)", "r8a": True},
        {"off": lit - GBA, "pre": old_lit, "post": struct.pack("<I", base | 1), "func": "ConvertIntToDecimalStringN",
         "what": "R8a: ConvertIntToDecimalStringN literal sPowersOfTen -> r8a_width", "r8a": True},
    ]


def game_sites(g, build_dir, modes=None):
    modes = dict(DEFAULT_MODES, **(modes or {}))
    G = caps.GAMES[g]
    fam = G["family"]
    clean = caps.rd(G["clean"])
    if sha1(clean) != G["cleanSha1"]:
        raise Q7Error("%s clean SHA-1" % g)
    bases = {k: caps.rd(p) for k, p in G["bases"].items()}
    elf = Elf(G["elf"], build_dir, g)
    # round 6 sites (same code path as caps.run)
    funcs = caps.disasm(G["elf"], os.path.join(build_dir, g + ".caps.dis"))
    csyms = caps.symbols(G["elf"])
    table, rows = caps.build_table(clean, csyms["gExperienceTables"], fam)
    lv, left = caps.level255_sites(G, clean, funcs, csyms, GBA + G["cave"])
    lv.list.append({"off": G["cave"], "pre": b"\xff" * len(table), "post": table, "func": "gExperienceTables (extended)",
                    "what": "extended experience table"})
    lv.list += r8a_digit_sites(g, G, clean, elf, build_dir)
    ev, ribbon = caps.evtotal_sites(G, clean, funcs)
    out = {"LEVEL255": {"sites": lv.list}, "EVTOTAL": {"sites": ev.list}}
    reb = json.load(open(os.path.join(REMATCH_DIR, JSON_NAME[g] + ".json")))
    fac = json.load(open(os.path.join(REMATCH_DIR, JSON_NAME[g] + ".facility.json")))
    blocks = {"REMATCH": build_rematch(g, G, fam, elf, clean, reb, modes["REMATCH"] == "LIVE"),
              "FACILITY255": build_f255(g, G, fam, elf, clean),
              "FACILITYHACKMONS": build_fh(g, G, fam, elf, clean, fac, modes["FACILITYHACKMONS"] == "LIVE")}
    for name, blk in blocks.items():
        r = finish(g, G, fam, blk, build_dir, clean, bases)
        r["info"] = blk.info
        out[name] = r
    # disjointness: no byte written by two blocks, and none by a block and the post-game IPS
    allr = []
    for name in BLOCK_ORDER:
        for a, b in ranges(out[name]["sites"]):
            allr.append((a, b, name))
    allr.sort()
    for (a1, b1, n1), (a2, b2, n2) in zip(allr, allr[1:]):
        if a2 < b1:
            raise Q7Error("%s: %s and %s share bytes at 0x%X" % (g, n1, n2, a2))
    pg = {}
    for bk, (ips, prom) in G["postgame"].items():
        pr = caps.ips_ranges(ips)
        clash = sorted({n for a, b, n in allr for c, d in pr if a < d and c < b and n in NEW_BLOCKS})
        pg[bk] = {"ips": ips, "overlap_new_blocks": clash}
    return G, fam, clean, bases, out, pg, {"source": reb["schema"], "rematch_json": reb.get("seed"), "facility_seed": fac.get("seed")}


def other_caves(fam):
    """The code caves the other default layers own in this game (catch-every: exclusives.py CAVE/CAVE_MAX; event
    islands: events.py CAVE, 0x1000 long), read from those builders' sources. The blocks must not write over them:
    in the 2026-12-08 Emerald default the LEVEL255 table did, and the game gave no Pokemon."""
    import ast
    root = os.path.normpath(os.path.join(HERE, "..", ".."))
    found = []
    for rel, size_name, size in (("exclusives/exclusives.py", "CAVE_MAX", 0x400), ("events/events.py", None, 0x1000)):
        p = os.path.join(root, rel)
        if not os.path.exists(p):
            print("other_caves: %s not found, cave check skipped for it" % p, file=sys.stderr)
            continue
        txt = open(p).read()
        m = re.search(r"^CAVE = (\{[^\n]*\})", txt, re.M)
        if not m:
            raise Q7Error("other_caves: no CAVE table in %s" % rel)
        if size_name:
            mm = re.search(r"^%s = (0x[0-9A-Fa-f]+|\d+)" % size_name, txt, re.M)
            size = int(mm.group(1), 0) if mm else size
        caves = ast.literal_eval(m.group(1))
        if fam in caves:
            found.append((caves[fam] - GBA, caves[fam] - GBA + size, rel))
    return found


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("games", nargs="+")
    ap.add_argument("--blocks", default=" ".join(BLOCK_ORDER))
    ap.add_argument("--out", required=True)
    ap.add_argument("--build", required=True)
    ap.add_argument("--report", default=None, help="write per-game site/ROM report JSON here")
    ap.add_argument("--rematch-mode", default=DEFAULT_MODES["REMATCH"], choices=["LIVE", "POOL"])
    ap.add_argument("--fh-mode", default=DEFAULT_MODES["FACILITYHACKMONS"], choices=["LIVE", "POOL"])
    a = ap.parse_args(argv)
    modes = {"REMATCH": a.rematch_mode, "FACILITYHACKMONS": a.fh_mode}
    blocks = [b for b in a.blocks.replace(",", " ").split() if b]
    for b in blocks:
        if b not in BLOCK_ORDER:
            print("unknown block %s" % b, file=sys.stderr)
            return 2
    rc = 0
    for g in a.games:
        try:
            G, fam, clean, bases, out, pg, src = game_sites(g, a.build, modes)
            chosen = [s for b in BLOCK_ORDER if b in blocks for s in out[b]["sites"]]
            for lo, hi, who in other_caves(fam):
                for s in chosen:
                    if s["off"] < hi and lo < s["off"] + len(s["post"]):
                        raise Q7Error("%s: %s (0x%06X, %d bytes) overlaps the %s cave 0x%06X-0x%06X" % (
                            g, s.get("what", s.get("func")), s["off"], len(s["post"]), who, lo, hi))
            res = {}
            for bk, base in bases.items():
                rom = apply_sites(base, chosen)
                if not caps.hdr_ok(rom):
                    raise Q7Error("header")
                tag = os.path.basename(G["bases"][bk])[:-4]
                od = os.path.join(a.out, g)
                os.makedirs(od, exist_ok=True)
                if chosen:
                    p = os.path.join(od, tag + "+q7.gba")
                    caps.wr(p, rom)
                    caps.wr(p[:-4] + ".from-newest.ips", romio.ips_make(base, rom))
                res[bk] = {"base": G["bases"][bk], "baseSha1": sha1(base), "resultSha1": sha1(rom), "identity": rom == base}
            rep = {"game": g, "blocks": blocks, "modes": modes, "results": res, "postgame": pg, "source": src,
                   "blocks_detail": {b: {"sites": [{"off": "0x%06X" % s["off"], "len": len(s["post"]), "what": s.get("what", s.get("func")),
                                                    "pre": s["pre"].hex() if len(s["pre"]) <= 24 else "len %d sha1 %s" % (len(s["pre"]), sha1(s["pre"])),
                                                    "post": s["post"].hex() if len(s["post"]) <= 24 else "len %d sha1 %s" % (len(s["post"]), sha1(s["post"])),
                                                    "base_changed_by_unnerf": s.get("base_changed", [])}
                                                   for s in out[b]["sites"]],
                                         **{k: v for k, v in out[b].items() if k not in ("sites",)}} for b in BLOCK_ORDER}}
            caps.wr(os.path.join(a.out, g, "q7-report.json"), (json.dumps(rep, indent=1, default=str) + "\n").encode())
            print("%s %s OK %s" % (g, "+".join(blocks) or "none", {k: v["resultSha1"][:8] for k, v in res.items()}))
        except (Q7Error, caps.CapsError) as e:
            print("%s REFUSED: %s" % (g, e), file=sys.stderr)
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
