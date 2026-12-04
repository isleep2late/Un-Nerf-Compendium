#!/usr/bin/env python3
"""UNC REMATCH for the Japanese-text Midori and Ao (form A: byte patch over the
round 6 Un-Nerf build). Round 7, lane D1-gen1.

Recipe (the switch is engine/unc_rematch_switch.asm in the source folder:
comment `DEF UNC_REMATCH EQU 1` out and this step writes nothing):
  1. find every address the block needs in the Japanese ROM: RAM from the
     pokered-jp labels carried by L4 (results-logs/v104/quant4/L4-jp-rgb),
     home routines and map data from discover.py (round 6), and the battle
     code sites by matching the code of the pocketrgb-en build (same Japanese
     engine) with its 16-bit operands left open;
  2. assemble the shared core (oak/c7tools/unc_rematch_core.asm) plus the
     form A part into bank $22 with rgblink -O over the input ROM;
  3. write the six one-instruction hooks (rst $28 + two nops) and the 14-byte
     rst $28 handler in the unused rst vector at $0028;
  4. balance the global checksum inside the block.
Usage: formA_rematch.py <key midori|ao> <in.gb> <out.gb> <workdir> [--l255-balance]
"""
import hashlib, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
W = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work"
sys.path.insert(0, W + "/oak/rgb-jp/c1caps/out/tools")
import discover as D  # noqa: E402

RGBDS = "/home/gyarados/.local/bin/"
RIVAL3, CHAMP_READY, LORELEI = 43, 2, 44
L4 = "/home/gyarados/AI/is2l-cloud/results-logs/v104/quant4/L4-jp-rgb/"
EN = {"midori": W + "/oak/rgb-jp/c7rematch/roms/neither/pocketgreen", "ao": W + "/oak/rgb-jp/c7rematch/roms/neither/pocketblue"}
CLEAN = {"midori": W + "/oak/rgb-jp/cleaninputs/Pocket Monsters - Midori (Japan) (SGB Enhanced).gb",
         "ao": W + "/oak/rgb-jp/cleaninputs/Pocket Monsters - Ao (Japan) (SGB Enhanced).gb"}
L6 = {"midori": W + "/oak/rgb-jp/c1caps/build-%s/midori/Pocket Monsters - Midori (Japan) (SGB Enhanced) [Un-Nerf].gb",
      "ao": W + "/oak/rgb-jp/c1caps/build-%s/ao/Pocket Monsters - Ao (Japan) (SGB Enhanced) [Un-Nerf].gb"}
MAIN_BANK = 0x22
BAL_ADDR = 0x7F00          # REMATCH balance, bank $22
L255_BAL = (0x21, 0x7F00)  # LEVEL255 balance (its own bank)
HANDLER = 0x0028           # rst $28 vector (unused in Gen 1)
JSON = {"aka": "red", "midori": "red", "ao": "blue"}
# E3 (quant7): the Japanese-text Aka, over its own form A base build in oak/rgb-jp/e3aka
EN["aka"] = W + "/oak/rgb-jp/c7rematch/roms/neither/pocketred"
CLEAN["aka"] = W + "/oak/rgb-jp/e3aka/roms/aka_clean.gb"
L6["aka"] = W + "/oak/rgb-jp/e3aka/build-%s/aka/Pocket Monsters - Aka (Japan) (SGB Enhanced) [Un-Nerf].gb"
# lane W1: LIVE sub-switch (generator instance and tables)
LGTOOLS = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/w1live-q15b/lg"
LGTABLES = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/livegen-q15/tables"

L3 = {0x01, 0x11, 0x21, 0x31, 0x08, 0xC2, 0xC3, 0xC4, 0xCA, 0xCC, 0xCD, 0xD2, 0xD4, 0xDA, 0xDC, 0xEA, 0xFA}
L2 = {0x06, 0x0E, 0x16, 0x1E, 0x26, 0x2E, 0x36, 0x3E, 0x18, 0x20, 0x28, 0x30, 0x38, 0xC6, 0xCE, 0xD6, 0xDE,
      0xE6, 0xEE, 0xF6, 0xFE, 0xE0, 0xF0, 0xE8, 0xF8, 0xCB, 0x10}


def off(b, a):
    return a if a < 0x4000 else b * 0x4000 + a - 0x4000


def split(o):
    return (o // 0x4000, o if o < 0x4000 else 0x4000 + o % 0x4000)


def load_sym(p):
    d = {}
    for line in open(p, errors="replace"):
        m = re.match(r"([0-9a-fA-F]{2}):([0-9a-fA-F]{4}) (\S+)", line)
        if m:
            d[m.group(3)] = (int(m.group(1), 16), int(m.group(2), 16))
    return d


def pattern(rom, o, n):
    """regex for the instructions from o covering n bytes; 16-bit operands open"""
    rx, ops, pos, end = b"", [], 0, o + n
    while o < end:
        op = rom[o]
        ln = 3 if op in L3 else 2 if op in L2 else 1
        bs = rom[o:o + ln]
        if ln == 3:
            rx += re.escape(bs[:1]) + b"(..)"
            ops.append((pos, bs[1] | bs[2] << 8))
        else:
            rx += re.escape(bs)
        pos += ln
        o += ln
    return re.compile(rx, re.S), ops, pos


def carry(src, dst, so, n, bank=None):
    """find the code at src offset so (n bytes) in dst; returns (dst offset, {src operand: dst operand})"""
    rx, ops, ln = pattern(src, so, n)
    lo, hi = (bank * 0x4000, bank * 0x4000 + 0x4000) if bank is not None else (0, len(dst))
    ms = [m for m in rx.finditer(dst[lo:hi])]
    assert len(ms) == 1, ("carry", hex(so), n, len(ms))
    m = ms[0]
    mp = {}
    for (pos, sv), g in zip(ops, m.groups()):
        mp[sv] = g[0] | g[1] << 8
    return lo + m.start(), mp, ln


def carry_same(src, dst, so, n):
    """like carry, but many matches are fine when they all name the same operands"""
    rx, ops, ln = pattern(src, so, n)
    seen = set()
    mp = None
    for m in rx.finditer(dst):
        cur = tuple(g[0] | g[1] << 8 for g in m.groups())
        seen.add(cur)
        mp = {sv: v for (pos, sv), v in zip(ops, cur)}
    assert len(seen) == 1, ("carry_same", hex(so), len(seen))
    return mp


def ram(key):
    s = {}
    for line in open(L4 + key + ".sym"):
        t = line.split()
        if len(t) >= 2 and ":" in t[0] and not line.startswith(";"):
            s[t[1]] = int(t[0].split(":")[1], 16)
    return s


def discover_all(key, rom_in):
    clean = open(CLEAN[key], "rb").read()
    A = D.discover(CLEAN[key])
    en = open(EN[key] + ".gbc", "rb").read()
    S = load_sym(EN[key] + ".sym")
    R = ram(key)
    out = {}
    # RAM / HRAM (pokered-jp names, carried to this dump by L4)
    for n in ("wNumHoFTeams", "wCurrentMenuItem", "wGymLeaderNo", "wd72d", "wSpriteIndex", "wCurOpponent", "wCurEnemyLVL",
              "wcf91", "wMonDataLocation", "wEnemyPartyCount", "wEnemyMon1", "wIsInBattle", "wEnemyMonPartyPos",
              "wEnemyMonMaxHP", "wEnemyMonDVs", "wEnemyMonType1", "wMonHBaseStats", "wMonHCatchRate", "wEnemyMonBaseStats",
              "wEnemyMonSpecies2", "wd0b5", "wEventFlags", "wLinkState", "wEnemyMonLevel", "wEnemyMonSpecies",
              "wBattleMonSpecies", "wCurMap", "wGameProgressFlagsEnd", "wObtainedHiddenItemsFlags", "wEnemyMon1CatchRate"):
        out[n] = R[n]
    assert out["wObtainedHiddenItemsFlags"] - out["wGameProgressFlagsEnd"] == 56
    out["wChampionsRoomCurScript"] = A["wChampionsRoomCurScript"]
    for n in ("Predef", "PrintText", "Bankswitch", "YesNoChoice", "SaveEndBattleTextPointers", "GiveItem", "Random",
              "CalcStats", "DisplayTextID", "DelayFrames", "MapHeaderBanks", "MapHeaderPointers"):
        out[n] = A[n]
    for n in ("wNumHoFTeams", "wCurrentMenuItem", "wSpriteIndex", "wCurOpponent", "wCurEnemyLVL", "wcf91", "wIsInBattle",
              "wEnemyMonLevel", "wEnemyMonMaxHP", "wEnemyMonDVs", "wMonHBaseStats", "wEnemyMonBaseStats", "wd0b5",
              "wEventFlags", "wCurMap", "wObtainedHiddenItemsFlags", "wEnemyMonSpecies2"):
        if n in A:
            assert A[n] == out[n], (n, hex(A[n]), hex(out[n]))
    sites = {}
    # ReadTrainer: the whole function (FinishUp and its ret are inside)
    rt = off(*S["ReadTrainer"])
    fu = off(*S["ReadTrainer.FinishUp"])
    end = fu
    while en[end] != 0xC9:
        end += 1
    o, mp, ln = carry(en, clean, rt, end + 1 - rt, bank=S["ReadTrainer"][0])
    assert ln == end + 1 - rt
    sites["ReadTrainer"] = o
    sites["ReadTrainer.FinishUp"] = o + (fu - rt)
    sites["ReadTrainer.ret"] = o + (end - rt)
    assert clean[o:o + 5] == bytes([0xFA]) + clean[o + 1:o + 3] + bytes([0xA7, 0xC0])
    out["AddPartyMon"] = mp[S["AddPartyMon"][1]]
    out["AddNTimes"] = mp[S["AddNTimes"][1]]
    # trainer AI: start to .readTrainerClassData + 4
    ai = off(*S["AIEnemyTrainerChooseMoves"])
    rc = off(*S["AIEnemyTrainerChooseMoves.readTrainerClassData"])
    o, mp, _ = carry(en, clean, ai, rc + 4 - ai, bank=S["AIEnemyTrainerChooseMoves"][0])
    sites["AI"] = o + (en.index(bytes([0x21]) + S["TrainerClassMoveChoiceModifications"][1].to_bytes(2, "little"), ai) - ai)
    sites["AI.readTrainerClassData"] = o + (rc - ai)
    out["TrainerClassMoveChoiceModifications"] = mp[S["TrainerClassMoveChoiceModifications"][1]]
    # Lorelei's move-choice entry (class 44): walk the Japanese table
    t = off(S["AIEnemyTrainerChooseMoves"][0], out["TrainerClassMoveChoiceModifications"])
    for _ in range(LORELEI - 1):
        while clean[t] != 0:
            t += 1
        t += 1
    assert clean[t:t + 4] == bytes([1, 2, 3, 0]), clean[t:t + 4].hex()
    out["UNC_RM_LORELEI_ENTRY"] = split(t)[1]
    # instruction alignment of FinishUp .. ret
    q = sites["ReadTrainer.FinishUp"]
    while q < sites["ReadTrainer.ret"]:
        q += 3 if clean[q] in L3 else 2 if clean[q] in L2 else 1
    assert q == sites["ReadTrainer.ret"] and clean[q] == 0xC9
    # LoadEnemyMonData tail: ld hl, wEnemyMonLevel / ld de, wEnemyMonUnmodifiedLevel / ld bc / call CopyData
    le = off(*S["LoadEnemyMonData"])
    k = en.index(bytes([0x21]) + S["wEnemyMonLevel"][1].to_bytes(2, "little") + bytes([0x11]), le)
    o, mp, _ = carry(en, clean, k, 24, bank=S["LoadEnemyMonData"][0])
    sites["EnemyMon"] = o
    assert clean[o] == 0x21
    out["CopyData"] = mp[S["CopyData"][1]]
    # TrainerBattleVictory: ld hl, MoneyForWinningText / call PrintText
    tv = off(*S["TrainerBattleVictory"])
    k = en.index(bytes([0x21]) + S["MoneyForWinningText"][1].to_bytes(2, "little") + bytes([0xCD]), tv)
    o, mp, _ = carry(en, clean, k, 19, bank=S["TrainerBattleVictory"][0])
    sites["Victory"] = o
    out["MoneyForWinningText"] = mp[S["MoneyForWinningText"][1]]
    assert mp[S["PrintText"][1]] == out["PrintText"]
    # CriticalHitTest: ld a, [wEnemyMonSpecies]
    ct = off(*S["CriticalHitTest"])
    o, mp, _ = carry(en, clean, ct, 20, bank=S["CriticalHitTest"][0])
    k = en.index(bytes([0xFA]) + S["wEnemyMonSpecies"][1].to_bytes(2, "little"), ct) - ct
    sites["Crit"] = o + k
    assert mp[S["wEnemyMonSpecies"][1]] == out["wEnemyMonSpecies"]
    out["GetMonHeader"] = mp[S["GetMonHeader"][1]]
    # LoadMovePPs predef id (same engine): read from the pocketrgb-en LoadEnemyMonData code
    lp = en.index(bytes([0xCD]) + S["Predef"][1].to_bytes(2, "little"), off(*S["LoadEnemyMonData.loadMovePPs"]))
    assert en[lp - 2] == 0x3E
    out["PREDEF_LoadMovePPs"] = en[lp - 1]
    o, mp, _ = carry(en, clean, lp - 8, 8 + 3, bank=S["LoadEnemyMonData"][0])
    assert clean[o + 6:o + 8] == en[lp - 2:lp]
    # leader start-of-battle code (map bank): EngageMapTrainer, InitBattleEnemyParameters
    pg = off(*S["PewterGymText1"])
    k = en.index(bytes([0xCD]) + S["SaveEndBattleTextPointers"][1].to_bytes(2, "little"), pg)
    mp = carry_same(en, clean, k, 3 + 2 + 3 + 3 + 3)
    out["EngageMapTrainer"] = mp[S["EngageMapTrainer"][1]]
    out["InitBattleEnemyParameters"] = mp[S["InitBattleEnemyParameters"][1]]
    # FarCopyData: the routine itself (bank 0)
    fc = off(*S["FarCopyData"])
    o, mp, _ = carry(en, clean, fc, 16, bank=0)
    out["FarCopyData"] = o
    # DisplayTextID: ld a, [hl] / cp $fe after the text address is read
    dt = out["DisplayTextID"]
    k = clean.index(bytes([0x7E, 0xFE, 0xFE, 0xCA]), dt)
    assert k - dt < 0x80
    sites["Talk"] = k
    return out, sites, A


def leaders_jp(key, clean, out):
    """the 13 leaders' talk texts and the gyms' TM texts in the Japanese ROM"""
    MAPS = [("PEWTER_GYM", 0x36), ("CERULEAN_GYM", 0x41), ("VERMILION_GYM", 0x5C), ("CELADON_GYM", 0x86),
            ("FUCHSIA_GYM", 0x9D), ("SAFFRON_GYM", 0xB2), ("CINNABAR_GYM", 0xA6), ("VIRIDIAN_GYM", 0x2D),
            ("LORELEIS_ROOM", 0xF5), ("BRUNOS_ROOM", 0xF6), ("AGATHAS_ROOM", 0xF7), ("LANCES_ROOM", 0x71),
            ("CHAMPIONS_ROOM", 0x78)]
    # text ids (1-based) of the received / no-room texts, from the pocketrgb-en script tables
    TM_TEXTS = {"PEWTER_GYM": (5, 6), "CERULEAN_GYM": (6, 7), "VERMILION_GYM": None, "CELADON_GYM": None,
                "FUCHSIA_GYM": None, "SAFFRON_GYM": None, "CINNABAR_GYM": None, "VIRIDIAN_GYM": None}
    res = []
    for i, (nm, mid) in enumerate(MAPS):
        bank = clean[out["MapHeaderBanks"] + mid]
        hp = out["MapHeaderPointers"] + 2 * mid
        hdr = clean[hp] | clean[hp + 1] << 8
        ho = off(bank, hdr)
        tp = clean[ho + 5] | clean[ho + 6] << 8
        tpo = off(bank, tp)
        t1 = clean[tpo] | clean[tpo + 1] << 8
        res.append({"map": nm, "map_id": mid, "bank": bank, "text_table": tp, "leader_text": t1})
    return res


def text_entry(clean, bank, table, tid):
    o = off(bank, table) + 2 * (tid - 1)
    return clean[o] | clean[o + 1] << 8


def copy_text(clean, bank, addr, until):
    """bytes of a text up to and including the first `until` byte; follows TX_FAR ($17)"""
    o = off(bank, addr)
    if clean[o] == 0x17:
        a, b = clean[o + 1] | clean[o + 2] << 8, clean[o + 3]
        return copy_text(clean, b, a, until)
    assert clean[o] == 0x00, ("not a plain text", hex(o), clean[o])
    e = o + 1
    while clean[e] not in until:
        assert clean[e] not in (0x17, 0x08, 0x01, 0x02, 0x09), ("text command inside", hex(e))
        e += 1
    return clean[o:e + 1]


TM_IDS = {"PEWTER_GYM": (5, 6), "CERULEAN_GYM": (6, 7), "VERMILION_GYM": (7, 8), "CELADON_GYM": (10, 11),
          "FUCHSIA_GYM": (10, 11), "SAFFRON_GYM": (11, 12), "CINNABAR_GYM": (11, 12), "VIRIDIAN_GYM": (13, 14)}
GYM = [("OPP_BROCK", 34, 1, 234), ("OPP_MISTY", 35, 2, 211), ("OPP_LT_SURGE", 36, 3, 224), ("OPP_ERIKA", 37, 4, 221),
       ("OPP_KOGA", 38, 5, 206), ("OPP_SABRINA", 40, 6, 246), ("OPP_BLAINE", 39, 7, 238), ("OPP_GIOVANNI", 29, 8, 227)]
LEAGUE = [(44, 0x8E1), (33, 0x8E9), (46, 0x8F1), (47, 0x8F9)]  # Lorelei, Bruno, Agatha, Lance: class, beaten event


def gen_sources(key, wd, out, sites, L, clean, l255, live=False):
    os.makedirs(wd, exist_ok=True)
    d = []
    E = lambda n, v: d.append("DEF %s EQU $%04x" % (n, v))
    for n, v in out.items():
        if n.startswith("PREDEF_"):
            continue
        E(n, v)
    # names the core uses
    alias = {"wStatusFlags3": "wd72d", "wCurEnemyLevel": "wCurEnemyLVL", "wCurPartySpecies": "wcf91", "wCurSpecies": "wd0b5"}
    for a, b in alias.items():
        d.append("DEF %s EQU %s" % (a, b))
    d += ["DEF wEnemyMonType2 EQU wEnemyMonType1 + 1", "DEF hSpriteIndex EQU $FF8C", "DEF hJoyHeld EQU $FFB4",
          "DEF hLoadedROMBank EQU $FFB8", "DEF hWhoseTurn EQU $FFF3", "DEF BIT_TALKED_TO_TRAINER EQU 6",
          "DEF BIT_PRINT_END_BATTLE_TEXT EQU 7", "DEF TRAINER_BATTLE EQU 2", "DEF ENEMY_PARTY_DATA EQU 1",
          "DEF NUM_MOVES EQU 4", "DEF NUM_STATS EQU 5", "DEF MON_SPECIES EQU 0", "DEF MON_HP EQU 1", "DEF MON_TYPE1 EQU 5",
          "DEF MON_CATCH_RATE EQU 7", "DEF MON_MOVES EQU 8", "DEF MON_HP_EXP EQU 17", "DEF MON_DVS EQU 27", "DEF MON_PP EQU 29",
          "DEF MON_MAXHP EQU 34", "DEF PARTYMON_STRUCT_LENGTH EQU 44", "DEF OPP_ID_OFFSET EQU 200",
          "MACRO predef", "\tld a, $%02x ; \\1" % out["PREDEF_LoadMovePPs"], "\tcall Predef", "ENDM",
          "DEF UNC_RM_BANK EQU $%02x" % MAIN_BANK, "DEF UNC_RM_MAIN_ADDR EQU $4000",
          "DEF UNC_RM_WRAM EQU $%04x ; wGameProgressFlagsEnd + 32 (unused saved bytes)" % (out["wGameProgressFlagsEnd"] + 32),
          "DEF UNC_RM_EMPTY_TEXT EQU $%04x ; wGameProgressFlagsEnd (unused saved byte)" % out["wGameProgressFlagsEnd"],
          "DEF UNC_RM_L255_BANK EQU $%02x" % l255[0], "DEF UNC_RM_L255_ADDR EQU $%04x" % l255[1],
          "MACRO UNC_RM_L255_SIG", "\tdb " + ", ".join("$%02x" % x for x in l255[2]), "ENDM"]
    if live:
        rr = ram(key)
        ow = rr["wOverworldMap"]
        d += ["DEF UNC_REMATCH_LIVE EQU 1", "DEF UNC_LG_WRAM EQU $%04x ; wOverworldMap (L4 RAM labels)" % ow,
              "DEF UNC_LG_WRAM_SIZE EQU %d" % (rr.get("wOverworldMapEnd", ow + 1300) - ow)]
        os.makedirs(wd + "/engine", exist_ok=True)
        os.makedirs(wd + "/data", exist_ok=True)
        subprocess.run("python3 -B %s/mk_lg_inst.py LGR rs:UNC_LG_WRAM %s/engine/unc_livegen_lgr.inc" % (LGTOOLS, wd),
                       shell=True, check=True, stdout=subprocess.DEVNULL)
        open(wd + "/data/unc_livegen_table.inc", "w").write('\tINCBIN "%s/%s.lgt"\n' % (LGTABLES, JSON[key]))
    for n, o in sites.items():
        b, a = split(o)
        d.append("DEF SITE_%s_BANK EQU $%02x" % (n.replace(".", "_"), b))
        d.append("DEF SITE_%s EQU $%04x" % (n.replace(".", "_"), a))
    open(wd + "/formA_defs.inc", "w").write("\n".join(d) + "\n")
    p = ["; generated by formA_rematch.py (%s)" % key, ""]
    p += ["UncRematchAskText:", '\ttext "ほんきの　チームで"', '\tline "もういちど　しょうぶ　する？"', "\tdone", "",
          "UncRematchWinText:", '\ttext "おみごと！"', '\tline "ほんきの　チームに　かつとは！"', "\tprompt", ""]
    # the gyms' own TM texts, copied byte for byte from this ROM (received: first sentence)
    rows = []
    for i, (opp, cls, gym, tm) in enumerate(GYM):
        g = L[i]
        r, n = TM_IDS[g["map"]]
        ra = text_entry(clean, g["bank"], g["text_table"], r)
        na = text_entry(clean, g["bank"], g["text_table"], n)
        rb = copy_text(clean, g["bank"], ra, (0x50,))
        nb = copy_text(clean, g["bank"], na, (0x57, 0x58))
        p.append("UncRematchGot_%d: ; %s's own text at %02X:%04X (first sentence)" % (i, g["map"], g["bank"], ra))
        p.append("\tdb " + ", ".join("$%02x" % x for x in rb))
        p += ["\tsound_get_item_1", "\ttext_promptbutton", "\ttext_end"]
        p.append("UncRematchFull_%d: ; %s's own no-room text at %02X:%04X" % (i, g["map"], g["bank"], na))
        p.append("\tdb " + ", ".join("$%02x" % x for x in nb))
        rows.append("\tunc_rm_leader %d, %d, %d, 0, 0, 0, UncRematchGot_%d, UncRematchFull_%d" % (cls + 200, gym, tm, i, i))
    for cls, ev in LEAGUE:
        rows.append("\tunc_rm_leader %d, 0, 0, wEventFlags + $%x / 8, 1 << ($%x %% 8), 0, 0, 0" % (cls + 200, ev, ev))
    rows.append("\tunc_rm_leader %d, 0, 0, wChampionsRoomCurScript, $ff, %d, 0, 0" % (RIVAL3 + 200, CHAMP_READY))
    p += ["", "UncRematchLeaders:"] + rows + [""]
    if not live:  # POOL: the baked teams (LIVE drops them)
        p += ['INCLUDE "unc_rematch_teams.inc"', "ASSERT UNC_RM_TEAMS >= 1 && UNC_RM_TEAMS <= UNC_RM_JSON_TEAMS", ""]
    # talk table: map id, leader text address, leader index
    p.append("UncRematchFormATalk:")
    for i, g in enumerate(L):
        p.append("\tdb $%02x, LOW($%04x), HIGH($%04x), %d ; %s" % (g["map_id"], g["leader_text"], g["leader_text"], i, g["map"]))
    p.append("\tdb $ff")
    p.append(open(HERE + "/formA_dispatch.asm").read())
    p += ["", 'SECTION "UNC Rematch Balance", ROMX[$%04x], BANK[$%02x]' % (BAL_ADDR, MAIN_BANK), 'INCLUDE "balance.inc"']
    open(wd + "/formA_part.asm", "w").write("\n".join(p) + "\n")
    Y = W + "/oak/yellow-jp/c1caps/mod/"
    open(wd + "/main.asm", "w").write("\n".join([
        'INCLUDE "%smacros/const.asm"' % Y, 'INCLUDE "%smacros/scripts/text.asm"' % Y,
        'INCLUDE "%sconstants/charmap.asm"' % Y, 'INCLUDE "formA_defs.inc"',
        'INCLUDE "%s/unc_rematch_core.asm"' % HERE, 'INCLUDE "formA_part.asm"', ""]))
    subprocess.run("python3 -B %s/mk_rematch_data.py %s/rematch/out/%s.json %s/unc_rematch_teams.inc"
                   % (HERE, W, JSON[key], wd), shell=True, check=True, stdout=subprocess.DEVNULL)


def assemble(wd, base, outp, bal):
    open(wd + "/balance.inc", "w").write("\n".join(["; checksum balance (filler $ff, so these take away)"] +
                                                   ["\tdb " + ", ".join("$%02x" % v for v in bal[i:i + 16]) for i in range(0, len(bal), 16)]) + "\n")
    r = subprocess.run("%srgbasm -Weverything -Wno-unmapped-char -o main.o main.asm && %srgblink -O '%s' -m out.map -n out.sym -o out.gb main.o"
                       % (RGBDS, RGBDS, base), shell=True, cwd=wd, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("assemble failed:\n" + r.stdout + r.stderr)
    rom = bytearray(open(wd + "/out.gb", "rb").read())
    return rom, load_sym(wd + "/out.sym")


def gsum(rom):
    return (sum(rom) - rom[0x14E] - rom[0x14F]) & 0xFFFF


def balance_ff(delta):
    need, outb = delta & 0xFFFF, []
    while need:
        v = min(255, need)
        outb.append(0xFF - v)
        need -= v
    return outb


def build(key, base_path, out_path, wd, l255_info, live=False):
    base_path = os.path.abspath(base_path)
    wd = os.path.abspath(wd)
    base = open(base_path, "rb").read()
    clean = open(CLEAN[key], "rb").read()
    out, sites, A = discover_all(key, base)
    # the code sites must be untouched by the Un-Nerf build (hooks go over retail bytes)
    for n in ("ReadTrainer", "AI", "EnemyMon", "Victory", "Crit", "Talk"):
        o = sites[n]
        assert base[o:o + 5] == clean[o:o + 5], ("site changed by Un-Nerf", n)
    assert base[HANDLER:HANDLER + 16] == bytes([0xFF] + [0] * 7 + [0xFF] + [0] * 7), "rst $28/$30 not free"
    assert set(base[MAIN_BANK * 0x4000:(MAIN_BANK + 1) * 0x4000]) == {0xFF}, "bank $22 not free"
    L = leaders_jp(key, clean, out)
    gen_sources(key, wd, out, sites, L, clean, l255_info, live)
    rom, S = assemble(wd, base_path, None, [])
    # hooks and the rst $28 handler
    disp = S["UncRematchFormADispatch"]
    assert disp[0] == MAIN_BANK
    h = bytes([0x54, 0x5D, 0x21, disp[1] & 0xFF, disp[1] >> 8, 0x06, MAIN_BANK, 0xCD,
               out["Bankswitch"] & 0xFF, out["Bankswitch"] >> 8, 0x7E, 0xFE, 0xFE, 0xC9])
    rom[HANDLER:HANDLER + len(h)] = h
    hooks = {}
    for n in ("Talk", "Crit", "EnemyMon", "Victory", "AI"):
        o = sites[n]
        hooks[n] = (o, bytes(rom[o:o + 3]))
        rom[o:o + 3] = bytes([0xEF, 0x00, 0x00])
    o = sites["ReadTrainer"]
    hooks["ReadTrainer"] = (o, bytes(rom[o:o + 5]))
    rom[o:o + 5] = bytes([0xEF, 0x00, 0x00, 0x00, 0x00])
    rom[0x14E:0x150] = base[0x14E:0x150]
    bal = balance_ff(gsum(rom) - gsum(base))
    rom, S = assemble(wd, base_path, None, bal)
    rom[HANDLER:HANDLER + len(h)] = h
    for n, (o, old) in hooks.items():
        rom[o:o + len(old)] = bytes([0xEF] + [0] * (len(old) - 1))
    rom[0x14E:0x150] = base[0x14E:0x150]
    assert gsum(rom) == gsum(base)
    open(out_path, "wb").write(rom)
    info = {"key": key, "symbols": {k: "%04x" % v for k, v in out.items()},
            "sites": {k: "%02X:%04X" % split(v) for k, v in sites.items()}, "leaders": L,
            "hooks": {n: {"offset": "0x%06X" % o, "retail_hex": old.hex(), "patched_hex": bytes(rom[o:o + len(old)]).hex()} for n, (o, old) in hooks.items()},
            "handler": {"offset": "0x%06X" % HANDLER, "patched_hex": h.hex()},
            "dispatch": "%02X:%04X" % disp, "balance_bytes": len(bal), "live": live}
    json.dump(info, open(wd + "/formA_info.json", "w"), indent=1, default=str)
    return info


def l255_balance(key, level_in, neither_in, out_path):
    """the round 6 LEVEL255 form A build plus bytes in its own bank $21 that keep
    the base build's global checksum (so LEVEL255 and REMATCH add-ons are disjoint)"""
    lv = bytearray(open(level_in, "rb").read())
    ne = open(neither_in, "rb").read()
    b, a = L255_BAL
    o = off(b, a)
    assert set(lv[o:o + 0x100]) == {0xFF}
    lv[0x14E:0x150] = ne[0x14E:0x150]
    bal = balance_ff(gsum(lv) - gsum(ne))
    lv[o:o + len(bal)] = bytes(bal)
    assert gsum(lv) == gsum(ne)
    open(out_path, "wb").write(lv)
    return len(bal)


def l255_sig(key):
    """LEVEL255's patched CalcLevelFromExperience entry (round 6 form A build)"""
    ne = open(L6[key] % "neither", "rb").read()
    lv = open(L6[key] % "level", "rb").read()
    if key == "aka":  # E3: no round 6 row for Aka; level255_jp.py's own pattern in the base build
        m = re.search(rb"\xfa(..)\xea(..)\xcd(..)\x16\x01\x14\xcd(..)\xe5\x21(..)\xf0(.)\x4f\x3a\x91\xf0(.)\x4f\x3a\x99\xf0(.)\x4f\x7e\x99\xe1\x30\xe6\x15\xc9", ne, re.S)
        o = m.start()
    else:
        rows = json.load(open(W + "/caps-c1/caps-signatures.json"))
        nm = "Pocket Monsters %s (Japan), Japanese text" % ("Midori" if key == "midori" else "Ao")
        r = [x for x in rows if x["game"] == nm and "CalcLevelFromExperience" in x["where"]][0]
        o = int(r["offset"], 16)
    sig = lv[o:o + 9]
    assert sig != ne[o:o + 9]
    b, a = split(o)
    return (b, a, sig)


def main():
    sw = open(sys.argv[1]).read()  # the switch file
    on = re.search(r"^DEF UNC_REMATCH EQU 1", sw, re.M) is not None
    key, inp, outp, wd = sys.argv[2:6]
    if not on:
        open(outp, "wb").write(open(inp, "rb").read())
        print(key, "REMATCH off: copied")
        return
    live = re.search(r"^DEF UNC_REMATCH_LIVE EQU 1", sw, re.M) is not None
    info = build(key, inp, outp, wd, l255_sig(key), live)
    print(key, "REMATCH", info["dispatch"], "balance", info["balance_bytes"])


if __name__ == "__main__":
    main()
