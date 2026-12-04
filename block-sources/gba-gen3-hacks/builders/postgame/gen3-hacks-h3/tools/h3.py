#!/usr/bin/env python3
"""UNTESTED DRAFT (2026-12-02, lane H3). REMATCH, FACILITY255 and FACILITYHACKMONS for Emerald-based Gen 3 hacks.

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
BLOCK_ORDER = ["REMATCH", "FACILITY255", "FACILITYHACKMONS"]
MARKER = {"REMATCH": b"IS2L-H3-REMATCH\0", "FACILITY255": b"IS2L-H3-FAC255\0\0", "FACILITYHACKMONS": b"IS2L-H3-FACHACK\0"}
REGION_SIZE = {"REMATCH": 0x8000, "FACILITY255": 0x1000, "FACILITYHACKMONS": 0x9000}


def region_size(hk, b):
    """legacy FacilityMon pools need 0x4000; expansion TrainerMon pools 0x9000"""
    if b == "FACILITYHACKMONS" and hk.plan["eng"] == "legacy":
        return 0x4000
    return REGION_SIZE[b]
REMATCH_LADDER = [100, 100, 150, 200, 250, 255]
REMATCH_AFTER = 255
REMATCH_TEAMS = 8
REMATCH_TEXT = "Up for a rematch against\nmy hacked team?"
FH_SEED = "is2l-unc-h3"
EV_KEYS = ("hp", "atk", "def", "spe", "spa", "spd")

# per hack: what this lane builds, the engine group, MON_DATA shift against the reference enum (read from the hack's
# own TryIncrementMonLevel / GetMonData call sites: species, level and experience ids), and what is left out and why
PLAN = {
    "inclement": {"blocks": ["REMATCH", "FACILITY255", "FACILITYHACKMONS"], "eng": "legacy", "md": 0},
    "lazarus": {"blocks": ["REMATCH", "FACILITY255", "FACILITYHACKMONS"], "eng": "e19", "md": 0},
    "seaglass": {"blocks": ["REMATCH", "FACILITY255", "FACILITYHACKMONS"], "eng": "e19", "md": 0},
    "scorched-silver": {"blocks": ["FACILITY255", "FACILITYHACKMONS"], "eng": "legacy", "md": 0},
    "tre-johto": {"blocks": ["FACILITY255", "FACILITYHACKMONS"], "eng": "legacy", "md": 0},
    "super-mariomon": {"blocks": ["FACILITY255"], "eng": "legacy", "md": 2},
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
    need = 8 if A % 4 == 0 else 10
    tramp, n = [], 0
    for ins in disasm_thumb(rom, A):
        if n >= need:
            break
        m, o = ins["m"], ins["o"]
        if kind == "wrap":
            if m in ("bl", "blx", "bx") or re.match(r"^b(eq|ne|cs|cc|mi|pl|vs|vc|hi|ls|ge|lt|gt|le|al|\.n|\.w)?$", m) or "pc" in o.split(",")[0]:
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


def hook_bytes(addr, target):
    if addr % 4 == 0:
        return struct.pack("<HHI", 0x4B00, 0x4718, target | 1)
    return struct.pack("<HHHI", 0x4B01, 0x4718, 0x46C0, target | 1)


def asm_bytes(label, data, align=2):
    out = ["\t.align %d" % align, "\t.global %s" % label, "%s:" % label]
    for i in range(0, len(data), 16):
        out.append("\t.byte " + ", ".join("0x%02X" % b for b in data[i:i + 16]))
    return out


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
    def free_vars(self):
        """three consecutive saved vars the reference names VAR_UNUSED_*, with the fewest uses in the hack: script
        commands that name a var (setvar, addvar, subvar, copyvar, setorcopyvar, compare) and aligned code literals"""
        un = sorted(v for k, v in self.hd.c["vars"].items() if k.startswith("VAR_UNUSED_") and 0x4000 <= v < 0x4100)
        best = None
        for v in un:
            if v + 1 in un and v + 2 in un:
                hits = 0
                for x in (v, v + 1, v + 2):
                    b = struct.pack("<H", x)
                    hits += sum(1 for m in re.finditer(re.escape(b), self.rom)
                                if m.start() >= 1 and self.rom[m.start() - 1] in (0x16, 0x17, 0x18, 0x19, 0x1A, 0x21, 0x22))
                    hits += len(self.word_refs(x))
                if best is None or hits < best[0]:
                    best = (hits, v)
        if best is None:
            raise H3Error("no three consecutive VAR_UNUSED_ vars in the reference")
        self.var_hits = best[0]
        return best[1]

    def rematch(self):
        js = json.load(open(os.path.join(self.gen_dir, self.key + ".rematch.json")))
        if js.get("error"):
            raise H3Error("REMATCH roster: %s" % js["error"])
        leaders = js["leaders"]
        blk = Block("REMATCH")
        blk.defs.update(self.common())
        rmv = self.free_vars()
        nids = max(len(L["trainer_ids"]) for L in leaders)
        blk.defs.update({"RM_LEADERS": len(leaders), "RM_TEAMS": REMATCH_TEAMS, "RM_VAR0": "0x%04X" % rmv,
                         "RM_IDS": nids, "A_gSpecialVar_0x8004": "0x%08Xu" % self.need("gSpecialVar_0x8004", func=False)})
        if len(leaders) > 15:
            raise H3Error("too many leaders")
        cnp = self.A.func("CreateNPCTrainerParty", allow_weak=True)
        if not cnp:
            raise H3Error("CreateNPCTrainerParty not found")
        self.addr["CreateNPCTrainerParty"] = (cnp, self.A.how.get("CreateNPCTrainerParty"))
        blk.hooks = [hook_site(self.rom, "CreateNPCTrainerParty", cnp, "wrap")]
        blk.targets = {"CreateNPCTrainerParty": "rm_CreateNPCTrainerParty"}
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
            bagfull = int(L["bagfull_script"], 16) if L.get("bagfull_script") else None
            sites = []
            for s in L["sites"]:
                off, typ, tid = int(s["off"], 16), s["type"], s["tid"]
                n = {0: 2, 1: 3, 2: 3, 3: 1, 4: 3, 6: 4, 8: 4}[typ]
                ln = 6 + 4 * n
                ptrs = struct.unpack_from("<%dI" % n, self.rom, off + 6)
                defeat = ptrs[0] if typ == 3 else ptrs[1]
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
                        missing.append("%s: no talk-script start (lock, faceplayer) within 0x800 bytes before its "
                                       "no-intro battle at 0x%06X" % (L["key"], off))
                        continue
                    sites.append({"off": best[0], "len": best[1], "tid": tid, "defeat": defeat, "cont": "orig",
                                  "where": "talk start"})
                elif L["role"] == "gym":
                    sites.append({"off": off, "len": ln, "tid": tid, "defeat": defeat, "cont": "orig",
                                  "where": "trainerbattle type %d" % typ})
                else:
                    if typ != 3:
                        continue
                    sites.append({"off": off, "len": ln, "tid": tid, "defeat": defeat, "cont": "after",
                                  "where": "trainerbattle_no_intro"})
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
        blk.asm += asm_bytes("rm_teams", teams, 2)
        blk.asm += asm_bytes("rm_ids", struct.pack("<%dH" % len(ids), *ids), 1)
        blk.asm += asm_bytes("rm_ladder", struct.pack("<%dH" % len(ladder), *ladder), 1)
        blk.asm += asm_bytes("rm_slot", bytes(slots), 0)
        blk.asm += asm_bytes("rm_text_q", g3text.enc(REMATCH_TEXT), 0)
        blk.asm += scripts
        blk.info = {"leaders": rows, "vars": ["0x%04X" % (rmv + k) for k in range(3)],
                    "vars_check": "reference VAR_UNUSED_*; %d byte-pattern hits in the hack (data noise included)" % self.var_hits, "ladder": REMATCH_LADDER,
                    "after": REMATCH_AFTER, "teams_per_leader": REMATCH_TEAMS, "game_clear_flag": "0x%X" % game_clear,
                    "level_cap": "run time: CreateMon at 255 read back (the hack's own maximum)",
                    "leaders_without_site": missing,
                    "ai": "the trainer's own AI flags (the hack's AI); not raised by this block"}
        return blk

    # ------------------------------------------------ FACILITY255
    def f255(self):
        blk = Block("FACILITY255")
        blk.defs.update(self.common())
        g = self.need("GetFrontierEnemyMonLevel")
        blk.hooks = [hook_site(self.rom, "GetFrontierEnemyMonLevel", g, "wrap")]
        blk.targets = {"GetFrontierEnemyMonLevel": "f255_GetFrontierEnemyMonLevel"}
        wild = []
        for n in ("GenerateBattlePyramidWildMon", "TryGenerateBattlePikeWildMon"):
            a = self.opt(n)
            if a:
                blk.defs["A_" + n] = "0x%08Xu" % a
                blk.hooks.append(hook_site(self.rom, n, a, "wrap"))
                blk.targets[n] = "f255_" + n
                wild.append(n)
        blk.info = {"facilities": "every Battle Frontier facility in singles/doubles (VAR_FRONTIER_BATTLE_MODE 0/1): "
                                  "GetFrontierEnemyMonLevel returns the hack's maximum level when it is above 100",
                    "wild_relevel": wild, "multi": "multis and link multis keep the hack's rule",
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
        if self.plan["eng"] == "legacy":
            self.fh_legacy(blk, pool, fm_a)
        else:
            self.fh_e19(blk, pool, fm_a)
        return blk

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
        blk.hooks.append(hook_site(self.rom, "CreateMonWithEVSpreadNatureOTID", cm, "wrap"))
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
        """expansion 1.9 TrainerMon (32 bytes): ev pointer, packed IVs, ability id, held item and nature are fields, so the
        pool table needs no other hook: the hack's CreateFacilityMon reads them."""
        blk.defs["ENG_E19"] = "1"
        fm_n = (self.hd.rs["gBattleFrontierMons"].get("size") or 28224) // 32
        tmpl = self.rom[fm_a - GBA:fm_a - GBA + 32]
        blk.asm += asm_bytes("fh_ev255", bytes([255] * 6) + b"\0\0", 2)
        lines = ["\t.align 2", "\t.global fh_mons", "fh_mons:"]
        ab_ids = {}
        for i in range(fm_n):
            m = pool[i % len(pool)]
            mv = [x["id"] for x in m["moves"]] + [0] * (4 - len(m["moves"]))
            it = (m.get("item") or {}).get("id") or 0
            ab = (m.get("ability_natural") or {}).get("id") or 0
            ab_ids[ab] = 1
            b = bytearray(tmpl)
            struct.pack_into("<I", b, 0, 0)                     # nickname
            struct.pack_into("<I", b, 8, 0x3FFFFFFF)            # IVs 31 x 6 (packed)
            struct.pack_into("<4HHHH", b, 12, *mv, m["species"]["id"], it, ab)
            b[28] = 255 if "Frustration" not in [x["name"] for x in m["moves"]] else 0   # friendship
            b[29] = (b[29] & ~0x1F) | (m["nature"]["id"] & 0x1F)                          # nature:5
            lines.append("\t.4byte 0; .4byte fh_ev255; .byte " + ", ".join("0x%02X" % x for x in b[8:32]))
        blk.asm += lines
        blk.info = {"model": "expansion TrainerMon: own table fh_mons (%d sets, set i = pool[i mod %d]): ev -> 255 x 6, "
                             "IVs 31, the set's ability id, held item, nature; literal references moved" % (fm_n, len(pool)),
                    "template": "the retail entry 0's ball/gender/tera bytes", "multi":
                    "SetFacilityPtrsGetLevel (wrapped) puts the retail table back in multis and link multis",
                    "not_covered": "Frontier Brain sets and Pike/Pyramid wild sets keep the hack's own data"}


# ------------------------------------------------------------------ compile and place a block
def compile_block(hk, blk, base, build_dir):
    d = os.path.join(build_dir, hk.key, blk.name)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "game.h"), "w").write("/* generated by h3.py */\n" + "".join(
        "#define %s %s\n" % (k, v) for k, v in sorted(blk.defs.items())))
    s = ["\t.syntax unified", "\t.thumb", "\t.section .marker,\"a\"",
         "\t.ascii \"%s\"" % MARKER[blk.name].decode().replace("\0", "\\0"), "\t.section .text.hooks,\"ax\"", "\t.align 2"]
    for r in range(8):
        s += ["\t.global _call_via_r%d" % r, "\t.thumb_func", "_call_via_r%d:" % r, "\tbx r%d" % r, "\tnop"]
    for h in blk.hooks:
        ret = h["addr"] + h["len"]
        s += ["\t.align 2", "\t.global orig_%s" % h["name"], "\t.thumb_func", "orig_%s:" % h["name"]] + h["tramp"] + [
            "\tpush {r0, r1}", "\tldr r0, =0x%08X" % (ret | 1), "\tstr r0, [sp, #4]", "\tpop {r0, pc}", "\t.pool"]
    s += ["\t.section .rodata.blockdata,\"a\""] + blk.asm
    open(os.path.join(d, "hooks.s"), "w").write("\n".join(s) + "\n")
    open(os.path.join(d, "link.ld"), "w").write(
        "SECTIONS {\n . = 0x%08X;\n .text : { KEEP(*(.marker)) *(.text*) *(.rodata*) }\n"
        " .bad : { *(.data*) *(.bss*) *(COMMON) }\n /DISCARD/ : { *(.comment) *(.ARM.attributes) *(.note*) }\n}\n" % (GBA + base))
    bdef = {"REMATCH": "BLOCK_REMATCH", "FACILITY255": "BLOCK_F255", "FACILITYHACKMONS": "BLOCK_FH"}[blk.name]
    run(["arm-none-eabi-gcc", "-c", "-mthumb", "-mcpu=arm7tdmi", "-Os", "-ffreestanding", "-fno-builtin", "-nostdlib",
         "-fno-common", "-fno-pic", "-Wall", "-Werror", "-Wno-unused-function", "-D" + bdef, "-I", d,
         os.path.join(ROOT, "src", "blocks_h3.c"), "-o", os.path.join(d, "blocks.o")])
    run(["arm-none-eabi-as", "-mthumb", "-mcpu=arm7tdmi", os.path.join(d, "hooks.s"), "-o", os.path.join(d, "hooks.o")])
    run(["arm-none-eabi-ld", "-T", os.path.join(d, "link.ld"), "-o", os.path.join(d, "block.elf"),
         os.path.join(d, "blocks.o"), os.path.join(d, "hooks.o")])
    for line in run(["arm-none-eabi-objdump", "-h", os.path.join(d, "block.elf")]).splitlines():
        p = line.split()
        if len(p) > 3 and p[1] == ".bad" and int(p[2], 16):
            raise H3Error("%s %s: writable data in the block" % (hk.key, blk.name))
    run(["arm-none-eabi-objcopy", "-O", "binary", "-j", ".text", os.path.join(d, "block.elf"), os.path.join(d, "block.bin")])
    blob = open(os.path.join(d, "block.bin"), "rb").read()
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
    for h in blk.hooks:
        post = hook_bytes(h["addr"], syms[blk.targets[h["name"]]])
        o = h["addr"] - GBA
        sites.append({"off": o, "pre": rom[o:o + len(post)], "post": post, "kind": "hook",
                      "what": "%s entry -> %s (%s)" % (h["name"], blk.targets[h["name"]], hk.addr.get(h["name"], ("", "?"))[1])})
    for s in blk.script_sites:
        post = b"\x05" + struct.pack("<I", syms[s["label"]]) + b"\x00" * (s["len"] - 5)
        sites.append({"off": s["off"], "pre": s["pre"], "post": post, "what": s["what"], "kind": "script"})
    for s in blk.ptr_sites:
        sites.append({"off": s["off"], "pre": rom[s["off"]:s["off"] + 4], "post": struct.pack("<I", syms[s["label"]]),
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


R8B_CAVES = {"inclement": 0x1AE9000, "scorched-silver": 0x1813C00, "super-mariomon": 0x1419C00}


def build_hack(key, gen_dir, build_dir):
    hk = Hack(key, gen_dir)
    blocks = hk.plan["blocks"]
    roms = [hk.rom] + ([hk.unnerf] if hk.unnerf else [])
    avoid = [(R8B_CAVES[key] - 0x1000, R8B_CAVES[key] + 0x3000)] if key in R8B_CAVES else []
    regs = top_regions(roms, [region_size(hk, b) for b in blocks], avoid)
    out = {}
    for b, base in zip(blocks, regs):
        blk = {"REMATCH": hk.rematch, "FACILITY255": hk.f255, "FACILITYHACKMONS": hk.fh}[b]()
        r = finish(hk, blk, base, build_dir)
        r["info"] = blk.info
        r["region"] = "0x%06X-0x%06X" % (base, base + region_size(hk, b))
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
    a = ap.parse_args(argv)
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
                caps.wr(os.path.join(od, stem + " [H3].gba"), rom)
            rep = {"hack": key, "plainSha1": sha1(hk.rom), "blocks": [b for b in BLOCK_ORDER if b in want and b in out],
                   "resultSha1": sha1(rom), "identity": rom == hk.rom,
                   "addresses": {k: {"addr": "0x%08X" % v[0], "how": v[1]} for k, v in hk.addr.items()},
                   "blocks_detail": {b: {"region": out[b]["region"], "size": out[b]["size"], "sha1": out[b]["sha1"],
                                         "info": out[b]["info"], "syms": out[b]["syms"],
                                         "sites": [{"off": "0x%06X" % s["off"], "len": len(s["post"]), "what": s["what"],
                                                    "kind": s["kind"],
                                                    "pre": s["pre"].hex() if len(s["pre"]) <= 24 else "len %d sha1 %s" % (len(s["pre"]), sha1(s["pre"])),
                                                    "post": s["post"].hex() if len(s["post"]) <= 24 else "len %d sha1 %s" % (len(s["post"]), sha1(s["post"]))}
                                                   for s in out[b]["sites"]]} for b in out}}
            caps.wr(os.path.join(od, "h3-report.json"), (json.dumps(rep, indent=1) + "\n").encode())
            print("%s %s OK %s" % (key, "+".join(rep["blocks"]) or "none", rep["resultSha1"][:8]))
        except (H3Error, H.__dict__.get("RuntimeError", RuntimeError)) as e:
            print("%s REFUSED: %s" % (key, e), file=sys.stderr)
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
