"""UNTESTED DRAFT (2026-12-02, lane P2-heart-soul-dome-factory). Heart & Soul 2.0.6 FACILITYHACKMONS LIVE: the Battle
Dome and the Battle Factory generated on the fly (lane Z3's design for retail Emerald, carried to the hack). Called
by k1.py's fh() for the LIVE variant only; POOL and every other block are untouched.

Everything used is shown here or in the two tools it reads:
  out/p2-offsets.json  save offsets, struct layouts, constants compiled from the hack's source at Release-v2.0.6
  out/p2-ewram.json    the cache range, shown free from the ROM's own code (the release ELF does not match the ROM)
Addresses are the refsym pass's (anchors / unique+callgraph / table); each is re-checked against the ROM below
(dispatcher tables, literal owners, call sites) and the build refuses when a check fails."""
import bisect
import gzip
import json
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
P2ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(P2ROOT, "out")
REFSYM = "/home/gyarados/AI/is2l-cloud/v104-draft/hack-unnerf/refsym/heart-and-soul-2.0.6.json.gz"
GBA = 0x08000000
HACKS = ("heart-and-soul",)
LC_BASE, LC_N, BRAIN_ID, FAC_ID0 = 0x0203E000, 120, 48, 56
LC_SIZE = 48 + LC_N * 36 + LC_N * 8 + 120
A = {"CallBattleDomeFunction": 0x0806E9B0, "CallBattleFactoryFunction": 0x08072BE8, "GetFactoryMonId": 0x0807219C,
     "DoBattleFactorySelectScreen": 0x08077D64, "DoBattleFactorySwapScreen": 0x08077D80,
     "GetFrontierBrainMonSpecies": 0x0815A3A8, "GetFrontierBrainMonMove": 0x0815A3E0,
     "GetFrontierBrainMonNature": 0x0815A424, "GetFrontierBrainMonEvs": 0x0815A460,
     "CreateFrontierBrainPokemon": 0x0815AEB4, "GetDomeTrainerSelectedMons": 0x0806E9D0,
     "TrainerIdToDomeTournamentId": 0x0806EAE4, "ZeroEnemyPartyMons": 0x081BFA78, "CreateFacilityMon": 0x08077E84,
     "gSaveBlock2Ptr": 0x030041D4, "sBattleDomeFunctions": 0x0846D6FC, "sBattleFactoryFunctions": 0x0846F900,
     "InitDomeTrainers": 0x0806A4E8, "InitRandomTourneyTreeResults": 0x0806B830,
     "GenerateInitialRentalMons": 0x080729F0, "SetFacilityPtrsGetLevel": 0x0815A7F4}
# literal &gBattleFrontierMons -> the cache: (ROM offset, the function whose code loads it, why it is Dome/Factory only)
LITS = [(0x068904, "SetFacilityTrainerAndMonPtrs", "Dome: BATTLE_DOME_FUNC_SET_TRAINERS"),
        (0x068F5C, "BufferLastDomeWinnerName", "Dome: SetFacilityTrainerAndMonPtrs inlined"),
        (0x0691B8, "ShowPreviousDomeTourneyTree", "Dome: SetFacilityTrainerAndMonPtrs inlined"),
        (0x071F70, "RestorePlayerPartyHeldItems", "Factory (tent branch has its own literal)"),
        (0x07204C, "GetOpponentMostCommonMonType", "Factory hint"),
        (0x0724E0, "SetPlayerAndOpponentParties", "Factory (tent branch has its own literal)"),
        (0x0725C0, "SetRentalsToOpponentParty", "Factory (tent branch has its own literal)"),
        (0x0729C4, "GetOpponentBattleStyle", "Factory hint"),
        (0x072BE4, "GenerateInitialRentalMons", "Factory rentals"),
        (0x075714, "CB2_InitSelectScreen", "Factory select screen: CreateFrontierFactorySelectableMons inlined "
                                            "(CreateSlateportTentSelectableMons loads gSlateportBattleTentMons)")]
_SYMS = None


def syms():
    global _SYMS
    if _SYMS is None:
        _SYMS = json.load(gzip.open(REFSYM))["symbols"]
    return _SYMS


def fn_range(name):
    v = syms()[name]
    a = int(v["addr"], 16) & ~1
    return a, a + int(v["size"]), v.get("conf")


def ldrs_of(rom, lit_off):
    """addresses of every Thumb `ldr rX, [pc, #imm]` that loads the literal word at ROM offset lit_off"""
    out = []
    for p in range(max(0, lit_off - 1020) & ~1, lit_off, 2):
        h = struct.unpack_from("<H", rom, p)[0]
        if (h & 0xF800) == 0x4800 and ((p + 4) & ~3) + (h & 0xFF) * 4 == lit_off:
            out.append(GBA + p)
    return out


def bl_target(rom, p):
    h1, h2 = struct.unpack_from("<HH", rom, p)
    if (h1 & 0xF800) != 0xF000 or (h2 & 0xF800) != 0xF800:
        return None
    off = ((h1 & 0x7FF) << 12) | ((h2 & 0x7FF) << 1)
    if off & 0x400000:
        off -= 0x800000
    return GBA + p + 4 + off


def hook_site_bl(rom, name, addr):
    """lane H3's 8/10-byte wrap hook site, where a `bl` inside the displaced prologue is carried into the trampoline as a
    long call (ldr r3, =target; bl _call_via_r3). Only for functions whose arguments are in r0-r2 and that have not
    written r3 before that bl (checked), so r3 holds nothing the function uses."""
    import re
    import h3
    A_ = addr & ~1
    need = 8 if A_ % 4 == 0 else 10
    tramp, n, wrote_r3 = [], 0, False
    for ins in h3.disasm_thumb(rom, A_, 12):
        if n >= need:
            break
        m, o = ins["m"], ins["o"]
        dst = o.split(",")[0].strip()
        if m == "bl":
            if wrote_r3:
                raise h3.H3Error("%s: r3 written before the displaced bl" % name)
            t = int(o.split()[0], 16)
            tramp += ["\tldr r3, =0x%08X" % (t | 1), "\tbl _call_via_r3"]
        elif m in ("blx", "bx") or re.match(r"^b(eq|ne|cs|cc|mi|pl|vs|vc|hi|ls|ge|lt|gt|le|al|\.n|\.w)?$", m) \
                or "pc" in dst:
            raise h3.H3Error("%s: %s %s in the displaced prologue" % (name, m, o))
        elif "[pc" in o:
            mm = re.match(r"(r\d), \[pc, #(\d+)\]", o)
            if m != "ldr" or not mm:
                raise h3.H3Error("%s: pc-relative %s %s" % (name, m, o))
            lit = ((ins["a"] + 4) & ~3) + int(mm.group(2))
            tramp.append("\tldr %s, =0x%08X" % (mm.group(1), struct.unpack_from("<I", rom, lit - GBA)[0]))
        elif m.startswith("add") and "pc" in o:
            raise h3.H3Error("%s: pc-relative add" % name)
        else:
            tramp += ["\t.hword 0x%04X  @ %s %s" % (h, m, o) for h in ins["h"]]
        if dst == "r3" or (m.startswith("push") is False and m.startswith("pop") and "r3" in o):
            wrote_r3 = True
        n += 2 * len(ins["h"])
    return {"name": name, "addr": A_, "len": n, "kind": "wrap", "tramp": tramp}


def add(hk, blk):
    import h3
    rom = hk.rom
    off = json.load(open(os.path.join(OUT, "p2-offsets.json")))
    ew = json.load(open(os.path.join(OUT, "p2-ewram.json")))
    err = []
    if not off.get("layout_ok") or off.get("git_tag") != "Release-v2.0.6":
        err.append("p2-offsets.json: layout check failed or not the Release-v2.0.6 tree")
    if not ew.get("pass") or ew.get("cache") != "0x%08X-0x%08X" % (LC_BASE, LC_BASE + LC_SIZE):
        err.append("p2-ewram.json: the cache range was not shown free (%s)" % ew.get("cache"))
    rd = lambda a: struct.unpack_from("<I", rom, a - GBA)[0]  # noqa: E731
    checks = []

    def ok(what, cond):
        checks.append([what, bool(cond)])
        if not cond:
            err.append(what)

    for name, a in A.items():
        if not name.startswith(("g", "s")):
            v = syms().get(name)
            ok("%s 0x%08X = refsym %s (%s)" % (name, a, v and v.get("addr"), v and v.get("conf")),
               v and int(v["addr"], 16) & ~1 == a)
    dt, ft = A["sBattleDomeFunctions"], A["sBattleFactoryFunctions"]
    ok("sBattleDomeFunctions[%d] = InitRandomTourneyTreeResults" % off["c_BATTLE_DOME_FUNC_INIT_RESULTS_TREE"],
       rd(dt + 4 * off["c_BATTLE_DOME_FUNC_INIT_RESULTS_TREE"]) == A["InitRandomTourneyTreeResults"] | 1)
    ok("sBattleDomeFunctions[%d] = InitDomeTrainers" % off["c_BATTLE_DOME_FUNC_INIT_TRAINERS"],
       rd(dt + 4 * off["c_BATTLE_DOME_FUNC_INIT_TRAINERS"]) == A["InitDomeTrainers"] | 1)
    ok("sBattleDomeFunctions[15] = SetFacilityTrainerAndMonPtrs (BATTLE_DOME_FUNC_SET_TRAINERS)",
       rd(dt + 4 * 15) == fn_range("SetFacilityTrainerAndMonPtrs")[0] | 1)
    ok("sBattleFactoryFunctions[%d] = GenerateInitialRentalMons" % off["c_BATTLE_FACTORY_FUNC_GENERATE_RENTAL_MONS"],
       rd(ft + 4 * off["c_BATTLE_FACTORY_FUNC_GENERATE_RENTAL_MONS"]) == A["GenerateInitialRentalMons"] | 1)
    for disp, tab in (("CallBattleDomeFunction", dt), ("CallBattleFactoryFunction", ft)):
        a = A[disp] - GBA
        h = struct.unpack_from("<16H", rom, a)
        ldr_imm = [((x >> 6) & 31) * 4 for x in h if (x & 0xF800) == 0x6800 and (x & 7) == ((x >> 3) & 7)]
        ok("%s loads its function table 0x%08X (literal base + the ldr's offset)" % (disp, tab),
           any(rd(GBA + q) + i == tab for q in range(a, a + 0x40, 4) for i in ldr_imm))
    calls = {}
    for p in range(0, 0x200000, 2):
        t = bl_target(rom, p)
        if t in (A["GetFactoryMonId"], A["CreateFrontierBrainPokemon"], A["GetFrontierBrainMonSpecies"]):
            calls.setdefault(t, []).append(GBA + p)
    ok("GetFactoryMonId has the source's 4 call sites (GenerateOpponentMons, GenerateInitialRentalMons x2, "
       "FillFactoryBrainParty): %d" % len(calls.get(A["GetFactoryMonId"], [])), len(calls.get(A["GetFactoryMonId"], [])) == 4)
    ok("GetFrontierBrainMonSpecies is called only from InitDomeTrainers",
       all(fn_range("InitDomeTrainers")[0] <= c < fn_range("InitDomeTrainers")[1]
           for c in calls.get(A["GetFrontierBrainMonSpecies"], [])) and calls.get(A["GetFrontierBrainMonSpecies"]))
    lit_rows = []
    fm = hk.a["gBattleFrontierMons"]
    for o, fn, why in LITS:
        lo, hi, conf = fn_range(fn)
        ld = ldrs_of(rom, o)
        ok("literal 0x%06X holds &gBattleFrontierMons" % o, rd(GBA + o) == fm)
        ok("literal 0x%06X is loaded only by code inside %s 0x%08X-0x%08X (%s)" % (o, fn, lo, hi, conf),
           ld and all(lo <= x < hi for x in ld))
        lit_rows.append({"off": "0x%06X" % o, "function": fn, "ldr": ["0x%08X" % x for x in ld], "why": why})
    tm = bytearray(rom[fm - GBA:fm - GBA + off["s_TrainerMon"]])
    tm[0:12] = b"\0" * 12
    tm[off["m_lvl"]] = 0
    tm[29] &= off["tm_nature_mask_byte"]
    lit_set = {o for o, _, _ in LITS}
    n = 0
    for s in blk.ptr_sites:
        if s["off"] in lit_set:
            s["label"] = "p2_mons"
            s["what"] = "literal &gBattleFrontierMons -> the Dome/Factory set cache 0x%08X (lane P2)" % (LC_BASE + 48)
            n += 1
    ok("all %d Dome/Factory literals are among the block's repointed literals" % len(LITS), n == len(LITS))
    if err:
        raise h3.H3Error("P2 Dome/Factory: " + "; ".join(err))
    d = blk.defs
    d.update({"P2_DF": "1", "LC_BASE": "0x%08Xu" % LC_BASE, "LC_N": str(LC_N), "LC_SIZE": str(LC_SIZE),
              "BRAIN_ID": "%du" % BRAIN_ID, "FAC_ID0": "%du" % FAC_ID0,
              "TM_SIZE": str(off["s_TrainerMon"]), "TM_EV": str(off["m_ev"]), "TM_IV": str(off["m_iv"]),
              "TM_MOVES": str(off["m_moves"]), "TM_SPECIES": str(off["m_species"]), "TM_ITEM": str(off["m_heldItem"]),
              "TM_ABILITY": str(off["m_ability"]), "TM_FRIEND": str(off["m_friendship"]), "TM_NATURE": "29",
              "TM_NATMASK": str(off["tm_nature_mask_byte"]),
              "SI_STRIDE": str(off["s_SpeciesInfo"]), "SI_ABIL": str(off["t_abilities"]), "SI_COUNT": str(hk.cfg["sp_count"]),
              "SB_LVLMODE": "0x%X" % off["lvlMode_byte"], "LVL_SHIFT": str(off["lvlMode_shift"]),
              "LVL_TENT": str(off["c_FRONTIER_LVL_TENT"]), "SB_DOMELVL": "0x%X" % off["o_domeLvlMode"],
              "SB_DOMETR": "0x%X" % off["o_domeTrainers"], "DT_STRIDE": str(off["d_size"]),
              "SB_DOMEMONS": "0x%X" % off["o_domeMonIds"], "SB_DSEED0": "0x%X" % off["o_unused_DC4"],
              "SB_DSEED2": "0x%X" % off["o_unused_EFA"], "SB_DSEED3": "0x%X" % off["o_unused_EFB"],
              "SB_FSEED0": "0x%X" % off["pads"]["pad before pikeHeldItemsBackup"],
              "SB_FSEED1": "0x%X" % off["pads"]["pad before pyramidBag"],
              "SB_FSEED2": "0x%X" % off["pads"]["pad before verdanturfTentPrize"],
              "SB_FCOUNT": "0x%X" % off["o_domeUnused"], "RENTAL_OFS": "0x%X" % off["o_rentalMons"],
              "RENTAL_SIZE": str(off["s_RentalMon"]),
              "TRAINER_FRONTIER_BRAIN": "%du" % off["c_TRAINER_FRONTIER_BRAIN"],
              "TRAINER_PLAYER": "%du" % off["c_TRAINER_PLAYER"], "FAC_DOME": "%du" % off["c_FRONTIER_FACILITY_DOME"],
              "FAC_FACTORY": "%du" % off["c_FRONTIER_FACILITY_FACTORY"],
              "VAR_FRONTIER_FACILITY": "0x%04X" % off["c_VAR_FRONTIER_FACILITY"],
              "DOME_FN_RESULTS": "%du" % off["c_BATTLE_DOME_FUNC_INIT_RESULTS_TREE"],
              "DOME_FN_TRAINERS": "%du" % off["c_BATTLE_DOME_FUNC_INIT_TRAINERS"],
              "FACTORY_FN_GENERATE": "%du" % off["c_BATTLE_FACTORY_FUNC_GENERATE_RENTAL_MONS"],
              "MOVE_FRUSTRATION": "%du" % off["c_MOVE_FRUSTRATION"], "BRAIN_OTID": "%du" % off["frontier_brain_otid"],
              "A_gSpeciesInfo": "0x%08Xu" % hk.cfg["sp_base"], "A_gSpecialVar_0x8004": "0x%08Xu" % hk.a["gSpecialVar_0x8004"]})
    for k in ("GetDomeTrainerSelectedMons", "TrainerIdToDomeTournamentId", "ZeroEnemyPartyMons", "CreateFacilityMon",
              "gSaveBlock2Ptr", "SetFacilityPtrsGetLevel"):
        d["A_" + k] = "0x%08Xu" % A[k]
    if int(d["VAR_FRONTIER_BATTLE_MODE"], 16) != off["c_VAR_FRONTIER_BATTLE_MODE"]:
        raise h3.H3Error("P2: VAR_FRONTIER_BATTLE_MODE differs from the source")
    hooks = ["CallBattleDomeFunction", "CallBattleFactoryFunction", "GetFactoryMonId", "GetFrontierBrainMonSpecies",
             "GetFrontierBrainMonMove", "GetFrontierBrainMonNature", "GetFrontierBrainMonEvs", "CreateFrontierBrainPokemon"]
    screens = []
    for nm in ("DoBattleFactorySelectScreen", "DoBattleFactorySwapScreen"):
        try:
            blk.hooks.append(h3.hook_site(rom, nm, A[nm], "wrap"))
            blk.targets[nm] = "fh_" + nm
            screens.append(nm)
        except h3.H3Error as e:
            screens.append("%s not hooked (%s): the dispatcher wrapper covers it" % (nm, e))
    if all(" " not in s for s in screens):
        d["P2_SCREENS"] = "1"
    else:
        for nm in ("DoBattleFactorySelectScreen", "DoBattleFactorySwapScreen"):
            blk.hooks = [h for h in blk.hooks if h["name"] != nm]
            blk.targets.pop(nm, None)
    bl_carried = []
    for nm in hooks:
        try:
            blk.hooks.append(h3.hook_site(rom, nm, A[nm], "wrap"))
        except h3.H3Error:
            blk.hooks.append(hook_site_bl(rom, nm, A[nm]))
            bl_carried.append(nm)
        blk.targets[nm] = "fh_" + nm
    blk.asm += h3.asm_bytes("p2_tmpl", bytes(tm), 2)
    blk.asm += ["\t.global p2_mons", "\t.set p2_mons, 0x%08X" % (LC_BASE + 48)]
    blk.info["p2_dome_factory"] = {
        "lane": "P2 (lane Z3's design, Heart & Soul 2.0.6)",
        "model": ("LIVE Dome and Factory: every set id they use is a slot of a RAM cache at 0x%08X-0x%08X (ids 0-47 "
                  "Dome, trainer slot i = ids 3i..3i+2, one 3-member generator call per trainer; 48-50 Tucker; %d-%d "
                  "Factory, every GetFactoryMonId call, counter mod 64); sets are 36-byte TrainerMon records (EVs from "
                  "the generator in the cache, IVs 31, the species' own ability for the generator's slot, nature, "
                  "item, moves); seed = challenge seed ^ (first id * 0x9E3779B9)" % (LC_BASE, LC_BASE + LC_SIZE,
                                                                                     FAC_ID0, LC_N - 1)),
        "dome": ("post-draw substitution: GetRandomFrontierMonFromSet is inlined into InitDomeTrainers and "
                 "InitRandomTourneyTreeResults, so the draw (dispatcher functions %d and %d) runs on the routed table "
                 "and every drawn non-player, non-Brain domeMonIds[i][j] becomes 3i+j; the hack's tourney seeding is "
                 "computed during the draw from the drawn sets" % (off["c_BATTLE_DOME_FUNC_INIT_TRAINERS"],
                                                                    off["c_BATTLE_DOME_FUNC_INIT_RESULTS_TREE"])),
        "saved_bytes": {"dome_seed": ["unused_DC4 0x%X (u16)" % off["o_unused_DC4"], "unused_EFA 0x%X" % off["o_unused_EFA"],
                                      "unused_EFB 0x%X" % off["o_unused_EFB"]],
                        "factory_seed": ["pad 0x%X" % v for v in off["pads"].values()],
                        "factory_counter": "domeUnused 0x%X" % off["o_domeUnused"],
                        "named_only_in": off["spare_field_users"]},
        "hooks": hooks + [s for s in screens if " " not in s], "screens": screens,
        "hooks_with_bl_carried": bl_carried,
        "shared_setter": "SetFacilityPtrsGetLevel (lane K3's wrap) now also gives the Dome and the Factory the cache "
                         "(solo, not the Slateport tent); multis keep the hack's table as before",
        "literals": lit_rows, "template": "the hack's own gBattleFrontierMons[0] (ball, tera, tags bytes); nickname, "
                                         "ev, level, gender and shiny cleared", "checks": checks,
        "ewram": {k: ew[k] for k in ("cache", "ewram_used_end", "free", "highest_code_literal", "object_there")},
        "not_touched": "Slateport Battle Tent; Tower/Palace/Arena/Pike/Pyramid (lane K3's battle-start wrapper); multis"}
    blk.info["live_model"] = blk.info["live_model"].replace(
        "Dome and Factory keep the pool sets (lane W2's owner question).",
        "Dome and Factory: generated on the fly when the facility picks them, cached and saved by seed (lane P2).")
    return blk
