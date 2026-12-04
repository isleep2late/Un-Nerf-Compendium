#!/usr/bin/env python3
"""UNTESTED DRAFT (2026-12-02, lane P2: lane K3's k1.py; Heart & Soul FACILITYHACKMONS LIVE adds the Dome and Factory
(p2df.py)). Lane K1's text follows: UNTESTED DRAFT (2026-12-02, lane K1; lane X3's x3.py extended). Lane K1 adds: CHOICES (all three hacks, k1choices.py),
SoulGold FACILITY255 (CreateFacilityMon wrapped at its level argument, enemy party only, solo modes) and PIECES
(legendary objects read from SoulGold's own map tables), Elite Redux Pike/Pyramid wild re-level, and stacks on
lane K1's rebuilt SoulGold LEVEL255/EVTOTAL (h1fix/).
Lane X3's text follows.
UNTESTED DRAFT (2026-12-02, lane X3). REMATCH, FACILITY255, FACILITYHACKMONS and PIECES for Heart & Soul 2.0.6,
SoulGold GBA 1.1.4 and Elite Redux 2.65b2. Lane H3's machinery (h3.py: free regions from the top, hook trampolines,
site lists) is imported read-only; the C is src/blocks_x3.c; the engine differences are in PLAN below.

    python3 -I x3.py --gen out/gen --build build --out out/source/<combo> --blocks "REMATCH ..." <hack...>"""
import argparse
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-h3/tools")
import h3  # noqa: E402
import x3data as X  # noqa: E402
import s115  # noqa: E402
import g3text  # noqa: E402

GBA = X.GBA
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-live-l2/tools")
import livecommon as LC  # noqa: E402
import p2df as P2  # noqa: E402  (lane P2: Heart & Soul Dome/Factory LIVE)
MODES = LC.modes_from_env()   # lane K3: LIVE / POOL sub-switch of REMATCH and FACILITYHACKMONS
# lane K3: CB2_InitBattle (refsym; checked here: 9-10 aligned literal words hold it with the Thumb bit, and its literal
# pool holds gBattleTypeFlags) and gBattleTypeFlags (refsym anchors)
LIVE_A = {"heart-and-soul": {"CB2_InitBattle": 0x0808634C, "gBattleTypeFlags": 0x020000AC},
          "soulgold-gba": {"CB2_InitBattle": 0x0808D730, "gBattleTypeFlags": 0x02001AB4},
          "elite-redux": {"CB2_InitBattle": 0x0808905C, "gBattleTypeFlags": 0x0201C3F4}}
H3Error = h3.H3Error
romio, caps = h3.romio, h3.caps
BLOCK_ORDER = ["REMATCH", "FACILITY255", "FACILITYHACKMONS", "PIECES", "CHOICES"]
MARKER = {"REMATCH": b"IS2L-X3-REMATCH\0", "FACILITY255": b"IS2L-X3-FAC255\0\0", "FACILITYHACKMONS": b"IS2L-X3-FACHACK\0",
          "PIECES": b"IS2L-X3-PIECES\0\0", "CHOICES": b"IS2L-K1-CHOICES\0"}
SIZE = {"REMATCH": 0x8000, "FACILITY255": 0x1000, "FACILITYHACKMONS": 0xA000, "PIECES": 0x1000, "CHOICES": 0x1000}
H1 = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-h1/out/hacks"
H1FIX = os.path.join(ROOT, "out", "h1fix")      # lane K1's rebuilt SoulGold LEVEL255/EVTOTAL (supersedes H1's)


def h1_dir(key):
    return H1FIX if key == "soulgold-gba" else H1

# addresses: refsym anchors / strong matches (Heart & Soul), or read from the hack's code by call graph and literals
# (SoulGold, Elite Redux; how each was found is in "how")
A = {
    "heart-and-soul": {
        "CreateMon": 0x081C4C50, "SetMonData": 0x081BF848, "GetMonData": 0x081BE4F0, "CalculateMonStats": 0x081C3B6C,
        "SetMonMoveSlot": 0x081BF750, "VarGet": 0x0811E678, "VarSet": 0x0811E70C, "Random32": 0x081EF080,
        "FlagClear": 0x0811E878, "FlagGet": 0x0811E8D4, "ClearTempFieldEventData": None,
        "gEnemyParty": 0x020342B4, "gSpecialVar_0x8004": 0x0200177A, "gTrainerBattleParameter": 0x02000850,
        "PartyBuilder": 0x0808580C, "GetFrontierEnemyMonLevel": 0x0815A85C, "GetHighestLevelInPlayerParty": 0x0815A7A0,
        "SetFacilityPtrsGetLevel": 0x0815A7F4, "GenerateBattlePyramidWildMon": 0x0809A5EC,
        "TryGenerateBattlePikeWildMon": 0x08098E8C, "gBattleFrontierMons": 0x084868AC,
        "gFacilityTrainerMons": 0x020000A8},
    "soulgold-gba": {
        "CreateMon": 0x081EEA24, "SetMonData": 0x081EDD68, "GetMonData": 0x081ECF44, "CalculateMonStats": 0x081EF4F0,
        "SetMonMoveSlot": 0x081EE94C, "VarGet": 0x08133F38, "VarSet": 0x08133FCC, "Random32": 0x0821E288,
        "FlagClear": 0x0813413C, "FlagGet": 0x08134194,
        "gEnemyParty": 0x02038DDC, "gSpecialVar_0x8004": 0x0200328E, "gTrainerBattleParameter": 0x02002398,
        "PartyBuilder": 0x0808CBF0, "gBattleFrontierMons": 0x0844DE94, "gFacilityTrainerMons": 0x02001AB0,
        "CreateFacilityMon": 0x0807E3A0, "TrySpawnObjectEvents": 0x0813E9C8, "HasTrainerBeenFought": 0x080BF208},
    "elite-redux": {
        "CreateMon": 0x081A6A1C, "SetMonData": 0x081A8DE4, "GetMonData": 0x081A8BA4, "CalculateMonStats": 0x081A7D18,
        "SetMonMoveSlot": 0x081A83C0, "VarGet": 0x08117FF0, "VarSet": 0x08118084, "Random": 0x081E0A38,
        "FlagClear": 0x081181F0, "FlagGet": 0x0811824C,
        "gEnemyParty": 0x02039AD0, "gSpecialVar_0x8004": 0x02021D50, "PartyBuilder": 0x0808A964,
        "GetFrontierEnemyMonLevel": 0x080BA5B4, "SetFacilityPtrsGetLevel": 0x080BA54C,
        "gBattleFrontierMons": 0x0852A3E4, "gFacilityTrainerMons": 0x0201CC08,
        "CreateMonWithEVSpreadNatureOTID": 0x081A7828, "gBattleFrontierHeldItems": 0x08525EEC,
        "GenerateBattlePyramidWildMon": 0x080957DC, "TryGenerateBattlePikeWildMon": 0x08093E90,
        "GetStarterPokemon": 0x082075F8, "CB2_GiveStarter": 0x080B4DEC},
}
HOW = {
    "heart-and-soul": "refsym (hack-unnerf, built from the hack's own source Release-v2.0.6): anchors and strong "
                      "matches; PartyBuilder = CreateNPCTrainerPartyFromTrainer (callgraph-only, checked: it calls "
                      "ZeroEnemyPartyMons); GetHighestLevelInPlayerParty = the BL inside GetFrontierEnemyMonLevel",
    "soulgold-gba": "read from SoulGold's own code: PartyBuilder 0x0808CBF0 = the function that calls ZeroEnemyPartyMons "
                    "(0x081EEA04) and 24 SetMonData with the 1.15 field order (5 arguments: one on the stack); CreateMon "
                    "0x081EEA24 = its call before SetMonData(HELD_ITEM) (prologue identical to Heart & Soul's CreateMon; "
                    "writes level at +80, Pokemon stride 96 read from the builder's index arithmetic); CalculateMonStats "
                    "0x081EF4F0 (GetMonData species/friendship/hidden nature, GetLevelFromMonExp, SetMonData level); "
                    "GetMonData 0x081ECF44 (CalculatePlayerPartyCount loop, field 18, stride 96); VarGet/VarSet/Flag* "
                    "and RAM objects: refsym literal+callgraph / anchors; Random32 0x0821E288: unique signature",
    "elite-redux": "read from Elite Redux's own code with its public source as the map: PartyBuilder 0x0808A964 = "
                   "CreateNPCTrainerParty (call order GetMonsStateToDoubles, VarGet, VarSet x2, FlagGet, "
                   "GetHighestLevelInPlayerParty, CreateMon, SetMonData x6 = the source's order); CreateMon 0x081A6A1C, "
                   "SetMonData 0x081A8DE4 / GetMonData 0x081A8BA4 (field switch, fallback to the box function); "
                   "CalculateMonStats 0x081A7D18 (wrapper of the internal stat routine, 56 callers); Random 0x081E0A38 "
                   "(gRngValue * 0x41C64E6D + 0x6073); CreateMonWithEVSpreadNatureOTID 0x081A7828 (Random x2, "
                   "CreateMon, EV loop, SetMonData NATURE 84, ABILITY_NUM 46, stats); gBattleFrontierHeldItems "
                   "0x08525EEC (u16 table loaded next to gBattleFrontierMons); the rest refsym",
}
HOW_K1 = {
    "soulgold-gba": "lane K1, read from SoulGold's own code: CreateFacilityMon 0x0807E3A0 = the only function whose "
                    "SetMonData(FRIENDSHIP 40) is followed by SetMonData(HELD_ITEM 19), after CreateMonWithIVs "
                    "(0x081F4604) and SetMonMoveSlot; arguments (fmon r0, level r1 u16, fixedIV r2 u8, otID r3, flags "
                    "[sp], dst [sp+4]) read from its prologue; HasTrainerBeenFought 0x080BF208 (the BL of "
                    "ScrCmd_checktrainerflag, gScriptCmdTable[0x60]): TRAINER_FLAGS_START = 160 << 3 = 0x500; "
                    "TrySpawnObjectEvents 0x0813E9C8 refsym unique",
    "elite-redux": "lane K1, read from Elite Redux's own code with its source as the map: GenerateBattlePyramidWildMon "
                   "0x080957DC (GetMonData SPECIES, SetMonData SPECIES, GetSpeciesName, SetMonData NICKNAME, "
                   "SetFacilityPtrsGetLevel 0x080BA54C, Random, SetMonData EXP 25 = battle_pyramid.c's order); "
                   "TryGenerateBattlePikeWildMon 0x08093E90 (GetMonData SPECIES, SetMonData EXP 25, ABILITY_NUM, "
                   "SetMonMoveSlot loop, CalculateMonStats, the 60 floor = battle_pike.c; both are the generators "
                   "the Pike/Pyramid wild encounter path of wild_encounter.c calls); CB2_GiveStarter 0x080B4DEC (the "
                   "only literal 0x4023 VAR_STARTER_MON user with movs r1,#5 before a BL) and its GetStarterPokemon "
                   "0x082075F8 / ScriptGiveMon 0x081F7E0C",
}
PLAN = {"heart-and-soul": ["REMATCH", "FACILITY255", "FACILITYHACKMONS", "PIECES", "CHOICES"],
        "soulgold-gba": ["REMATCH", "FACILITYHACKMONS", "FACILITY255", "PIECES", "CHOICES"],
        "elite-redux": ["REMATCH", "FACILITY255", "FACILITYHACKMONS", "PIECES", "CHOICES"]}
REMATCH_LADDER, REMATCH_AFTER, REMATCH_TEAMS = h3.REMATCH_LADDER, h3.REMATCH_AFTER, h3.REMATCH_TEAMS
REMATCH_TEXT = h3.REMATCH_TEXT
EV_KEYS = h3.EV_KEYS


STRAY = {}


def top_regions(roms, sizes, avoid):
    """lane H3's top_regions, but in these hacks the free tail is crossed by stray 0x09xxxxxx words (about one per
    0x400 bytes, data noise): every word into a region is counted and listed, the region start itself must not be
    one, and the region must be 0xFF in every ROM with 0x100 bytes of 0xFF guard on each side"""
    import numpy as np
    words = [np.frombuffer(r[:len(r) // 4 * 4], dtype="<u4") for r in roms]
    out, taken = [], list(avoid)
    base = roms[0]
    o = (len(base) - 0x1000) & ~0xFFF
    for need in sizes:
        found = None
        while o > 0x400000:
            lo, hi = o - 0x100, o + need + 0x100
            if hi <= len(base) and all(r[lo:hi] == b"\xff" * (hi - lo) for r in roms) and \
                    not any(a < hi and lo < b for a, b in taken):
                plo, phi = GBA + o, GBA + o + need
                if not any(int((w == plo).sum()) for w in words):
                    STRAY[o] = sum(int(((w >= plo) & (w < phi)).sum()) for w in words)
                    found = o
                    break
            o -= 0x1000
        if found is None:
            raise H3Error("no free region of 0x%X bytes" % need)
        out.append(found)
        taken.append((found - 0x1000, found + need + 0x1000))
        o = found - 0x1000 - ((need + 0xFFF) & ~0xFFF)
    return out


def h1_ranges(key):
    """bytes H1's LEVEL255/EVTOTAL all-blocks IPS writes (avoided, plus 0x1000 around)"""
    p = os.path.join(h1_dir(key), key, "%s.allblocks.ips" % os.path.basename(X.hacklist.BYKEY[key]["plain"])[:-4])
    out = []
    if not os.path.exists(p):
        return out
    b = open(p, "rb").read()
    o = 5
    while o + 3 <= len(b) and b[o:o + 3] != b"EOF":
        off = int.from_bytes(b[o:o + 3], "big")
        n = int.from_bytes(b[o + 3:o + 5], "big")
        if n == 0:
            n = int.from_bytes(b[o + 5:o + 7], "big")
            o += 8
        else:
            o += 5 + n
        out.append((off - 0x1000, off + n + 0x1000))
    return out


def h1_ranges32(key):
    p = os.path.join(h1_dir(key), key, "%s.allblocks.ips" % os.path.basename(X.hacklist.BYKEY[key]["plain"])[:-4])
    if not os.path.exists(p):
        return []
    return [(a - 0x1000, b + 0x1000) for a, b in LC.ips_ranges(p)]


class Hack:
    def __init__(self, key, gen_dir):
        self.key = key
        self.d = X.XData(key)
        self.rom = self.d.rom
        self.h = self.d.h
        self.unnerf = open(self.h["unnerf"], "rb").read() if self.h.get("unnerf") and os.path.exists(self.h["unnerf"]) else None
        self.gen_dir = gen_dir
        self.a = A[key]
        self.cfg = self.d.cfg
        self.e115 = self.d.eng == "e115"
        self.addr = {k: ("0x%08X" % v, HOW[key]) for k, v in self.a.items() if v}
        for k in ("CreateFacilityMon", "TrySpawnObjectEvents", "HasTrainerBeenFought", "GenerateBattlePyramidWildMon",
                  "TryGenerateBattlePikeWildMon", "GetStarterPokemon", "CB2_GiveStarter"):
            if self.a.get(k) and key in HOW_K1:
                self.addr[k] = ("0x%08X" % self.a[k], HOW_K1[key])

    def common(self):
        a, c = self.a, self.cfg
        d = {"A_" + n: "0x%08Xu" % a[n] for n in ("CreateMon", "SetMonData", "CalculateMonStats", "SetMonMoveSlot",
                                                  "VarGet", "VarSet", "gEnemyParty", "GetMonData")}
        if a.get("Random32"):
            d["A_Random32"] = "0x%08Xu" % a["Random32"]
        else:
            d["A_Random"] = "0x%08Xu" % a["Random"]
        d["ENG_E115" if self.e115 else "ENG_ER"] = "1"
        d["PKSIZE"], d["LVOFF"] = str(c["pk_size"]), str(c["lv_off"])
        for k, v in c["md"].items():
            if v is not None:
                d["MD_" + k] = str(v)
        d["PROBE_SPECIES"] = "1"
        d["VAR_FRONTIER_BATTLE_MODE"] = "0x%04X" % self.d.c["vars"].get("VAR_FRONTIER_BATTLE_MODE", 0x40CE)
        return d

    def word_refs(self, v):
        return self.d._word_refs(v)

    # ------------------------------------------------ REMATCH
    def free_vars(self, n=3):
        """three saved vars: the source's VAR_UNUSED_* (or, when it names none, values in 0x4000-0x40FF that no
        VAR_ constant of the source names), the three with the fewest script-command hits in the hack"""
        vals = self.d.c["vars"]
        un = sorted(v for k, v in vals.items() if k.startswith("VAR_UNUSED_") and 0x4020 <= v < 0x4100)
        how = "the source's VAR_UNUSED_*"
        if self.key == "soulgold-gba":
            # closed source: every saved var no script command of the hack names, the engine's VAR_UNUSED_ first
            un = sorted(set(un) | set(range(0x4020, 0x4100)), key=lambda v: (v not in un, v))
            how = "saved vars 0x4020-0x40FF that no script command of the hack names (engine VAR_UNUSED_ first)"
        if len(un) < n:
            named = set(vals.values())
            un = [v for v in range(0x4000, 0x4100) if v not in named]
            how = "saved vars no VAR_ constant of the source names"
        scored = []
        for v in un:
            b = struct.pack("<H", v)
            hits, p = 0, self.rom.find(b)
            while p >= 0:
                if p >= 1 and self.rom[p - 1] in (0x16, 0x17, 0x18, 0x19, 0x1A, 0x21, 0x22):
                    hits += 1
                p = self.rom.find(b, p + 1)
            scored.append((hits, v))
        scored.sort(key=lambda hv: (hv[0], hv[1] not in un[:16], hv[1]))
        if len(scored) < n or scored[n - 1][0]:
            # the source names every var: the named vars no script command of the hack uses
            for k, v in sorted(vals.items(), key=lambda kv: kv[1]):
                if 0x4020 <= v < 0x4100 and v not in [x for h, x in scored] and \
                        v not in [x for h2, x in scored if False]:
                    b = struct.pack("<H", v)
                    hits, p = 0, self.rom.find(b)
                    while p >= 0:
                        if p >= 1 and self.rom[p - 1] in (0x16, 0x17, 0x18, 0x19, 0x1A, 0x21, 0x22):
                            hits += 1
                        p = self.rom.find(b, p + 1)
                    scored.append((hits, v))
            scored.sort()
            how += " + named vars with the fewest script-command hits"
        pick, seen = [], set()
        for h, v in scored:
            if v not in seen:
                seen.add(v)
                pick.append((h, v))
        pick = pick[:n]
        self.var_how = "%s; script-command hits %s" % (how, [h for h, v in pick])
        return sorted(v for h, v in pick)

    def rematch(self):
        js = json.load(open(os.path.join(self.gen_dir, self.key + ".rematch.json")))
        leaders = js["leaders"]
        champ = [L for L in leaders if L["role"] == "champion"]
        if not champ:
            raise H3Error("no Champion in the roster")
        champ_tid = champ[0]["trainer_ids"][0]
        blk = h3.Block("REMATCH")
        blk.defs.update(self.common())
        nv = (len(leaders) + 4) // 5 + 1
        rmv = self.free_vars(nv)
        nids = max(len(L["trainer_ids"]) for L in leaders)
        blk.defs.update({"RM_LEADERS": len(leaders), "RM_TEAMS": REMATCH_TEAMS, 
                         "RM_IDS": nids, "RM_VACT": "0x%04X" % rmv[-1], "A_gSpecialVar_0x8004": "0x%08Xu" % self.a["gSpecialVar_0x8004"]})
        if self.e115:
            blk.defs["A_gTrainerBattleParameter"] = "0x%08Xu" % self.a["gTrainerBattleParameter"]
        if len(leaders) > 255:
            raise H3Error("too many leaders")
        if self.e115:
            # lane K1: CreateNPCTrainerPartyFromTrainer's 4th argument (battleTypeFlags) is in r3, which lane H3's
            # 8-byte hook (ldr r3; bx r3) overwrote: the 16-byte hook keeps r0-r3
            blk.hooks = [hook_site16(self.rom, "PartyBuilder", self.a["PartyBuilder"])]
        else:
            blk.hooks = [h3.hook_site(self.rom, "PartyBuilder", self.a["PartyBuilder"], "wrap")]
        blk.targets = {"PartyBuilder": "rm_PartyBuilder"}
        teams, ids, slots, scripts, rows, missing = b"", [], [], [], [], []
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
                off, typ, tid, defeat = int(s["off"], 16), s["type"], s["tid"], int(s["defeat"], 16)
                ln = s115.TB_LEN if self.e115 else 6 + 4 * {0: 2, 1: 3, 2: 3, 3: 1, 4: 3, 6: 4, 8: 4}[typ]
                if L["role"] == "gym" and typ == 3:
                    if any(x["type"] != 3 for x in L["sites"]):
                        continue
                    best = None
                    for pat, ln5 in ((b"\x6a\x5a\x2b", 5), (b"\x6a\x5a\x19", 7), (b"\x6a\x5a\x21", 7), (b"\x6a\x5a\x16", 7),
                                     (b"\x6a\x5a\x60", 5), (b"\x6a\x5a\x0f\x00", 8), (b"\x6a\x5a\x0f\x01", 8),
                                     (b"\x6a\x5a\x04", 7), (b"\x6a\x5a\x05", 7)):
                        k = self.rom.rfind(pat, max(0, off - 0x800), off)
                        if k >= 0 and (best is None or k > best[0]):
                            best = (k, ln5)
                    if best is None:
                        missing.append("%s: no talk-script start before its no-intro battle at 0x%06X" % (L["key"], off))
                        continue
                    sites.append({"off": best[0], "len": best[1], "tid": tid, "defeat": defeat, "cont": "orig",
                                  "where": "talk start"})
                elif L["role"] == "gym":
                    if typ in (4, 6, 7, 8, 13):
                        continue          # double battles keep the hack's own team
                    sites.append({"off": off, "len": ln, "tid": tid, "defeat": defeat, "cont": "orig",
                                  "where": "trainerbattle type %d" % typ})
                elif typ == 3:
                    sites.append({"off": off, "len": ln, "tid": tid, "defeat": defeat, "cont": "after",
                                  "where": "trainerbattle_no_intro"})
            seen = set()
            for k2, s in enumerate(sites):
                if s["off"] in seen:
                    continue
                seen.add(s["off"])
                lab = "rm_s%d_%d" % (i, k2)
                if self.e115:
                    tb = s115.no_intro(s["tid"], s["defeat"])
                else:
                    tb = b"\x5c\x03" + struct.pack("<HHI", s["tid"], 0, s["defeat"])
                body = ["\t.align 2", "%s:" % lab, "\t.byte 0x60; .2byte %d" % champ_tid,
                        "\t.byte 0x06, 0x00; .4byte %s_d" % lab]
                if L["role"] == "gym":
                    body.append("\t.byte 0x6A, 0x5A")
                body += ["\t.byte 0x0F, 0x00; .4byte rm_text_q; .byte 0x09, 0x05",
                         "\t.byte 0x21; .2byte 0x800D, 0x0000", "\t.byte 0x06, 0x01; .4byte %s_n" % lab,
                         "\t.byte 0x68", "\t.byte 0x16; .2byte 0x8004, %d" % i, "\t.byte 0x23; .4byte rm_begin",
                         "\t.byte " + ", ".join("0x%02X" % x for x in tb), "\t.byte 0x23; .4byte rm_won"]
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
        blk.live = MODES["REMATCH"] == "LIVE"
        if blk.live:
            themes = [LC.theme_id(self.key, L["types"][0]) if L["types"] else 0xFF for L in leaders]
            for r_, t_ in zip(rows, themes):
                r_["theme_type_id"] = t_
            blk.asm += h3.asm_bytes("rm_theme", bytes(themes), 0)
        else:
            blk.asm += h3.asm_bytes("rm_teams", teams, 2)
        blk.asm += h3.asm_bytes("rm_ids", struct.pack("<%dH" % len(ids), *ids), 1)
        blk.asm += h3.asm_bytes("rm_ladder", struct.pack("<%dH" % len(ladder), *ladder), 1)
        blk.asm += h3.asm_bytes("rm_slot", bytes(slots), 0)
        blk.asm += h3.asm_bytes("rm_vars", struct.pack("<%dH" % len(rmv), *rmv), 1)
        blk.asm += h3.asm_bytes("rm_text_q", g3text.enc(REMATCH_TEXT), 0)
        blk.asm += scripts
        blk.info = {"leaders": rows, "vars": ["0x%04X" % v for v in rmv], "vars_check": self.var_how,
                    "unlock": "checktrainerflag %d (the Champion %s's trainer flag: set by the first Champion win)" % (
                        champ_tid, champ[0]["name"]),
                    "ladder": REMATCH_LADDER, "after": REMATCH_AFTER, "teams_per_leader": REMATCH_TEAMS,
                    "level_cap": "run time: CreateMon at 255, CalculateMonStats, level read back (the hack's maximum)",
                    "leaders_without_site": missing, "double_battles": "left with the hack's own team",
                    "ai": "the trainer's own AI flags (the hack's AI); not raised by this block"}
        if blk.live:
            blk.info.pop("teams_per_leader")
            blk.info["mode"] = "LIVE"
            blk.info["live_model"] = ("LIVE: the team is generated in the game when the rematch party is built (after "
                                      "the hack's own party builder returns): the livegen blob over the hack's own "
                                      "table (tables/%s.lgt), team mode, theme = the leader's type id (0xFF mixed for "
                                      "the Champion), size 6, seed from the game's Random32; built through the hack's "
                                      "own CreateMon / SetMonData / SetMonMoveSlot at the ladder level" % self.key)
        if not self.e115:
            blk.info["tm"] = ("Elite Redux leaders give a gift Pokemon, not a TM (e.g. RustboroCity_Gym/scripts.pory "
                              "GiveRockTomb gives Amaura and only sets FLAG_RECEIVED_TM39): nothing to give again")
        return blk

    # ------------------------------------------------ FACILITY255
    def f255(self):
        blk = h3.Block("FACILITY255")
        blk.defs.update(self.common())
        blk.raw_sites = []
        if self.key == "soulgold-gba":
            # no separate GetFrontierEnemyMonLevel in this build: CreateFacilityMon is wrapped at its level argument
            # (r3 carries otID, so the 16-byte hook that keeps r0-r3 is used)
            c = self.a["CreateFacilityMon"]
            blk.defs["A_CreateFacilityMon"] = "0x%08Xu" % c
            blk.hooks = [hook_site16(self.rom, "CreateFacilityMon", c)]
            blk.targets = {"CreateFacilityMon": "f255_CreateFacilityMon"}
            blk.info = {"facilities": "every facility mon made for the enemy party (dst in gEnemyParty) in singles/doubles "
                                      "(VAR_FRONTIER_BATTLE_MODE 0/1): CreateFacilityMon's level argument becomes the "
                                      "hack's maximum level when it is above 100",
                        "wild_relevel": [], "multi": "multis and link multis, and the player's own Factory rentals, keep "
                                                     "the hack's level", "needs": "LEVEL255 (lane K1's SoulGold build)",
                        "hook": "CreateFacilityMon 0x%08X, 16-byte hook keeping r0-r3 (otID in r3)" % c}
            return blk
        g = self.a["GetFrontierEnemyMonLevel"]
        blk.defs["A_GetFrontierEnemyMonLevel"] = "0x%08Xu" % g
        ins = h3.disasm_thumb(self.rom, g, 12)
        if self.key == "heart-and-soul":
            # the function starts with a conditional branch inside 8 bytes: it is replaced whole (42 bytes), the
            # replacement keeps the hack's own rule (level 50 / open level = max(highest party level, 60))
            blk.defs.update({"F255_REPLACE": "1", "A_GetHighestLevelInPlayerParty": "0x%08Xu" % self.a["GetHighestLevelInPlayerParty"],
                             "LV50": str(self.rom[g - GBA]), "LVOPEN_MIN": str(self.rom[g - GBA + 0x22])})
            blk.hooks = [{"name": "GetFrontierEnemyMonLevel", "addr": g, "len": 8, "kind": "replace", "tramp": []}]
        else:
            blk.hooks = [h3.hook_site(self.rom, "GetFrontierEnemyMonLevel", g, "wrap")]
        del ins
        blk.targets = {"GetFrontierEnemyMonLevel": "f255_GetFrontierEnemyMonLevel"}
        wild = []
        for n in ("GenerateBattlePyramidWildMon", "TryGenerateBattlePikeWildMon"):
            if self.a.get(n) and "MD_EXP" in "".join("MD_" + k for k, v in self.cfg["md"].items() if v is not None):
                blk.defs["A_" + n] = "0x%08Xu" % self.a[n]
                blk.hooks.append(h3.hook_site(self.rom, n, self.a[n], "wrap"))
                blk.targets[n] = "f255_" + n
                wild.append(n)
        blk.info = {"facilities": "every Battle Frontier facility in singles/doubles (VAR_FRONTIER_BATTLE_MODE 0/1): "
                                  "GetFrontierEnemyMonLevel returns the hack's maximum level when it is above 100",
                    "wild_relevel": wild, "multi": "multis and link multis keep the hack's rule",
                    "needs": "LEVEL255 (or any build whose maximum level is above 100); otherwise the hack's rule"}
        return blk

    # ------------------------------------------------ FACILITYHACKMONS
    def fh(self):
        pool = json.load(open(os.path.join(self.gen_dir, self.key + ".facility.json")))["pool"]
        blk = h3.Block("FACILITYHACKMONS")
        blk.defs.update(self.common())
        fm_a = self.a["gBattleFrontierMons"]
        blk.defs.update({"A_gBattleFrontierMons": "0x%08Xu" % fm_a,
                         "A_gFacilityTrainerMons": "0x%08Xu" % self.a["gFacilityTrainerMons"]})
        multi = "SetFacilityPtrsGetLevel (wrapped) puts the hack's own table back in multis and link multis"
        if self.a.get("SetFacilityPtrsGetLevel"):
            blk.hooks = [h3.hook_site(self.rom, "SetFacilityPtrsGetLevel", self.a["SetFacilityPtrsGetLevel"], "wrap")]
            blk.targets = {"SetFacilityPtrsGetLevel": "fh_SetFacilityPtrsGetLevel"}
            blk.defs["FH_MULTI"] = "1"
        else:
            multi = ("SoulGold: SetFacilityPtrsGetLevel is not a separate function in this build, so multis use the "
                     "pool too")
        refs = self.word_refs(fm_a)
        if not 3 <= len(refs) <= 40:
            raise H3Error("%d literal references to gBattleFrontierMons" % len(refs))
        for o in refs:
            blk.ptr_sites.append({"off": o, "label": "fh_mons", "what": "literal &gBattleFrontierMons -> fh_mons (pool sets)"})
        if self.e115:
            self.fh_e115(blk, pool, fm_a)
        else:
            self.fh_er(blk, pool, fm_a)
        blk.info["multi"] = multi
        blk.live = MODES["FACILITYHACKMONS"] == "LIVE"
        if blk.live:
            cb = LIVE_A[self.key]["CB2_InitBattle"]
            crefs = self.word_refs(cb | 1)
            if not 1 <= len(crefs) <= 40:
                raise H3Error("%d literal references to CB2_InitBattle" % len(crefs))
            for o in crefs:
                blk.ptr_sites.append({"off": o, "label": "fh_CB2_InitBattle", "thumb": True,
                                      "what": "literal &CB2_InitBattle -> fh_CB2_InitBattle (LIVE sets at battle start)"})
            blk.defs["A_CB2_InitBattle"] = "0x%08Xu" % cb
            blk.defs["A_gBattleTypeFlags"] = "0x%08Xu" % LIVE_A[self.key]["gBattleTypeFlags"]
            blk.info["mode"] = "LIVE"
            blk.info["live_model"] = (
                "LIVE: the game's CB2_InitBattle callback pointers lead to a wrapper; when the battle is a solo Battle "
                "Tower, Palace, Arena, Pike or Pyramid battle (gBattleTypeFlags; not Dome, Factory, link, multi, partner "
                "or recorded; Tower/Palace/Arena need the pool active) every opponent in gEnemyParty is replaced by a "
                "set generated in the game (one call: facility mode, item clause, the hack's own table) at the level "
                "the hack gave it (Frontier Brains, Pike and Pyramid wild Pokemon included). Dome and Factory keep the "
                "pool sets (lane W2's owner question). The pool routing stays so the hack's pickers keep working.")
            if self.key in P2.HACKS:
                P2.add(self, blk)
        return blk

    def fh_e115(self, blk, pool, fm_a):
        st = self.cfg["tm_stride"]
        n = 918 if self.key == "heart-and-soul" else 900      # >= the hack's own count (refsym size / stride: 919, 882)
        if self.key == "heart-and-soul":
            n = (self.d.rs["gBattleFrontierMons"].get("size") or 33084) // st
        tmpl = self.rom[fm_a - GBA:fm_a - GBA + st]
        blk.asm += h3.asm_bytes("fh_ev255", bytes([255] * 6) + b"\0\0", 2)
        lines = ["\t.align 2", "\t.global fh_mons", "fh_mons:"]
        lvl = self.cfg["tm_lvl"]
        for i in range(n):
            m = pool[i % len(pool)]
            mv = [x["id"] for x in m["moves"]] + [0] * (4 - len(m["moves"]))
            it = (m.get("item") or {}).get("id") or 0
            ab = 0
            sab = self.d.species_abilities(m["species"]["id"]) or []
            slot = int((m.get("ability_natural") or {}).get("slot") or 0)
            if sab and slot < len(sab) and sab[slot]:
                ab = sab[slot]
            b = bytearray(tmpl)
            struct.pack_into("<I", b, 8, 0x3FFFFFFF)
            struct.pack_into("<4HHHH", b, 12, *mv, m["species"]["id"], it, ab)
            b[lvl] = 0
            nat = lvl + 3            # nature:5 / gender:2 / shiny:1 byte (1.15 +29, SoulGold +31)
            b[lvl + 2] = 255 if "Frustration" not in [x["name"] for x in m["moves"]] else 0
            b[nat] = (b[nat] & 0xE0) | (m["nature"]["id"] & 0x1F)
            lines.append("\t.4byte 0; .4byte fh_ev255; .byte " + ", ".join("0x%02X" % x for x in b[8:]))
        blk.asm += lines
        blk.info = {"model": "1.15 TrainerMon (%d bytes): own table fh_mons (%d sets, set i = pool[i mod %d]): ev -> "
                             "255 x 6, IVs 31, the species' own ability for the set's slot, item, nature; literal "
                             "references moved" % (st, n, len(pool)),
                    "template": "the hack's own entry 0 (ball, gender, tera, tags bytes)",
                    "not_covered": "Frontier Brain sets and Pike/Pyramid wild sets keep the hack's own data"}

    def fh_er(self, blk, pool, fm_a):
        blk.defs["ENG_ER_FH"] = "1"
        hi_a = self.a["gBattleFrontierHeldItems"]
        hi_n = 63
        retail = list(struct.unpack_from("<%dH" % hi_n, self.rom, hi_a - GBA))
        items = sorted({(m.get("item") or {}).get("id") or 0 for m in pool} - {0} - set(retail))
        tab = retail + items
        idx = {it: k for k, it in enumerate(tab) if it}
        blk.asm += h3.asm_bytes("fh_items", struct.pack("<%dH" % len(tab), *tab), 2)
        for o in self.word_refs(hi_a):
            blk.ptr_sites.append({"off": o, "label": "fh_items", "what": "literal &gBattleFrontierHeldItems -> fh_items"})
        fm_n = (self.d.rs["gBattleFrontierMons"].get("size") or 28224) // 16
        out = b""
        for i in range(fm_n):
            m = pool[i % len(pool)]
            mv = [x["id"] for x in m["moves"]] + [0] * (4 - len(m["moves"]))
            it = (m.get("item") or {}).get("id") or 0
            slot = min(int((m.get("ability_natural") or {}).get("slot") or 0), 2)
            out += struct.pack("<H4HHBBH", m["species"]["id"], *mv, idx.get(it, 0), 0x3F | 0x80, m["nature"]["id"], slot)
        blk.asm += h3.asm_bytes("fh_mons", out, 2)
        cm = self.a["CreateMonWithEVSpreadNatureOTID"]
        blk.defs["A_CreateMonWithEVSpreadNatureOTID"] = "0x%08Xu" % cm
        blk.hooks.append(h3.hook_site(self.rom, "CreateMonWithEVSpreadNatureOTID", cm, "wrap"))
        blk.targets["CreateMonWithEVSpreadNatureOTID"] = "fh_CreateMonWithEVSpreadNatureOTID"
        blk.info = {"model": "Elite Redux FacilityMon (16 bytes: species, moves, u16 item index, evSpread, nature, u16 "
                             "ability slot): own table fh_mons (%d sets) and fh_items (%d of the hack's + %d pool items); "
                             "pool sets carry evSpread bit 7, CreateMonWithEVSpreadNatureOTID (wrapped) gives them IVs 31 "
                             "and EVs 255 per stat" % (fm_n, hi_n, len(items)),
                    "not_covered": "Frontier Brain sets and Pike/Pyramid wild sets keep the hack's own data"}

    # ------------------------------------------------ PIECES (returning legendaries)
    def pieces(self):
        import x3pieces
        return x3pieces.build(self)

    # ------------------------------------------------ CHOICES (lane K1)
    def choices(self):
        import k1choices
        blk = h3.Block("CHOICES")
        blk.defs.update(self.common())
        blk.raw_sites = []
        if self.key == "elite-redux":
            blk.defs["A_GetStarterPokemon"] = "0x%08Xu" % self.a["GetStarterPokemon"]
        c = k1choices.Choices(self)
        blk.asm += c.build(self.a.get("GetStarterPokemon"))
        for s in c.sites:
            if s["kind"] == "script":
                blk.script_sites.append({"off": s["off"], "len": s["len"], "label": s["label"], "pre": s["pre"],
                                         "what": s["what"]})
            elif s["kind"] == "ptr":
                blk.ptr_sites.append({"off": s["off"], "label": s["label"], "what": s["what"], "script": True})
            else:
                blk.raw_sites.append(s)
        blk.info = {"events": c.events, "rule": "optional and quiet (owner answers 5, 18, 18b): nothing forced, the "
                    "rival's team unchanged; gifts use the hack's own give bytes; no room -> the game's own text "
                    "(0x%08X)" % c.noroom, "shapes": "BALLS / OFFER (k1choices.py)"}
        return blk


def hook_site16(rom, name, addr):
    """lane H3's hook_site for a 16/18-byte hook that keeps r0-r3: push {r3}; ldr r3,=target; mov ip,r3; pop {r3};
    bx ip (ip is the AAPCS scratch register at a call boundary)."""
    import re as _re
    A = addr & ~1
    need = 16 if A % 4 == 0 else 18
    tramp, n = [], 0
    for ins in h3.disasm_thumb(rom, A, 24):
        if n >= need:
            break
        m, o = ins["m"], ins["o"]
        if m in ("bl", "blx", "bx") or _re.match(r"^b(eq|ne|cs|cc|mi|pl|vs|vc|hi|ls|ge|lt|gt|le|al|\.n|\.w)?$", m) or \
                "pc" in o.split(",")[0] or "[pc" in o or ("add" in m and "pc" in o):
            raise H3Error("%s: %s %s in the displaced prologue" % (name, m, o))
        tramp += ["\t.hword 0x%04X  @ %s %s" % (h, m, o) for h in ins["h"]]
        n += 2 * len(ins["h"])
    return {"name": name, "addr": A, "len": n, "kind": "wrap16", "tramp": tramp}


def hook_bytes16(addr, target, n):
    if addr % 4 == 0:
        b = struct.pack("<6HI", 0xB408, 0x4B02, 0x469C, 0xBC08, 0x4760, 0x46C0, target | 1)
    else:
        b = struct.pack("<7HI", 0xB408, 0x4B02, 0x469C, 0xBC08, 0x4760, 0x46C0, 0x46C0, target | 1)
    return b + b"\xc0\x46" * ((n - len(b)) // 2)


def compile_block(hk, blk, base, build_dir):
    d = os.path.join(build_dir, hk.key, blk.name)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "game.h"), "w").write("/* generated by x3.py */\n" + "".join(
        "#define %s %s\n" % (k, v) for k, v in sorted(blk.defs.items())))
    live = getattr(blk, "live", False)
    mk = LC.MARKER_LIVE[blk.name] if live else MARKER[blk.name]
    s = ["\t.syntax unified", "\t.thumb", "\t.section .marker,\"a\"",
         "\t.ascii \"%s\"" % mk.decode().replace("\0", "\\0"), "\t.section .text.hooks,\"ax\"", "\t.align 2"]
    for r in range(8):
        s += ["\t.global _call_via_r%d" % r, "\t.thumb_func", "_call_via_r%d:" % r, "\tbx r%d" % r, "\tnop"]
    for h in blk.hooks:
        if h["kind"] not in ("wrap", "wrap16"):
            continue
        if blk.name == "PIECES":
            h = dict(h, name="PcHook")
        ret = h["addr"] + h["len"]
        s += ["\t.align 2", "\t.global orig_%s" % h["name"], "\t.thumb_func", "orig_%s:" % h["name"]] + h["tramp"] + [
            "\tpush {r0, r1}", "\tldr r0, =0x%08X" % (ret | 1), "\tstr r0, [sp, #4]", "\tpop {r0, pc}", "\t.pool"]
    s += ["\t.section .rodata.blockdata,\"a\""] + blk.asm
    if live:
        s += LC.lg_asm(hk.key)
    open(os.path.join(d, "hooks.s"), "w").write("\n".join(s) + "\n")
    open(os.path.join(d, "link.ld"), "w").write(
        "SECTIONS {\n . = 0x%08X;\n .text : { KEEP(*(.marker)) *(.text*) *(.rodata*) }\n" % (GBA + base) +
        (" . = 0x%08X;\n .lg : { KEEP(*(.lg)) }\n" % (GBA + blk.lg_base) if live else "") +
        " .bad : { *(.data*) *(.bss*) *(COMMON) }\n /DISCARD/ : { *(.comment) *(.ARM.attributes) *(.note*) }\n}\n")
    bdef = {"REMATCH": "BLOCK_REMATCH", "FACILITY255": "BLOCK_F255", "FACILITYHACKMONS": "BLOCK_FH",
            "PIECES": "BLOCK_PIECES", "CHOICES": "BLOCK_CHOICES"}[blk.name]
    h3.run(["arm-none-eabi-gcc", "-c", "-mthumb", "-mcpu=arm7tdmi", "-Os", "-ffreestanding", "-fno-builtin", "-nostdlib",
            "-fno-common", "-fno-pic", "-Wall", "-Werror", "-Wno-unused-function", "-D" + bdef, "-I", d] +
           (["-DLIVE", "-fno-tree-loop-distribute-patterns"] if live else []) +
           [os.path.join(ROOT, "src", "blocks_k1.c"), "-o", os.path.join(d, "blocks.o")])
    h3.run(["arm-none-eabi-as", "-mthumb", "-mcpu=arm7tdmi", os.path.join(d, "hooks.s"), "-o", os.path.join(d, "hooks.o")])
    h3.run(["arm-none-eabi-ld", "-T", os.path.join(d, "link.ld"), "-o", os.path.join(d, "block.elf"),
            os.path.join(d, "blocks.o"), os.path.join(d, "hooks.o")])
    for line in h3.run(["arm-none-eabi-objdump", "-h", os.path.join(d, "block.elf")]).splitlines():
        p = line.split()
        if len(p) > 3 and p[1] == ".bad" and int(p[2], 16):
            raise H3Error("%s %s: writable data in the block" % (hk.key, blk.name))
    h3.run(["arm-none-eabi-objcopy", "-O", "binary", "-j", ".text", os.path.join(d, "block.elf"), os.path.join(d, "block.bin")])
    blob = open(os.path.join(d, "block.bin"), "rb").read()
    blk.lg = None
    if live:
        h3.run(["arm-none-eabi-objcopy", "-O", "binary", "-j", ".lg", os.path.join(d, "block.elf"), os.path.join(d, "block.lg.bin")])
        blk.lg = open(os.path.join(d, "block.lg.bin"), "rb").read()
        if not LC.lg_check(hk.key, blk.lg):
            raise H3Error("%s %s: .lg is not the blob + table" % (hk.key, blk.name))
    if len(blob) > SIZE[blk.name]:
        raise H3Error("%s %s: %d bytes, region holds %d" % (hk.key, blk.name, len(blob), SIZE[blk.name]))
    syms = {}
    for line in h3.run(["arm-none-eabi-nm", os.path.join(d, "block.elf")]).splitlines():
        p = line.split()
        if len(p) == 3:
            syms[p[2]] = int(p[0], 16)
    open(os.path.join(d, "block.dis"), "w").write(h3.run(["arm-none-eabi-objdump", "-d", "-j", ".text", os.path.join(d, "block.elf")]))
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
        if h["kind"] == "wrap16":
            post = hook_bytes16(h["addr"], syms[blk.targets[h["name"]]], h["len"])
        else:
            post = h3.hook_bytes(h["addr"], syms[blk.targets[h["name"]]])
        o = h["addr"] - GBA
        sites.append({"off": o, "pre": rom[o:o + len(post)], "post": post, "kind": "hook",
                      "what": "%s entry -> %s (%s)" % (h["name"], blk.targets[h["name"]],
                                                     "replaced whole" if h["kind"] == "replace" else "wrapped")})
    for s in blk.script_sites:
        post = b"\x05" + struct.pack("<I", syms[s["label"]]) + b"\x00" * (s["len"] - 5)
        sites.append({"off": s["off"], "pre": s["pre"], "post": post, "what": s["what"], "kind": "script"})
    for s in blk.ptr_sites:
        sites.append({"off": s["off"], "pre": rom[s["off"]:s["off"] + 4],
                      "post": struct.pack("<I", syms[s["label"]] | (1 if s.get("thumb") else 0)),
                      "what": s["what"], "kind": "script" if s.get("script") else "literal"})
    for s in getattr(blk, "raw_sites", []):
        sites.append({"off": s["off"], "pre": s["pre"], "post": s["post"], "what": s["what"], "kind": "script"})
    for lab in ("rm_begin", "rm_won", "rm_clear", "ch_er_starter"):
        if lab in syms and struct.pack("<I", syms[lab] | 1) not in blob:
            raise H3Error("callnative %s not stored with the Thumb bit" % lab)
    if hk.unnerf:
        for s in sites:
            if hk.unnerf[s["off"]:s["off"] + len(s["post"])] != (s["pre"] if s["kind"] != "region" else b"\xff" * len(s["post"])):
                raise H3Error("%s %s: site 0x%X differs in the Un-Nerf build" % (hk.key, blk.name, s["off"]))
    return {"base": base, "size": len(blob), "sha1": h3.sha1(blob), "sites": sites,
            "syms": {k: "0x%08X" % v for k, v in syms.items() if not k.startswith(("_call_via", "rm_s"))}}


apply_sites = h3.apply_sites
sha1 = h3.sha1


def build_hack(key, gen_dir, build_dir):
    hk = Hack(key, gen_dir)
    blocks = PLAN[key]
    roms = [hk.rom] + ([hk.unnerf] if hk.unnerf else [])
    regs = top_regions(roms, [SIZE[b] for b in blocks], h1_ranges(key))
    lgb = {}
    if any(MODES[b] == "LIVE" for b in LC.LIVE_BLOCKS):
        # lane K3: the LIVE data (blob + table) below every K1 region and lane H1's (SoulGold: h1fix) LEVEL255/EVTOTAL
        av = list(h1_ranges(key)) + h1_ranges32(key) + [(r - 0x1000, r + SIZE[b] + 0x1000) for b, r in zip(blocks, regs)]
        for b in LC.LIVE_BLOCKS:
            o = LC.find_region(roms, LC.lg_size(key), av, key)
            lgb[b] = o
            av.append((o - 0x1000, o + LC.lg_size(key) + 0x1000))
    out = {}
    for b, base in zip(blocks, regs):
        blk = {"REMATCH": hk.rematch, "FACILITY255": hk.f255, "FACILITYHACKMONS": hk.fh, "PIECES": hk.pieces,
               "CHOICES": hk.choices}[b]()
        blk.lg_base = lgb.get(b)
        r = finish(hk, blk, base, build_dir)
        r["info"] = blk.info
        r["region"] = "0x%06X-0x%06X" % (base, base + SIZE[b])
        if getattr(blk, "live", False):
            r["lg_region"] = "0x%06X-0x%06X (livegen.bin + tables/%s.lgt)" % (blk.lg_base, blk.lg_base + LC.lg_size(key), key)
        r["stray_words_into_region"] = STRAY.get(base, 0)
        out[b] = r
    allr = sorted((s["off"], s["off"] + len(s["post"]), b) for b in out for s in out[b]["sites"])
    for (a1, b1, n1), (a2, b2, n2) in zip(allr, allr[1:]):
        if a2 < b1:
            raise H3Error("%s: %s and %s share bytes at 0x%X" % (key, n1, n2, a2))
    for lo, hi in h1_ranges(key):
        for a1, b1, n1 in allr:
            if a1 < hi - 0x1000 and lo + 0x1000 < b1:
                raise H3Error("%s: %s touches H1's LEVEL255/EVTOTAL bytes at 0x%X" % (key, n1, lo + 0x1000))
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
            if chosen:
                caps.wr(os.path.join(od, os.path.basename(hk.h["plain"])[:-4] + " [X3].gba"), rom)
            rep = {"hack": key, "plainSha1": sha1(hk.rom), "blocks": [b for b in BLOCK_ORDER if b in want and b in out],
                   "modes": dict(MODES),
                   "resultSha1": sha1(rom), "identity": rom == hk.rom, "addresses": hk.addr,
                   "blocks_detail": {b: {"region": out[b]["region"], "size": out[b]["size"], "sha1": out[b]["sha1"],
                                         "info": out[b]["info"], "syms": out[b]["syms"],
                                         "sites": [{"off": "0x%06X" % s["off"], "len": len(s["post"]), "what": s["what"],
                                                    "kind": s["kind"]} for s in out[b]["sites"]]} for b in out}}
            caps.wr(os.path.join(od, "x3-report.json"), (json.dumps(rep, indent=1) + "\n").encode())
            print("%s %s OK %s" % (key, "+".join(rep["blocks"]) or "none", rep["resultSha1"][:8]))
        except (H3Error, RuntimeError, KeyError) as e:
            print("%s REFUSED: %r" % (key, e), file=sys.stderr)
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
