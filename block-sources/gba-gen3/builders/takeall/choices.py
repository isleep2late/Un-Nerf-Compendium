#!/usr/bin/env python3
import argparse
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PG = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame"
GBA = 0x08000000
FRLG_ROOT = "/home/gyarados/AI/Games/Pokemon/pret decomps/src/pokefirered-master"
RS_ROOT = os.path.join(PG, "ruby-sapphire", "ref", "pokeruby")
RS_CHARMAP = os.path.expanduser("~/AI/pret/pokeruby/charmap.txt")
EM_ROOT = os.path.join(PG, "emerald", "pokeemerald-ref")
CLEAN = "/home/gyarados/AI/Games/Pokemon/Pokemon ROMs/Clean"
RS_CLEAN = "/home/gyarados/AI/is2l-cloud/s8-20a-rs-work/in"

PG_FLAGS_RSE = {"PG_FLAG_STARTER_0": 0x30, "PG_FLAG_STARTER_1": 0x31, "PG_FLAG_STARTER_2": 0x32,
                "PG_FLAG_TOOTH": 0x33, "PG_FLAG_SCALE": 0x34}

TEXTS_RSE = {
    "PgCh_Text_TakeStarter": r"A POKé BALL with {STR_VAR_1}\nis still in PROF. BIRCH's BAG.\pTake {STR_VAR_1}?$",
    "PgCh_Text_Received": r"{PLAYER} received {STR_VAR_1}!$",
    "PgCh_Text_NoRoom": r"There's no more room for POKéMON!\nThe POKéMON BOX is full.$",
    "PgCh_Text_SentToPC": r"{STR_VAR_1} was transferred to\nsomeone's PC.$",
    "PgSt_Text_Ask": r"No other game is linked.\pWould you like to trade with\nyourself?$",
    "PgSt_Text_Mail": r"A POKéMON holding MAIL can't be\ntraded with yourself.$",
}
TEXTS_FRLG = {k: TEXTS_RSE[k] for k in ("PgSt_Text_Ask", "PgSt_Text_Mail")}

GAMES = {
    "fr": {"family": "frlg", "root": FRLG_ROOT, "elf": os.path.join(FRLG_ROOT, "pokefirered.elf"),
           "define": "FIRERED", "src": "frlg.s", "cave": 0x08C90000, "charmap": os.path.join(FRLG_ROOT, "charmap.txt"),
           "clean": os.path.join(CLEAN, "Pokemon - FireRed Version (USA).gba"),
           "cleanSha1": "41cb23d8dccc8ebd7c649cd8fbb58eeace6e2fdc", "texts": TEXTS_FRLG},
    "lg": {"family": "frlg", "root": FRLG_ROOT, "elf": os.path.join(FRLG_ROOT, "pokeleafgreen.elf"),
           "define": "LEAFGREEN", "src": "frlg.s", "cave": 0x08C90000, "charmap": os.path.join(FRLG_ROOT, "charmap.txt"),
           "clean": os.path.join(CLEAN, "Pokemon - LeafGreen Version (USA).gba"),
           "cleanSha1": "574fa542ffebb14be69902d1d36f1ec0a4afd71e", "texts": TEXTS_FRLG},
    "ruby": {"family": "rs", "root": RS_ROOT, "elf": os.path.join(RS_ROOT, "pokeruby.elf"),
             "define": "RUBY", "src": "rs.s", "cave": 0x086C2000, "charmap": RS_CHARMAP,
             "clean": os.path.join(RS_CLEAN, "Pokemon - Ruby Version (USA).gba"),
             "cleanSha1": "f28b6ffc97847e94a6c21a63cacf633ee5c8df1e", "texts": TEXTS_RSE},
    "sapphire": {"family": "rs", "root": RS_ROOT, "elf": os.path.join(RS_ROOT, "pokesapphire.elf"),
                 "define": "SAPPHIRE", "src": "rs.s", "cave": 0x086C2000, "charmap": RS_CHARMAP,
                 "clean": os.path.join(RS_CLEAN, "Pokemon - Sapphire Version (USA).gba"),
                 "cleanSha1": "3ccbbd45f8553c36463f13b938e833f652b793e4", "texts": TEXTS_RSE},
    "emerald": {"family": "em", "root": EM_ROOT, "elf": os.path.join(EM_ROOT, "pokeemerald.elf"),
                "define": "EMERALD", "src": "em.s", "cave": 0x08E49000, "charmap": os.path.join(EM_ROOT, "charmap.txt"),
                "clean": os.path.join(PG, "emerald", "base", "emerald-clean.gba"),
                "cleanSha1": "f3ae088181bf583e55daf962a92bb46f4f1d07b7", "texts": TEXTS_RSE},
}
CAVE_MAX = 0x1000
PG_VAR_EEVEE = 0x407A
SPECIALS = ("CloseLink", "ChoosePartyMon", "DoInGameTradeScene", "HelpSystem_Enable")


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def u16(v):
    return struct.pack("<H", v)


def u32(v):
    return struct.pack("<I", v)


def goto(dst):
    return b"\x05" + u32(dst)


def nm(elf):
    out = subprocess.run(["arm-none-eabi-nm", elf], check=True, capture_output=True, text=True).stdout
    s = {}
    for line in out.splitlines():
        p = line.split()
        if len(p) == 3:
            s.setdefault(p[2], int(p[0], 16))
    return s


def consts(cfg, headers, names):
    src = "".join('#include "%s"\n' % h for h in headers)
    src += "".join("PGV_%s %s\n" % (n, n) for n in names)
    out = subprocess.run(["arm-none-eabi-gcc", "-E", "-P", "-x", "assembler-with-cpp", "-nostdinc", "-undef",
                          "-I", os.path.join(cfg["root"], "include"), "-D", cfg["define"], "-DREVISION=0",
                          "-DENGLISH", "-DMODERN=0", "-"], input=src, check=True, capture_output=True,
                         text=True, cwd=cfg["root"]).stdout
    vals = {}
    for line in out.splitlines():
        m = re.match(r"PGV_(\w+)\s+(.+)$", line.strip())
        if m:
            vals[m.group(1)] = int(eval(m.group(2).replace("u", "")))
    missing = [n for n in names if n not in vals]
    if missing:
        raise SystemExit("constants missing: %s" % missing)
    return vals


def charmap(path):
    cm = {}
    for line in open(path, encoding="utf-8"):
        line = line.split("@")[0].strip()
        if "=" not in line:
            continue
        k, v = line.rsplit("=", 1)
        k = k.strip()
        try:
            b = bytes.fromhex(v.strip())
        except ValueError:
            continue
        if k.startswith("'") and k.endswith("'"):
            cm.setdefault(k[1:-1], b)
        elif re.match(r"^[A-Z_0-9]+$", k):
            cm.setdefault("{%s}" % k, b)
    if "\\'" in cm:
        cm.setdefault("'", cm["\\'"])
    return cm


def encode(cm, text):
    out = b""
    i = 0
    while i < len(text):
        if text[i] == "{":
            j = text.index("}", i)
            out += cm[text[i:j + 1]]
            i = j + 1
        elif text[i] == "\\":
            out += cm[text[i:i + 2]]
            i += 2
        else:
            out += cm[text[i]]
            i += 1
    if not out.endswith(b"\xff"):
        raise SystemExit("text does not end with $")
    return out


def inline_includes(path, roots, depth=0):
    if depth > 8:
        raise SystemExit("include depth")
    out = []
    for line in open(path, encoding="utf-8"):
        t = line.strip()
        if t.startswith(".include ") and '"' in t:
            name = t.split('"')[1]
            for r in [os.path.dirname(path)] + roots:
                cand = os.path.join(r, name)
                if os.path.exists(cand):
                    out.append(inline_includes(cand, roots, depth + 1))
                    break
            else:
                raise SystemExit("include not found: %s" % name)
        else:
            out.append(line)
    return "".join(out)


def assemble(cfg, defs, bdir):
    os.makedirs(bdir, exist_ok=True)
    cm = charmap(cfg["charmap"])
    with open(os.path.join(bdir, "pgtexts.inc"), "w") as f:
        for label, text in cfg["texts"].items():
            f.write("%s:\n\t.byte %s\n" % (label, ", ".join("0x%02X" % b for b in encode(cm, text))))
    src = os.path.join(HERE, "src", cfg["src"])
    pre = os.path.join(bdir, "choices.i")
    obj = os.path.join(bdir, "choices.o")
    elf = os.path.join(bdir, "choices.elf")
    binf = os.path.join(bdir, "choices.bin")
    lds = os.path.join(bdir, "choices.ld")
    root = cfg["root"]
    flat = os.path.join(bdir, "choices.flat.s")
    with open(flat, "w", encoding="utf-8") as f:
        f.write(inline_includes(src, [root, bdir]))
    with open(lds, "w") as f:
        f.write("SECTIONS\n{\n  . = 0x%08X;\n  .cave : { *(.text.cave) }\n"
                "  /DISCARD/ : { *(.comment) *(.ARM.attributes) *(.text) *(.data) *(.bss) }\n}\n" % cfg["cave"])
    if cfg["family"] == "em":
        pp = os.path.join(root, "tools", "preproc", "preproc")
        s1 = subprocess.run([pp, flat, cfg["charmap"]], check=True, capture_output=True, cwd=root).stdout
        s2 = subprocess.run(["arm-none-eabi-cpp", "-I", "include", "-"], input=s1, check=True, capture_output=True,
                            cwd=root).stdout
        s3 = subprocess.run([pp, "-ie", flat, cfg["charmap"]], input=s2, check=True, capture_output=True,
                            cwd=root).stdout
        open(pre, "wb").write(s3)
    else:
        subprocess.run(["arm-none-eabi-gcc", "-E", "-P", "-x", "assembler-with-cpp", "-nostdinc", "-undef",
                        "-iquote", os.path.join(root, "include"), "-I", os.path.join(root, "include"), "-I", root,
                        "-D", cfg["define"], "-DREVISION=0", "-DENGLISH", "-DMODERN=0", flat, "-o", pre],
                       check=True, cwd=root)
    cmd = ["arm-none-eabi-as", "-mcpu=arm7tdmi", "-I", root, "-I", bdir, "--defsym", "%s=1" % cfg["define"],
           "--defsym", "REVISION=0", "--defsym", "ENGLISH=1", "--defsym", "MODERN=0"]
    for k, v in defs.items():
        cmd += ["--defsym", "%s=0x%X" % (k, v)]
    subprocess.run(cmd + ["-o", obj, pre], check=True, cwd=root)
    subprocess.run(["arm-none-eabi-ld", "-T", lds, "--just-symbols=%s" % cfg["elf"], "-o", elf, obj], check=True)
    subprocess.run(["arm-none-eabi-objcopy", "-O", "binary", "-j", ".cave", elf, binf], check=True)
    cave = open(binf, "rb").read()
    if len(cave) > CAVE_MAX:
        raise SystemExit("cave is %d bytes, room is %d" % (len(cave), CAVE_MAX))
    csyms = {k: v for k, v in nm(elf).items() if k.startswith("PgCh_") or k.startswith("PgSt_")}
    return cave, csyms


class Sites:
    def __init__(self, rom):
        self.rom = rom
        self.list = []

    def put(self, off, post, what, pre=None):
        cur = bytes(self.rom[off:off + len(post)])
        if pre is not None and cur != pre:
            raise SystemExit("pre-image at 0x%X (%s): %s, expected %s" % (off, what, cur.hex(), pre.hex()))
        for s in self.list:
            o = int(s["rom"], 16)
            if off < o + len(bytes.fromhex(s["post"])) and o < off + len(post):
                raise SystemExit("site 0x%X overlaps 0x%X" % (off, o))
        self.list.append({"rom": "0x%06X" % off, "pre": cur.hex(), "post": post.hex(), "what": "choices: " + what})


def off(addr):
    return addr - GBA


def expect(rom, o, data, what):
    if rom[o:o + len(data)] != data:
        raise SystemExit("%s: at 0x%X have %s, expected %s" % (what, o, rom[o:o + len(data)].hex(), data.hex()))


def find_one(rom, start, length, needle, what):
    win = rom[start:start + length]
    if win.count(needle) != 1:
        raise SystemExit("%s: %s found %d times" % (what, needle.hex(), win.count(needle)))
    return start + win.index(needle)


def ptr_refs(rom, target, lo=0, hi=None):
    hi = hi or len(rom)
    p = u32(target)
    hits = []
    i = rom.find(p, lo, hi)
    while i != -1:
        hits.append(i)
        i = rom.find(p, i + 1, hi)
    return hits


def defs_frlg(cfg, rom, S):
    d = {}
    for name, lab in (("DOME", "MtMoon_B2F_EventScript_DomeFossil"), ("HELIX", "MtMoon_B2F_EventScript_HelixFossil")):
        s = off(S[lab])
        expect(rom, s, b"\x6a\x5a\x0f\x00", lab)
        if rom[s + 21] != 0x53 or rom[s + 24] != 0x44:
            raise SystemExit("%s: removeobject/additem not at +21/+24" % lab)
        d["PG_LOCALID_" + name] = struct.unpack_from("<H", rom, s + 22)[0]
    s = off(S["CeladonCity_Condominiums_RoofRoom_EventScript_GetEeveeParty"])
    expect(rom, s, b"\x53", "GetEeveeParty removeobject")
    d["PG_LOCALID_EEVEE"] = struct.unpack_from("<H", rom, s + 1)[0]
    d["PG_VAR_EEVEE"] = PG_VAR_EEVEE
    return d


def selftrade_site(P, rom, S, C, K, lab, abort):
    s = off(S[lab])
    at = find_one(rom, s, 0x100, b"\x21" + u16(K["VAR_RESULT"]) + u16(5) + b"\x06\x01" + u32(S[abort]),
                  lab + " LINKUP_FAILED")
    P.put(at + 7, u32(C["PgSt_Start"]), "Cable Club: trade-center LINKUP_FAILED (no partner, B pressed) -> PgSt_Start: "
          "asks to trade with yourself; the chosen Pokemon is copied as the partner's offer and the in-game trade "
          "scene runs, so a trade evolution happens; a Pokemon holding MAIL is refused")


def sites_frlg(cfg, rom, S, C, K):
    P = Sites(rom)
    selftrade_site(P, rom, S, C, K, "CableClub_EventScript_TradeCenter", "CableClub_EventScript_AbortLink")
    lid = struct.unpack_from("<H", rom, off(S["CeladonCity_Condominiums_RoofRoom_EventScript_GetEeveeParty"]) + 1)[0]
    for lab in ("CeladonCity_Condominiums_RoofRoom_EventScript_GetEeveeParty",
                "CeladonCity_Condominiums_RoofRoom_EventScript_GetEeveePC"):
        s = off(S[lab])
        expect(rom, s, b"\x53" + u16(lid), lab)
        P.put(s, b"\x00\x00\x00", "Celadon Condominiums roof: %s: removeobject EEVEE ball -> nop" % lab.split("_")[-1])
    s = off(S["CeladonCity_Condominiums_RoofRoom_EventScript_SetGotEevee"])
    expect(rom, s, b"\x29" + u16(K["FLAG_GOT_EEVEE"]) + b"\x6c\x02", "SetGotEevee")
    P.put(s, goto(C["PgCh_Eevee"]), "Celadon Condominiums roof: SetGotEevee -> PgCh_Eevee (the ball stays until "
          "5 EEVEE have been taken, one per evolution; VAR 0x%04X counts)" % PG_VAR_EEVEE)
    s = off(S["PalletTown_ProfessorOaksLab_EventScript_LastPokeBall"])
    expect(rom, s, b"\x0f\x00", "LastPokeBall")
    P.put(s, goto(C["PgCh_ExtraStarter"]), "Oak's lab: LastPokeBall (a ball pressed after the rival's pick) -> "
          "PgCh_ExtraStarter: Oak's own question, givemon with the game's party/PC refusal, nickname, ball removed; "
          "VAR_STARTER_MON is never touched")
    s = off(S["PalletTown_ProfessorOaksLab_EventScript_RivalTakesStarter"])
    at = find_one(rom, s, 0x30, b"\x53" + u16(K["VAR_TEMP_4"]), "RivalTakesStarter removeobject")
    P.put(at, b"\x00\x00\x00", "Oak's lab: RivalTakesStarter: removeobject RIVAL_STARTER_ID -> nop (the rival's ball stays)")
    ids = {}
    for name, lab in (("DOME", "MtMoon_B2F_EventScript_DomeFossil"), ("HELIX", "MtMoon_B2F_EventScript_HelixFossil")):
        ids[name] = struct.unpack_from("<H", rom, off(S[lab]) + 22)[0]
    for name, other, lab, cave in (("DOME", "HELIX", "MtMoon_B2F_EventScript_DomeFossil", "PgCh_DomeFossil"),
                                   ("HELIX", "DOME", "MtMoon_B2F_EventScript_HelixFossil", "PgCh_HelixFossil")):
        s = off(S[lab])
        P.put(s + 21, goto(C[cave]) + b"\x00" * 3,
              "Mt. Moon B2F %s: removeobject + additem -> goto %s (first pick: native; after a pick: the other "
              "fossil with a bag check)" % (name, cave))
        at = find_one(rom, s + 29, 0x50, b"\x53" + u16(ids[other]), lab + " removeobject other")
        P.put(at, b"\x00\x00\x00", "Mt. Moon B2F %s: removeobject %s fossil -> nop (Miguel's fossil stays)" % (name, other))
    s = off(S["CinnabarIsland_PokemonLab_ExperimentRoom_EventScript_CheckRevivedHelix"])
    expect(rom, s, b"\x2b" + u16(K["FLAG_REVIVED_HELIX"]) + b"\x06\x00", "CheckRevivedHelix")
    expect(rom, s + 9, b"\x16" + u16(K["VAR_RESULT"]) + u16(1) + b"\x03", "CheckRevivedHelix tail")
    P.put(s + 9, goto(C["PgCh_RevivedHelix"]) + b"\x00", "Cinnabar Lab: CheckRevivedHelix -> PgCh_RevivedHelix "
          "(with both Mt. Moon fossils, the lab still offers the Dome Fossil until it is revived)")
    for lab in ("SaffronCity_Dojo_EventScript_HitmonleeBall", "SaffronCity_Dojo_EventScript_HitmonchanBall"):
        s = off(S[lab])
        expect(rom, s, b"\x6a\x5a\x2b" + u16(K["FLAG_GOT_HITMON_FROM_DOJO"]) + b"\x06\x01"
               + u32(S["SaffronCity_Dojo_EventScript_AlreadyGotHitmon"]), lab)
        P.put(s + 2, b"\x00" * 9, "Saffron Dojo: %s: goto_if_set FLAG_GOT_HITMON_FROM_DOJO -> nop (the other ball "
              "stays takeable)" % lab.split("_")[-1])
    return P


def defs_rse(cfg, rom, S, K, family):
    d = dict(PG_FLAGS_RSE)
    bag = S["Route101_EventScript_14EA7F" if family == "rs" else "Route101_EventScript_BirchsBag"]
    s = off(bag)
    expect(rom, s, b"\x6a\x5a\x29" + u16(K["FLAG_SYS_POKEMON_GET"]) + b"\x29" + u16(K["FLAG_RESCUED_BIRCH"]), "BirchsBag")
    d["PG_BAG_RESUME"] = bag + 8
    if family == "rs":
        for name, lab in (("ROOT", "Route111_EventScript_150023"), ("CLAW", "Route111_EventScript_150069")):
            s = off(S[lab])
            expect(rom, s + 20, b"\x1a\x00\x80", lab + " giveitem")
            d["PG_%s_RESUME" % name] = S[lab] + 25
        d["PG_KEEP_BIKE"] = S["MauvilleCity_BikeShop_EventScript_KeepBike"]
        d["PG_COME_BACK"] = S["MauvilleCity_BikeShop_EventScript_ComeBackToSwitchBikes"]
        d["PG_CHOOSE_DIFFERENT"] = S["SlateportCity_Harbor_EventScript_ChooseDifferentTrade"]
        d["PG_TOOTH_SCRIPT"] = S["SlateportCity_Harbor_EventScript_DeepSeaTooth"]
        d["PG_SCALE_SCRIPT"] = S["SlateportCity_Harbor_EventScript_DeepSeaScale"]
        d["PG_TRADED_SCANNER"] = S["SlateportCity_Harbor_EventScript_TradedScanner"]
    for name, lab in (("ACRO_FOR_MACH", "MauvilleCity_BikeShop_EventScript_SwitchAcroForMach"),
                      ("MACH_FOR_ACRO", "MauvilleCity_BikeShop_EventScript_SwitchMachForAcro")):
        s = off(S[lab])
        expect(rom, s, b"\xc3" + bytes([K["GAME_STAT_TRADED_BIKES"]]) + b"\x0f\x00", lab)
        d["PG_TEXT_" + name] = struct.unpack_from("<I", rom, s + 4)[0]
    s = off(S["SlateportCity_Harbor_EventScript_DeepSeaTooth"])
    at = find_one(rom, s, 0x40, b"\x45" + u16(K["ITEM_SCANNER"]) + u16(1), "DeepSeaTooth removeitem")
    d["PG_TEXT_HANDED_SCANNER"] = struct.unpack_from("<I", rom, at + 7)[0]
    if family == "rs":
        spid = S["SPECIAL_sub_80834E4"]
        hits = [h for h in range(0x190000, 0x1C0000) if rom[h:h + 4] == b"\x25" + u16(spid) + b"\x27"]
        if len(hits) != 1:
            raise SystemExit("trade linkup special: %d hits" % len(hits))
        at = find_one(rom, hits[0], 0x80, b"\x21" + u16(K["VAR_RESULT"]) + u16(5) + b"\x06\x01", "rs LINKUP 5")
        d["PG_TRADE_FAIL_PTR"] = at + 7
        d["PG_ABORT_LINK"] = struct.unpack_from("<I", rom, at + 7)[0]
    if family == "em":
        for name, lab in (("ROOT", "MirageTower_4F_EventScript_RootFossil"), ("CLAW", "MirageTower_4F_EventScript_ClawFossil")):
            s = off(S[lab])
            at = find_one(rom, s, 0x60, b"\x53", lab + " removeobject")
            d["PG_LOCALID_" + name] = struct.unpack_from("<H", rom, at + 1)[0]
    if family == "em":
        names = {"CYNDAQUIL": "LittlerootTown_ProfessorBirchsLab_EventScript_SendCyndaquilToParty",
                 "TOTODILE": "LittlerootTown_ProfessorBirchsLab_EventScript_SendTotodileToParty",
                 "CHIKORITA": "LittlerootTown_ProfessorBirchsLab_EventScript_SendChikoritaToParty"}
        for name, lab in names.items():
            s = off(S[lab])
            expect(rom, s, b"\x04" + u32(S["LittlerootTown_ProfessorBirchsLab_EventScript_ReceivedJohtoStarter"]) + b"\x53", lab)
            d["PG_LOCALID_" + name] = struct.unpack_from("<H", rom, s + 6)[0]
    return d


def sites_rse(cfg, rom, S, C, K, D, family):
    P = Sites(rom)
    if family == "rs":
        P.put(D["PG_TRADE_FAIL_PTR"], u32(C["PgSt_Start"]), "Cable Club: trade-center link result 5 (no partner, B "
              "pressed) -> PgSt_Start: trade with yourself, trade evolutions happen; MAIL holders refused")
    else:
        selftrade_site(P, rom, S, C, K, "CableClub_EventScript_TradeCenter", "CableClub_EventScript_AbortLink")
        for lab, item, cave in (("MirageTower_4F_EventScript_RootFossil", "ITEM_ROOT_FOSSIL", "PgCh_MirageRoot"),
                                ("MirageTower_4F_EventScript_ClawFossil", "ITEM_CLAW_FOSSIL", "PgCh_MirageClaw")):
            s = off(S[lab])
            at = find_one(rom, s, 0x40, b"\x1a\x00\x80" + u16(K[item]), lab + " giveitem")
            P.put(at, goto(C[cave]), "Mirage Tower 4F: %s giveitem -> %s (bag check; the other fossil stays; "
                  "the tower falls after both are taken)" % (lab.split("_")[-1], cave))
    bag = S["Route101_EventScript_14EA7F" if family == "rs" else "Route101_EventScript_BirchsBag"]
    s = off(bag)
    P.put(s + 2, goto(C["PgCh_Bag"]) + b"\x00", "Route 101: Birch's bag script after lock/faceplayer -> PgCh_Bag "
          "(first talk: the native rescue scene; after it: the starters left in the bag, one yes/no each)")
    hide = "FLAG_HIDE_BIRCH_STARTERS_BAG" if family == "rs" else "FLAG_HIDE_ROUTE_101_BIRCH_STARTERS_BAG"
    at = find_one(rom, s + 8, 0x60, b"\x29" + u16(K[hide]), "BirchsBag setflag hide bag")
    P.put(at, b"\x00\x00\x00", "Route 101: setflag %s -> nop (the bag stays on Route 101)" % hide)

    if family == "rs":
        for name, other, lab, cave in (("ROOT", "CLAW", "Route111_EventScript_150023", "PgCh_FossilRootCheck"),
                                       ("CLAW", "ROOT", "Route111_EventScript_150069", "PgCh_FossilClawCheck")):
            s = off(S[lab])
            P.put(s + 20, goto(C[cave]), "Route 111 %s fossil: giveitem's first setorcopyvar -> %s (checkitemspace; "
                  "the game's bag-full text instead of losing the fossil)" % (name, cave))
            at = find_one(rom, s + 25, 0x30, b"\x29" + u16(K["FLAG_HIDE_%s_FOSSIL" % other]), lab + " setflag other")
            P.put(at, b"\x00\x00\x00", "Route 111 %s fossil: setflag FLAG_HIDE_%s_FOSSIL -> nop" % (name, other))
            mv = find_one(rom, at, 0x30, b"\x4f", lab + " applymovement")
            oid = struct.unpack_from("<H", rom, mv + 1)[0]
            expect(rom, mv + 7, b"\x51\x00\x00\x53" + u16(oid), lab + " waitmovement/removeobject other")
            P.put(mv, b"\x00" * 13, "Route 111 %s fossil: the other fossil's sink movement and removeobject -> nop "
                  "(the other fossil stays on the sand)" % name)
    for lab, cave in (("MauvilleCity_BikeShop_EventScript_SwitchAcroForMach", "PgCh_SwitchAcroForMach"),
                      ("MauvilleCity_BikeShop_EventScript_SwitchMachForAcro", "PgCh_SwitchMachForAcro")):
        sb = off(S["MauvilleCity_BikeShop_EventScript_SwitchBikes"])
        at = find_one(rom, sb, 0x40, b"\x06\x01" + u32(S[lab]), "SwitchBikes -> " + lab)
        P.put(at + 2, u32(C[cave]), "Rydel: SwitchBikes goto_if_eq %s -> %s (the old bike is kept, so both "
              "bikes can be held; with both, Rydel's 'happy you like it' line)" % (lab.split("_")[-1], cave))
    for lab, cave, done in (("SlateportCity_Harbor_EventScript_DeepSeaTooth", "PgCh_Tooth", "PgCh_ToothDone"),
                            ("SlateportCity_Harbor_EventScript_DeepSeaScale", "PgCh_Scale", "PgCh_ScaleDone")):
        hits = [h for h in ptr_refs(rom, S[lab], 0, 0x800000) if rom[h - 2:h] == b"\x06\x01"]
        if len(hits) != 1:
            raise SystemExit("%s: %d goto_if_eq references" % (lab, len(hits)))
        P.put(hits[0], u32(C[cave]), "Capt. Stern: scanner trade case -> %s (an item already taken says "
              "'which one do you want?')" % cave)
        s = off(S[lab])
        at = find_one(rom, s, 0x40, b"\x45" + u16(K["ITEM_SCANNER"]) + u16(1), lab + " removeitem")
        expect(rom, at + 5, b"\x0f\x00", lab + " loadword")
        expect(rom, at + 11, b"\x09\x04\x29" + u16(K["FLAG_EXCHANGED_SCANNER"]) + b"\x05"
               + u32(S["SlateportCity_Harbor_EventScript_TradedScanner"]), lab + " tail")
        P.put(at, goto(C[done]) + b"\x00" * 11, "Capt. Stern: %s after the item: removeitem SCANNER, msgbox, "
              "setflag FLAG_EXCHANGED_SCANNER -> %s (the SCANNER is kept until both items are taken)" % (lab.split("_")[-1], done))

    if family == "em":
        for lab, cave, n in (("LittlerootTown_ProfessorBirchsLab_EventScript_SetJohtoStarterLayout", "PgCh_JohtoClear", 2),
                             ("LittlerootTown_ProfessorBirchsLab_EventScript_SetAfterJohtoStarterLayout", "PgCh_JohtoAfter", 1)):
            hits = [h for h in ptr_refs(rom, S[lab], 0, 0x800000)
                    if rom[h - 1] == 0x05 or (rom[h - 2] == 0x06 and rom[h - 1] in (1, 4))]
            if len(hits) != n:
                raise SystemExit("%s: %d script references, expected %d" % (lab, len(hits), n))
            for h in hits:
                P.put(h, u32(C[cave]), "Birch's lab: goto %s -> %s" % (lab.split("_")[-1], cave))
        for lab in ("LittlerootTown_ProfessorBirchsLab_EventScript_Cyndaquil",
                    "LittlerootTown_ProfessorBirchsLab_EventScript_Totodile",
                    "LittlerootTown_ProfessorBirchsLab_EventScript_Chikorita"):
            s = off(S[lab])
            expect(rom, s, b"\x6c\x21" + u16(K["VAR_DEX_UPGRADE_JOHTO_STARTER_STATE"]) + u16(6) + b"\x06\x04"
                   + u32(S["LittlerootTown_ProfessorBirchsLab_EventScript_AlreadyChoseJohtoStarter"]), lab)
            P.put(s + 8, u32(S[lab] + 12), "Birch's lab: %s ball: goto_if_ge JOHTO_STARTER_STATE 6, "
                  "AlreadyChoseJohtoStarter -> the next command (a ball left on the table can be taken)" % lab.split("_")[-1])
    return P


HEADERS = {"frlg": ["constants/global.h", "constants/flags.h", "constants/vars.h", "constants/items.h"],
           "rs": ["constants/global.h", "constants/flags.h", "constants/vars.h", "constants/items.h", "constants/game_stat.h"],
           "em": ["constants/global.h", "constants/flags.h", "constants/vars.h", "constants/items.h", "constants/game_stat.h"]}
NAMES = {"frlg": ["VAR_TEMP_4", "FLAG_REVIVED_HELIX", "VAR_RESULT", "FLAG_GOT_HITMON_FROM_DOJO", "FLAG_GOT_EEVEE"],
         "rs": ["FLAG_SYS_POKEMON_GET", "FLAG_RESCUED_BIRCH", "FLAG_HIDE_BIRCH_STARTERS_BAG", "FLAG_HIDE_ROOT_FOSSIL",
                "FLAG_HIDE_CLAW_FOSSIL", "ITEM_SCANNER", "FLAG_EXCHANGED_SCANNER", "GAME_STAT_TRADED_BIKES", "VAR_RESULT"],
         "em": ["FLAG_SYS_POKEMON_GET", "FLAG_RESCUED_BIRCH", "FLAG_HIDE_ROUTE_101_BIRCH_STARTERS_BAG", "ITEM_SCANNER",
                "FLAG_EXCHANGED_SCANNER", "GAME_STAT_TRADED_BIKES", "VAR_DEX_UPGRADE_JOHTO_STARTER_STATE",
                "FLAG_UNUSED_0x030", "FLAG_UNUSED_0x034", "VAR_RESULT", "ITEM_ROOT_FOSSIL", "ITEM_CLAW_FOSSIL"]}


def build(game, bdir):
    cfg = GAMES[game]
    fam = cfg["family"]
    rom = open(cfg["clean"], "rb").read()
    if sha1(rom) != cfg["cleanSha1"]:
        raise SystemExit("%s: clean dump SHA-1 mismatch" % game)
    S = nm(cfg["elf"])
    K = consts(cfg, HEADERS[fam], NAMES[fam])
    if fam == "em" and (K["FLAG_UNUSED_0x030"], K["FLAG_UNUSED_0x034"]) != (0x30, 0x34):
        raise SystemExit("unused flag constants moved")
    co = off(cfg["cave"])
    if rom[co:co + CAVE_MAX] != b"\xff" * CAVE_MAX:
        raise SystemExit("%s: the choices cave is not free in the clean dump" % game)
    if fam == "frlg":
        D = defs_frlg(cfg, rom, S)
        D["PG_FOSSIL_RESUME"] = 29
    else:
        D = defs_rse(cfg, rom, S, K, fam)
    for n in SPECIALS:
        if "SPECIAL_" + n in S:
            D["PGS_" + n] = S["SPECIAL_" + n]
    cave, C = assemble(cfg, D, os.path.join(bdir, game))
    if fam == "frlg":
        P = sites_frlg(cfg, rom, S, C, K)
    else:
        P = sites_rse(cfg, rom, S, C, K, D, fam)
    P.put(co, cave, "choices cave (src/%s)" % cfg["src"], pre=b"\xff" * len(cave))
    out = {"game": game, "clean": cfg["cleanSha1"], "cave": {"addr": "0x%08X" % cfg["cave"], "len": len(cave),
                                                            "sha1": sha1(cave)},
           "caveSymbols": {k: "0x%08X" % v for k, v in sorted(C.items())},
           "defs": {k: "0x%X" % v for k, v in sorted(D.items())},
           "sites": P.list}
    return out


def apply(rom, sites, check_pre=True):
    r = bytearray(rom)
    for s in sites:
        o = int(s["rom"], 16)
        pre = bytes.fromhex(s["pre"])
        post = bytes.fromhex(s["post"])
        if check_pre and bytes(r[o:o + len(pre)]) != pre:
            raise SystemExit("apply: pre-image mismatch at 0x%X (%s)" % (o, s["what"]))
        r[o:o + len(post)] = post
    return bytes(r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("games", nargs="+")
    ap.add_argument("--build", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for g in a.games:
        r = build(g, a.build)
        p = os.path.join(a.out, "choices-%s.json" % g)
        with open(p, "w") as f:
            json.dump(r, f, indent=1)
            f.write("\n")
        print("%s: %d sites, cave %d bytes sha1 %s -> %s" % (g, len(r["sites"]), r["cave"]["len"], r["cave"]["sha1"], p))


if __name__ == "__main__":
    main()
