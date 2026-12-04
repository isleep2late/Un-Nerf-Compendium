#!/usr/bin/env python3
"""Round 7, lane D1-gen1: REMATCH block for English Red/Blue/Yellow.

Edits the c7rematch copies of the round 6 trees (oak/en-rby/c7rematch/pokered,
pokeyellow), builds the four variants (neither, level, rematch, both) and
keeps the ROMs in c7rematch/roms/<variant>/.  Run through slot2.sh.
"""
import json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c7lib as C

import importlib.util
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[1])))
_spec = importlib.util.spec_from_file_location("cfg", sys.argv[1])
CFG = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(CFG)
B = CFG.B
JS = C.WORK + "/rematch/out"
LOG = B + "/build.log"
L255ROMS = CFG.L255ROMS
TREES = CFG.TREES
_UNUSED_EN_TREES = {
    "pokered": {"targets": ["pokered.gbc", "pokeblue.gbc"], "json": {"pokered": "red", "pokeblue": "blue"},
                "neither_expect": {"pokered": "ffb93427ff73c42732b4d1b55c5f43a4e2d87658",
                                   "pokeblue": "8cf3b30f569de47b7364a0916680ed126d566df3"}},
    "pokeyellow": {"targets": ["pokeyellow.gbc"], "json": {"pokeyellow": "yellow"},
                   "neither_expect": {"pokeyellow": "bf24678b7198b9141d67be4252d05c74b52a80b0"}},
}
SWITCH_TEXT = """
; ---------------------------------------------------------------------------
; UNC REMATCH (round 7): post-Champion rematches with every Gym Leader, the
; Elite Four and the Champion; generated hacked teams (rematch/out/<game>.json),
; level ladder 100,100,150,200,250,255 (above 100 only with UNC_LEVEL255),
; the leader's TM again on every win. Ladder and N: engine/unc_rematch_core.asm.
; Comment the next line out to build without it.
DEF UNC_REMATCH EQU 1
"""


LGTOOLS = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/w1live-q15b/lg"
LGTABLES = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/livegen-q15/tables"
LIVE_SIZE = getattr(CFG, "LIVE_SIZE", 0x2800)
LIVE_SWITCH_TEXT = """; Sub-switch of REMATCH (lane W1): LIVE = each rematch team is generated in
; the game at battle start (rematch/livegen); comment the next line out for
; POOL (the baked round 7 teams).
DEF UNC_REMATCH_LIVE EQU 1
"""


def edit_tree(t):
    T = B + "/" + t
    sw = T + "/" + CFG.SWITCH
    if "UNC REMATCH (round 7)" not in open(sw).read():
        C.append_once(sw, SWITCH_TEXT)
    C.wrap(T + "/engine/battle/read_trainer_party.asm",
           "; don't change any moves in a link battle\n\tld a, [wLinkState]\n\tand a\n\tret nz\n",
           "\tcall UncRematchReadTrainerStub\n\tnop\n\tnop\n")
    C.wrap(T + "/engine/battle/trainer_ai.asm",
           "\tld hl, TrainerClassMoveChoiceModifications\n",
           "\tcall UncRematchAIStub\n", after=".noMoveDisabled")
    C.wrap(T + "/engine/battle/core.asm", "\tld hl, wEnemyMonLevel\n",
           "\tcall UncRematchEnemyMonStub\n", after="\nLoadEnemyMonData:")
    C.wrap(T + "/engine/battle/core.asm", "\tld hl, MoneyForWinningText\n",
           "\tcall UncRematchVictoryStub\n", after="\nTrainerBattleVictory:")
    C.wrap(T + "/engine/battle/core.asm", "\tld [%s], a\n" % CFG.CUR_SPECIES,
           "\tcall UncRematchCritStub\n", after="\nCriticalHitTest:")
    files = CFG.LEADER_FILES
    for i, lab in enumerate(CFG.LEADER_TEXTS):
        C.swap_textptr(T + "/scripts/%s.asm" % files[lab], lab, "UncRematchStub_%d" % i)
        C.export_label(T + "/scripts/%s.asm" % files[lab], lab)
    for src, dst in (("unc_rematch_core.asm", "engine/unc_rematch_core.asm"),
                     (CFG.TREE_ASM, "engine/unc_rematch_tree.asm"),
                     ("unc_rematch_stubs.asm", "engine/unc_rematch_stubs.asm"),
                     ("unc_level255_balance.asm", "engine/unc_level255_balance.asm")):
        shutil.copy(C.TOOLS + "/" + src, T + "/" + dst)
    if hasattr(CFG, "prepare"):
        CFG.prepare(T)
    for fn, lab in getattr(CFG, "EXPORT_EXTRA", []):
        C.export_label(T + "/scripts/%s.asm" % fn, lab)
    for src, dst in getattr(CFG, "EXTRA_FILES", []):
        shutil.copy(C.TOOLS + "/" + src, T + "/" + dst)
    # teams per version
    lines = []
    tv = TREES[t]["json"]
    keys = list(tv)
    for k in keys:
        C.run("python3 -B %s/mk_rematch_data.py %s/%s.json %s/data/unc_rematch_teams_%s.inc"
              % (C.TOOLS, JS, tv[k], T, tv[k]), T, LOG)
    if len(keys) == 1:
        lines.append('INCLUDE "data/unc_rematch_teams_%s.inc"' % tv[keys[0]])
    else:
        first = True
        for k in keys:
            lines += [("IF" if first else "ELIF") + " DEF(%s)" % TREES[t]["vdef"][k], 'INCLUDE "data/unc_rematch_teams_%s.inc"' % tv[k]]
            first = False
        lines.append("ENDC")
    open(T + "/data/unc_rematch_teams.inc", "w").write("\n".join(lines) + "\n")
    # lane W1: LIVE sub-switch, generator instance and tables
    s = open(sw).read()
    if "UNC_REMATCH_LIVE" not in s:
        i = s.index("DEF UNC_REMATCH EQU 1\n") + len("DEF UNC_REMATCH EQU 1\n")
        s = s[:i] + LIVE_SWITCH_TEXT + s[i:]
        open(sw, "w").write(s)
    C.run("python3 -B %s/mk_lg_inst.py LGR rs:UNC_LG_WRAM %s/engine/unc_livegen_lgr.inc" % (LGTOOLS, T), T, LOG)
    tl = []
    first = True
    for k in keys:
        shutil.copy(LGTABLES + "/%s.lgt" % tv[k], T + "/data/unc_livegen_%s.lgt" % tv[k])
        if len(keys) > 1:
            tl.append(("IF" if first else "ELIF") + " DEF(%s)" % TREES[t]["vdef"][k])
            first = False
        tl.append('\tINCBIN "data/unc_livegen_%s.lgt"' % tv[k])
    if len(keys) > 1:
        tl.append("ENDC")
    open(T + "/data/unc_livegen_table.inc", "w").write("\n".join(tl) + "\n")
    for f in ("data/unc_rematch_balance.inc", "data/unc_level255_balance.inc", "data/unc_rematch_live_balance.inc"):
        if not os.path.exists(T + "/" + f):
            write_balance(T + "/" + f, {})


def write_balance(path, per_target, vdef=None):
    """balance bytes, padded with $00 to the full reserved 0x110 bytes so the
    reserved area is always exactly covered (nothing after it can slide in)"""
    lines = ["; generated by c7build: bytes that keep the ROM's global checksum equal to",
             "; the build without this block (filler is $00, so they add)"]
    if not per_target:
        per_target = {None: []}
    first = True
    multi = len(vdef or {}) > 1 and None not in per_target
    for tgt, vals in per_target.items():
        assert len(vals) <= 0x110
        if multi:
            lines.append(("IF" if first else "ELIF") + " DEF(%s)" % vdef[tgt])
            first = False
        lines += C.inc_lines(vals)
        lines.append("\tds $%x, 0" % (0x110 - len(vals)))
    if multi:
        lines.append("ENDC")
    open(path, "w").write("\n".join(lines) + "\n")


def make(t, variant):
    T = B + "/" + t
    sw = T + "/" + CFG.SWITCH
    C.set_switch(sw, "UNC_LEVEL255", variant in ("level", "both"))
    C.set_switch(sw, "UNC_REMATCH", variant in ("rematch", "both", "live", "bothlive"))
    C.set_switch(sw, "UNC_LEVEL255", variant in ("level", "both", "bothlive"))
    C.set_switch(sw, "UNC_REMATCH_LIVE", variant in ("live", "bothlive"))
    C.run(CFG.MAKE_PREFIX + "make -j8 " + " ".join(TREES[t]["targets"]), T, LOG)
    out = {}
    for tg in TREES[t]["targets"]:
        n = tg[:-len(CFG.EXT)]
        out[n] = (C.rd(T + "/" + tg), T + "/" + n + ".sym", T + "/" + n + ".map")
    return out


def layout(t, maps):
    """choose the fixed addresses from the free space of the level build(s)"""
    T = B + "/" + t
    free = None
    for n, (rom, sym, mp) in maps.items():
        f = C.parse_map(mp, len(rom) // 0x4000)
        free = f if free is None else C.intersect(free, f)
    S = C.load_sym(list(maps.values())[0][1])
    for n, (_, sy, _) in maps.items():
        S2 = C.load_sym(sy)
        assert S2["wObtainedHiddenItemsFlags"][1] - S2["wGameProgressFlagsEnd"][1] == 56, n
        assert S2["wGameProgressFlagsEnd"] == S["wGameProgressFlagsEnd"], n
    wram = S["wGameProgressFlagsEnd"][1] + 32
    stubbanks = {}
    for i, lab in enumerate(CFG.LEADER_TEXTS):
        stubbanks.setdefault(S[lab][0], []).append(i)
    tb = S["ReadTrainer"][0]
    bb = S["LoadEnemyMonData"][0]
    avoid = set(stubbanks) | {tb, bb}
    L = {}
    lj = T + "/unc_c7_layout.json"
    if hasattr(CFG, "FIXED") and not os.path.exists(lj):
        json.dump(CFG.FIXED, open(lj, "w"), indent=1)
    if os.path.exists(lj):  # sticky: the first run's choice (made on the LEVEL255 build alone)
        J = json.load(open(lj))
        L["trainer"], L["battle"] = J["trainer"], J["battle"]
        mb, ma = J["main"]
        L["main"], L["rbal"], L["lbal"] = (mb, ma), tuple(J["rematch_balance"]), tuple(J["level255_balance"])
        lb, la = L["lbal"]
        secs = [(b, a, i) for b, a, i in J["talk"]]
    else:
        L["trainer"] = C.take_top(free, tb, 0x40)
        L["battle"] = C.take_top(free, bb, 0x60)
        secs = []
        for bk, idx in sorted(stubbanks.items()):
            a = C.take_top(free, bk, 0x12 * len(idx))
            secs.append((bk, a, idx))
        mb, ma = C.take_bank(free, 0x1C00, avoid)
        L["main"] = (mb, ma)
        L["rbal"] = (mb, ma + 0x1C00 - 0x110)
        lb, la = C.take_bank(free, 0x110, avoid | {mb}, align=0x10)
        L["lbal"] = (lb, la)
    # LEVEL255 signature (CalcLevelFromExperience jump) from the round 6 level ROMs
    sig = {}
    for n in maps:
        rom = C.rd(L255ROMS + "/" + n + CFG.EXT)
        s6 = C.load_sym(L255ROMS + "/" + n + ".sym")
        b, a = s6["CalcLevelFromExperience"]
        sig[n] = (b, a, rom[C.off(b, a):C.off(b, a) + 9])
    lines = ["; generated by c7build_en.py: fixed places of the round 7 sections in free",
             "; space of the LEVEL255 build (nothing that exists moves)",
             "DEF UNC_RM_BANK EQU $%02x" % mb, "DEF UNC_RM_MAIN_ADDR EQU $%04x" % ma,
             "DEF UNC_RM_TRAINER_ADDR EQU $%04x" % L["trainer"], "DEF UNC_RM_BATTLE_ADDR EQU $%04x" % L["battle"],
             "DEF UNC_RM_TRAINER_BANK EQU $%02x" % tb, "DEF UNC_RM_BATTLE_BANK EQU $%02x" % bb,
             "DEF UNC_RM_BAL_BANK EQU $%02x" % mb, "DEF UNC_RM_BAL_ADDR EQU $%04x" % L["rbal"][1],
             "DEF UNC_L255_BAL_BANK EQU $%02x" % lb, "DEF UNC_L255_BAL_ADDR EQU $%04x" % la,
             "DEF UNC_RM_WRAM EQU $%04x ; wGameProgressFlagsEnd + 32: 24 of the 56 unused saved bytes before wObtainedHiddenItemsFlags" % wram]
    first = True
    for n, (b, a, by) in sig.items():
        vd = TREES[t].get("vdef", {})
        cond = vd.get(n) if len(vd) > 1 else None
        if cond:
            lines.append(("IF" if first else "ELIF") + " DEF(%s)" % cond)
            first = False
        lines += ["DEF UNC_RM_L255_BANK EQU $%02x" % b, "DEF UNC_RM_L255_ADDR EQU $%04x" % a,
                  "MACRO UNC_RM_L255_SIG", "\tdb " + ", ".join("$%02x" % x for x in by), "ENDM"]
    if not first:
        lines.append("ENDC")
    lines.append("DEF UNC_RM_CHAMP_READY EQU %d ; the Champion's ready-to-battle map script" % CFG.champ_ready(T))
    # lane W1: LIVE places (main section with the generator and its table) and the generator RAM
    if hasattr(CFG, "LIVE_MAIN"):
        lmb, lma = CFG.LIVE_MAIN
    else:
        import re as _re
        empties = None
        for n, (rom, sym, mp) in maps.items():
            txt = open(mp).read()
            e = set(int(x) for x in _re.findall(r"ROMX bank #(\d+):\n\s*EMPTY\n", txt))
            e |= set(b for b in range(1, len(rom) // 0x4000) if "ROMX bank #%d:" % b not in txt)
            empties = e if empties is None else empties & e
        lmb, lma = mb, ma
        rng = [r for r in free.get(mb, []) if r[0] <= ma <= r[1]]
        ok = (mb in empties and ma + LIVE_SIZE <= 0x8000) or (rng and rng[0][1] - ma + 1 >= LIVE_SIZE)
        if not ok:
            empt = sorted(b for b in empties if b not in avoid and b != lb)
            lmb, lma = empt[0], 0x4000
    ow = S["wOverworldMap"]
    owe = S["wOverworldMapEnd"]
    i = [k for k, l in enumerate(lines) if l.startswith("DEF UNC_RM_BANK ")][0]
    j = [k for k, l in enumerate(lines) if l.startswith("DEF UNC_RM_BAL_ADDR ")][0]
    pool = [l for l in lines[i:j + 1] if not l.startswith("DEF UNC_RM_TRAINER") and not l.startswith("DEF UNC_RM_BATTLE")]
    keep = [l for l in lines[i:j + 1] if l not in pool]
    live = ["DEF UNC_RM_BANK EQU $%02x" % lmb, "DEF UNC_RM_MAIN_ADDR EQU $%04x" % lma,
            "DEF UNC_RM_BAL_BANK EQU $%02x" % lmb, "DEF UNC_RM_BAL_ADDR EQU $%04x" % (lma + LIVE_SIZE - 0x110)]
    lines[i:j + 1] = keep + ["IF DEF(UNC_REMATCH_LIVE)"] + live + ["ELSE"] + pool + ["ENDC"]
    lines += ["DEF UNC_LG_WRAM EQU $%04x ; wOverworldMap: livegen RAM, request and team buffer (LIVE)" % ow[1],
              "DEF UNC_LG_WRAM_SIZE EQU %d" % (owe[1] - ow[1])]
    lines = ["IF !DEF(UNC_RM_LAYOUT_INC)", "DEF UNC_RM_LAYOUT_INC EQU 1"] + lines + ["ENDC"]
    open(T + "/engine/unc_rematch_layout.inc", "w").write("\n".join(lines) + "\n")
    sl = []
    for bk, a, idx in secs:
        sl.append('SECTION "UNC Rematch Talk Bank %02X", ROMX[$%04x], BANK[$%02x]' % (bk, a, bk))
        for i in idx:
            sl.append("\tunc_rm_stub %d, %s" % (i, CFG.LEADER_TEXTS[i]))
    open(T + "/engine/unc_rematch_stub_sections.inc", "w").write("\n".join(sl) + "\n")
    if not os.path.exists(lj):
        json.dump({"trainer": L["trainer"], "battle": L["battle"], "main": L["main"], "rematch_balance": L["rbal"],
               "level255_balance": L["lbal"], "talk": [(b, a, i) for b, a, i in secs]},
                  open(lj, "w"), indent=1)


def balance(t, variant, file):
    T = B + "/" + t
    write_balance(T + "/" + file, {})
    ne = NEITHER[t]
    got = make(t, variant)
    per = {}
    for n, (rom, _, _) in got.items():
        d = (C.gsum(rom) - C.gsum(ne[n][0])) & 0xFFFF
        per[n] = C.balance_bytes(d, 0x00)
    write_balance(T + "/" + file, per, TREES[t].get("vdef"))
    return per


NEITHER = {}


def champ_ready(T):
    import re
    src = open(T + "/scripts/ChampionsRoom.asm").read()
    i = src.index("ChampionsRoom_ScriptPointers:")
    k = 0
    for line in src[i:].splitlines()[1:]:
        m = re.match(r"\s*dw_const\s+\w+\s*,\s*(\w+)", line)
        if not m:
            if line.strip().startswith("def_script_pointers") or not line.strip():
                continue
            break
        if m.group(1) == "SCRIPT_CHAMPIONSROOM_RIVAL_READY_TO_BATTLE":
            return k
        k += 1
    raise SystemExit("no SCRIPT_CHAMPIONSROOM_RIVAL_READY_TO_BATTLE in " + T)


def main():
    open(LOG, "w").close()
    res = {}
    for t in TREES:
        T = B + "/" + t
        edit_tree(t)
        lv = make(t, "level")
        layout(t, lv)
        C.append_once(T + "/main.asm", '\nINCLUDE "engine/unc_level255_balance.asm"\nINCLUDE "engine/unc_rematch_tree.asm"\n')
        NEITHER[t] = make(t, "neither")
        for n, (rom, _, _) in NEITHER[t].items():
            assert C.sha1(rom).startswith(TREES[t]["neither_expect"][n]), (n, C.sha1(rom))
        keep(t, "neither", NEITHER[t])
        balance(t, "level", "data/unc_level255_balance.inc")
        keep(t, "level", make(t, "level"))
        balance(t, "rematch", "data/unc_rematch_balance.inc")
        keep(t, "rematch", make(t, "rematch"))
        keep(t, "both", make(t, "both"))
        for v in ("level", "rematch", "both"):  # POOL and LEVEL255 = round 7, byte for byte
            for n in TREES[t]["targets"]:
                n = n[:-len(CFG.EXT)]
                a = C.sha1(C.rd(B + "/roms/%s/%s%s" % (v, n, CFG.EXT)))
                b = C.sha1(C.rd(CFG.D1 + "/roms/%s/%s%s" % (v, n, CFG.EXT)))
                assert a == b, (t, v, n, a, b)
        balance(t, "live", "data/unc_rematch_live_balance.inc")
        keep(t, "live", make(t, "live"))
        keep(t, "bothlive", make(t, "bothlive"))
        C.set_switch(T + "/" + CFG.SWITCH, "UNC_LEVEL255", True)
        C.set_switch(T + "/" + CFG.SWITCH, "UNC_REMATCH", True)
        C.set_switch(T + "/" + CFG.SWITCH, "UNC_REMATCH_LIVE", True)
        res[t] = "ok"
    open(B + "/build.DONE", "w").write(json.dumps(res) + "\n")


def keep(t, variant, got):
    d = B + "/roms/" + variant
    os.makedirs(d, exist_ok=True)
    for n, (rom, sym, mp) in got.items():
        open(d + "/" + n + CFG.EXT, "wb").write(rom)
        shutil.copy(sym, d + "/" + n + ".sym")
        shutil.copy(mp, d + "/" + n + ".map")


if __name__ == "__main__":
    main()
