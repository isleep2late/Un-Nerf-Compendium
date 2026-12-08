#!/usr/bin/env python3
import copy
import hashlib
import json
import os
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.dirname(HERE)
HU = os.path.join(WORK, "hack-unnerf")
DECOMP = "/path/to/AI/Games/Pokemon/pret decomps/src/pokefirered-master"
CLEAN = "/path/to/AI/Games/Pokemon/Pokemon ROMs/Clean"
GBA = 0x08000000

CAVE = 0xC80000
CAVE_LEN = 0x1000
OFF_CODE = 0x000
OFF_ROAMER = 0x200
OFF_ITEMS = 0x210
OFF_LEGENDS = 0x360
OFF_STATICS = 0x3A0
OFF_HIDECAVE = 0x400
OFF_DISPATCH = 0x440

GAMES = {
    "fr": {"elf": "pokefirered.elf", "rom": "Pokemon - FireRed Version (USA).gba",
           "recipe": "firered-r0.json", "id": "firered-usa-r0+unnerf+postgame",
           "file": "UnNerf/Pokemon - FireRed Version (USA) [Un-Nerf Postgame].gba"},
    "lg": {"elf": "pokeleafgreen.elf", "rom": "Pokemon - LeafGreen Version (USA).gba",
           "recipe": "leafgreen-r0.json", "id": "leafgreen-usa-r0+unnerf+postgame",
           "file": "UnNerf/Pokemon - LeafGreen Version (USA) [Un-Nerf Postgame].gba"},
}

SYMS = ["FlagClear", "FlagGet", "InitRoamer", "gSaveBlock1Ptr", "ClearTempFieldEventData",
        "DisableNationalPokedex_RSE", "EnableNationalPokedex_RSE",
        "CableClub_EventScript_HideOrShowMysteryGiftMan", "CableClub_EventScript_MysteryGiftMan",
        "EventScript_HideMysteryGiftMan", "EventScript_ReleaseEnd", "EventScript_MysteryGiftThankYou",
        "MysteryEventScript_AuroraTicket", "MysteryEventScript_MysticTicket", "MysteryEventScript_SurfPichu",
        "MysteryEventScript_AlteringCave", "gTrainerTowerFloors",
        "sTrainerTowerFloor_Single_Unused", "sTrainerTowerFloor_Double_Unused1",
        "sTrainerTowerFloor_Double_Unused2", "sTrainerTowerFloor_Double_Unused3",
        "sTrainerTowerFloor_Double_8", "sTrainerTowerFloor_Knockout_8", "sTrainerTowerFloor_Double_3",
        "sTrainerTowerFloor_Knockout_2", "SPECIAL_GetQuestLogState", "SPECIAL_QuestLog_CutRecording",
        "SPECIAL_ValidateSavedWonderCard"]

FLAG_SYS_GAME_CLEAR = 0x82C
FLAG_SYS_INFORMED_OF_LOCAL_WIRELESS_PLAYER = 0x842
FLAG_RECEIVED_AURORA_TICKET = 0x2A7
FLAG_RECEIVED_MYSTIC_TICKET = 0x2A8
FLAG_MYSTERY_GIFT_DONE = 0x3D8
FLAG_HIDE_MG_DELIVERYMEN = 0x070
VAR_RESULT = 0x800D
ROAMER_OFFSET = 0x30D0
ROAMER_MAP_GROUP = 3


def nm(elf):
    out = subprocess.run(["arm-none-eabi-nm", elf], check=True, capture_output=True, text=True).stdout
    s = {}
    for line in out.splitlines():
        p = line.split()
        if len(p) == 3:
            s.setdefault(p[2], int(p[0], 16))
    missing = [k for k in SYMS if k not in s]
    if missing:
        raise SystemExit("%s: symbols missing: %s" % (elf, missing))
    return {k: s[k] for k in SYMS}


def u16(v):
    return struct.pack("<H", v)


def u32(v):
    return struct.pack("<I", v)


def thumb_bl(src, dst):
    off = dst - (src + 4)
    if not -0x400000 <= off < 0x400000:
        raise SystemExit("bl out of range 0x%X -> 0x%X" % (src, dst))
    off >>= 1
    hi = 0xF000 | ((off >> 11) & 0x7FF)
    lo = 0xF800 | (off & 0x7FF)
    return u16(hi) + u16(lo)


def assemble_hook(sym, base):
    src = os.path.join(WORK, "src", "postgame_hook.s")
    defs = {
        "FlagClear": sym["FlagClear"] | 1, "FlagGet": sym["FlagGet"] | 1, "InitRoamer": sym["InitRoamer"] | 1,
        "gSaveBlock1Ptr": sym["gSaveBlock1Ptr"], "FLAG_SYS_GAME_CLEAR": FLAG_SYS_GAME_CLEAR,
        "PgItems": base + OFF_ITEMS, "PgLegends": base + OFF_LEGENDS, "PgStatics": base + OFF_STATICS,
        "PgRoamer": base + OFF_ROAMER, "ROAMER_OFFSET": ROAMER_OFFSET, "ROAMER_MAP_GROUP": ROAMER_MAP_GROUP,
    }
    with tempfile.TemporaryDirectory() as d:
        obj, elf, binp = (os.path.join(d, n) for n in ("h.o", "h.elf", "h.bin"))
        cmd = ["arm-none-eabi-as", "-mthumb", "-mcpu=arm7tdmi"]
        for k, v in defs.items():
            cmd += ["--defsym", "%s=0x%X" % (k, v)]
        subprocess.run(cmd + ["-o", obj, src], check=True)
        subprocess.run(["arm-none-eabi-ld", "-Ttext=0x%X" % (base + OFF_CODE), "-e", "PostgameHook", "-o", elf, obj],
                       check=True)
        subprocess.run(["arm-none-eabi-objcopy", "-O", "binary", "-j", ".text", elf, binp], check=True)
        code = open(binp, "rb").read()
        syms = subprocess.run(["arm-none-eabi-nm", elf], check=True, capture_output=True, text=True).stdout
    entry = [int(l.split()[0], 16) for l in syms.splitlines() if l.endswith(" PostgameHook")][0]
    if entry != base + OFF_CODE:
        raise SystemExit("hook entry is not at the cave start")
    if len(code) > OFF_ROAMER - OFF_CODE:
        raise SystemExit("hook code is %d bytes, room is %d" % (len(code), OFF_ROAMER - OFF_CODE))
    return code


def flag_list(values):
    out = b"".join(u16(v) for v in values) + u16(0xFFFF)
    return out


def checkflag(f):
    return b"\x2b" + u16(f)


def goto_if(cond, dst):
    return b"\x06" + bytes([cond]) + u32(dst)


def goto(dst):
    return b"\x05" + u32(dst)


def scripts(sym, base):
    hide = base + OFF_HIDECAVE
    show = hide + 3 + 6 + 3 + 1
    hidecave = (checkflag(FLAG_SYS_GAME_CLEAR) + goto_if(1, show) + b"\x29" + u16(FLAG_HIDE_MG_DELIVERYMEN) + b"\x03"
                + b"\x2a" + u16(FLAG_HIDE_MG_DELIVERYMEN) + b"\x03")
    assert len(hidecave) == (show - hide) + 4
    disp = base + OFF_DISPATCH
    head = (b"\x25" + u16(sym["SPECIAL_GetQuestLogState"]) + b"\x21" + u16(VAR_RESULT) + u16(2)
            + goto_if(1, sym["EventScript_ReleaseEnd"]) + b"\x25" + u16(sym["SPECIAL_QuestLog_CutRecording"]))
    body_len = len(head) + 3 + 6 + (3 + 6) * 3 + 1 + 5
    native = disp + body_len
    dispatch = (head + checkflag(FLAG_SYS_GAME_CLEAR) + goto_if(0, native)
                + checkflag(FLAG_RECEIVED_AURORA_TICKET) + goto_if(0, sym["MysteryEventScript_AuroraTicket"])
                + checkflag(FLAG_RECEIVED_MYSTIC_TICKET) + goto_if(0, sym["MysteryEventScript_MysticTicket"])
                + checkflag(FLAG_MYSTERY_GIFT_DONE) + goto_if(0, sym["MysteryEventScript_SurfPichu"])
                + b"\xcf" + goto(sym["MysteryEventScript_AlteringCave"]))
    assert len(dispatch) == body_len
    dispatch += b"\xcf" + goto(sym["EventScript_MysteryGiftThankYou"])
    return hidecave, dispatch


def site(rom, pre, post, what):
    return {"rom": "0x%06X" % rom, "pre": pre.hex(), "post": post.hex(), "what": what}


def refs_to(rom, target, length):
    hits = []
    lo, hi = GBA + target, GBA + target + length
    for i in range(0, len(rom) - 3, 4):
        v = struct.unpack_from("<I", rom, i)[0] & ~1
        if lo <= v < hi:
            hits.append(("ptr", i))
    for i in range(0, min(len(rom), 0x800000) - 3, 2):
        h = struct.unpack_from("<H", rom, i)[0]
        l = struct.unpack_from("<H", rom, i + 2)[0]
        if (h & 0xF800) == 0xF000 and (l & 0xF800) in (0xF800, 0xE800):
            off = ((h & 0x7FF) << 12) | ((l & 0x7FF) << 1)
            if off & 0x400000:
                off -= 0x800000
            dst = GBA + i + 4 + off
            if lo <= dst < hi:
                hits.append(("bl", i))
    return hits


def make(game, tables):
    g = GAMES[game]
    sym = nm(os.path.join(DECOMP, g["elf"]))
    rom = open(os.path.join(CLEAN, g["rom"]), "rb").read()
    base = GBA + CAVE
    if rom[CAVE:CAVE + CAVE_LEN] != b"\xff" * CAVE_LEN:
        raise SystemExit("%s: the cave is not free" % game)

    ctfe = sym["ClearTempFieldEventData"] - GBA
    bl_site = ctfe + 0x38
    tramp = sym["DisableNationalPokedex_RSE"] - GBA
    tramp_len = sym["EnableNationalPokedex_RSE"] - sym["DisableNationalPokedex_RSE"]
    if rom[bl_site:bl_site + 4] != thumb_bl(GBA + bl_site, sym["FlagClear"]):
        raise SystemExit("%s: ClearTempFieldEventData+0x38 is not bl FlagClear" % game)
    if struct.unpack_from("<I", rom, ctfe + 0x54)[0] != FLAG_SYS_INFORMED_OF_LOCAL_WIRELESS_PLAYER:
        raise SystemExit("%s: the last FlagClear literal is not 0x842" % game)
    r = refs_to(rom, tramp, tramp_len)
    if r:
        raise SystemExit("%s: DisableNationalPokedex_RSE is referenced: %s" % (game, r[:4]))
    if tramp % 4:
        raise SystemExit("trampoline is not word aligned")

    code = assemble_hook(sym, base)
    tramp_post = bytes.fromhex("004b1847") + u32((base + OFF_CODE) | 1)
    tramp_pre = rom[tramp:tramp + len(tramp_post)]

    items = [r["value"] for r in tables["items"]]
    legends = [f["value"] for x in tables["legendaries"] for f in x["flags"]]
    statics = [f["value"] for x in tables["statics"] for f in x["flags"]]
    hidecave, dispatch = scripts(sym, base)

    def cave_site(off, data, what):
        return site(CAVE + off, rom[CAVE + off:CAVE + off + len(data)], data, what)

    hos = sym["CableClub_EventScript_HideOrShowMysteryGiftMan"] - GBA
    hos_ptr = hos + 12
    if struct.unpack_from("<I", rom, hos_ptr)[0] != sym["EventScript_HideMysteryGiftMan"]:
        raise SystemExit("%s: HideOrShow goto_if pointer not where expected" % game)
    mgm = sym["CableClub_EventScript_MysteryGiftMan"] - GBA
    if rom[mgm:mgm + 3] != b"\x25" + u16(sym["SPECIAL_GetQuestLogState"]):
        raise SystemExit("%s: MysteryGiftMan does not start with special GetQuestLogState" % game)
    if rom[mgm + 17] != 0xCF:
        raise SystemExit("%s: MysteryGiftMan+17 is not trywondercardscript" % game)

    ttf = sym["gTrainerTowerFloors"] - GBA
    mixed = ttf + 3 * 8 * 4
    old = [sym["sTrainerTowerFloor_Double_8"], sym["sTrainerTowerFloor_Knockout_8"],
           sym["sTrainerTowerFloor_Double_3"], sym["sTrainerTowerFloor_Knockout_2"]]
    new = [sym["sTrainerTowerFloor_Double_Unused1"], sym["sTrainerTowerFloor_Single_Unused"],
           sym["sTrainerTowerFloor_Double_Unused2"], sym["sTrainerTowerFloor_Double_Unused3"]]
    tt_sites = []
    for slot, o, n in zip((3, 5, 6, 7), old, new):
        a = mixed + slot * 4
        if struct.unpack_from("<I", rom, a)[0] != o:
            raise SystemExit("%s: Trainer Tower mixed slot %d is not the expected floor" % (game, slot + 1))
        tt_sites.append(site(a, u32(o), u32(n), "gTrainerTowerFloors[MIXED][%d]: reused floor -> unused native floor" % slot))

    feats = [
        {"id": "F9-postgame-hook", "method": "asm", "verdict": "applied", "func": "ClearTempFieldEventData",
         "where": ["ClearTempFieldEventData+0x38 (0x%08X): bl FlagClear(0x842) -> bl trampoline" % (GBA + bl_site),
                   "DisableNationalPokedex_RSE (0x%08X, static, never called) becomes a 12-byte trampoline" % (GBA + tramp),
                   "PostgameHook in the cave: FlagClear(0x842) as before, then, only with FLAG_SYS_GAME_CLEAR, clears the "
                   "flags of the F10/F11/F12 lists and re-arms the roamer (F12b)"],
         "sites": [site(bl_site, rom[bl_site:bl_site + 4], thumb_bl(GBA + bl_site, GBA + tramp),
                        "bl FlagClear -> bl PostgameHook trampoline"),
                   site(tramp, tramp_pre, tramp_post, "ldr r3,[pc]; bx r3; .word PostgameHook|1"),
                   cave_site(OFF_CODE, code, "PostgameHook routine (src/postgame_hook.s)")],
         "notes": ["Runs on every map load from a warp or a camera transition, before the map's ON_TRANSITION script, "
                   "so the regenerated objects and statics are shown by the map's own scripts",
                   "Each list ends with 0xFFFF; a carved list feature leaves 0xFFFF (the free cave) and the routine skips it"]},
        {"id": "F10-postgame-items", "method": "data", "verdict": "applied", "func": "PostgameHook list 1",
         "where": ["%d flags: single-copy TM balls, hidden TMs, vitamins and Rare Candies at their spots, the 8 gym "
                   "leader TM flags, the other TM givers, Giovanni's hide flag and the Silph Master Ball flag" % len(items)],
         "sites": [cave_site(OFF_ITEMS, flag_list(items), "item flags cleared after the Champion on each map load")]},
        {"id": "F11-postgame-legendaries", "method": "data", "verdict": "applied", "func": "PostgameHook list 2",
         "where": ["FOUGHT/FLEW_AWAY flags of Mewtwo, Articuno, Zapdos, Moltres, Lugia, Ho-Oh, Deoxys"],
         "sites": [cave_site(OFF_LEGENDS, flag_list(legends), "legendary flags cleared after the Champion on each map load")]},
        {"id": "F12-postgame-statics", "method": "data", "verdict": "applied", "func": "PostgameHook list 3 and roamer switch",
         "where": ["Snorlax (Route 12, Route 16) hide flags and the two Power Plant Electrode flags",
                   "roamer switch word = 1: on a map load in map group 3 (Kanto routes) after the Champion, an inactive "
                   "roamer that was started once (species != 0) is started again by InitRoamer"],
         "sites": [cave_site(OFF_STATICS, flag_list(statics), "static encounter flags cleared after the Champion"),
                   cave_site(OFF_ROAMER, u16(1), "roamer re-arm switch")]},
        {"id": "F13-postgame-mystery-gift-man", "method": "script", "verdict": "applied",
         "func": "CableClub_EventScript_HideOrShowMysteryGiftMan, CableClub_EventScript_MysteryGiftMan",
         "where": ["The Pokemon Center 2F Mystery Gift deliveryman is shown after the Champion",
                   "After the Champion each talk runs the next native Mystery Event script: Aurora Ticket, Mystic "
                   "Ticket, Surf Pichu egg (only while FLAG_MYSTERY_GIFT_DONE is clear), a saved Wonder Card script, "
                   "then the Altering Cave rumor (moves VAR_ALTERING_CAVE_WILD_SET to the next set)",
                   "Before the Champion the man behaves exactly as before"],
         "sites": [site(hos_ptr, rom[hos_ptr:hos_ptr + 4], u32(base + OFF_HIDECAVE),
                        "goto_if_eq FALSE, EventScript_HideMysteryGiftMan -> PostgameHideOrShow"),
                   site(mgm, rom[mgm:mgm + 5], goto(base + OFF_DISPATCH), "first command -> goto PostgameMysteryGift"),
                   cave_site(OFF_HIDECAVE, hidecave, "PostgameHideOrShow script"),
                   cave_site(OFF_DISPATCH, dispatch, "PostgameMysteryGift dispatcher script")]},
        {"id": "F14-trainer-tower-unused-floors", "method": "data", "verdict": "applied", "func": "gTrainerTowerFloors",
         "where": ["Mixed challenge floors 4, 6, 7, 8 use the four native floors no table names "
                   "(Double_Unused1, Single_Unused, Double_Unused2, Double_Unused3)"],
         "sites": tt_sites},
    ]
    base_recipe = json.load(open(os.path.join(HU, "recipes", "gen3_frlg", g["recipe"])))
    r = copy.deepcopy(base_recipe)
    r["id"] = g["id"]
    r["producer"] = {"stream": "postgame-frlg", "label": "draft-postgame-frlg", "report": "none (draft)",
                     "date": "2026-12-01"}
    r["build"]["inputs"] = [os.path.join(CLEAN, g["rom"])]
    r["build"]["command"] = "g3_inplace.py %s --out <work out dir>" % os.path.basename(g["recipe"]).replace(".json", "-postgame.json")
    r["result"] = {"file": g["file"], "liveSafeSubset": base_recipe["result"].get("liveSafeSubset", "F1-F5")}
    r["caves"] = list(r.get("caves", [])) + [{"rom": "0x%06X" % CAVE, "len": CAVE_LEN,
                                               "evidence": "0xFF run 0x71A23C..0xD00000 of the retail dump, after the last "
                                                           "linked section; nothing points into it"}]
    r["features"] = r["features"] + feats
    r["postgame"] = {"parent": base_recipe["id"], "parentResultSha1": base_recipe["result"].get("sha1"),
                     "tables": "gen/tables.json", "status": "DRAFT, built only, never played"}
    return r


def main():
    tables = json.load(open(os.path.join(HERE, "tables.json")))
    outdir = os.path.join(WORK, "recipes")
    os.makedirs(outdir, exist_ok=True)
    for game in ("fr", "lg"):
        r = make(game, tables)
        p = os.path.join(outdir, GAMES[game]["recipe"].replace(".json", "-postgame.json"))
        with open(p, "w") as f:
            json.dump(r, f, indent=1)
            f.write("\n")
        n = sum(len(f.get("sites", [])) for f in r["features"])
        print("%s: %s, %d features, %d sites" % (game, p, len(r["features"]), n))


if __name__ == "__main__":
    main()
