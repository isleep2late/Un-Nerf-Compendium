#!/usr/bin/env python3
import argparse
import copy
import hashlib
import json
import os
import re
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PG = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(PG, "frlg", "hack-unnerf", "tools"))
import romio

GBA = 0x08000000
CLEAN = "/home/gyarados/AI/Games/Pokemon/Pokemon ROMs/Clean"
RS_IN = "/home/gyarados/AI/is2l-cloud/s8-20a-rs-work/in"
FRLG_ROOT = "/home/gyarados/AI/Games/Pokemon/pret decomps/src/pokefirered-master"
RS_ROOT = os.path.join(PG, "ruby-sapphire", "ref", "pokeruby")
EM_ROOT = os.path.join(PG, "emerald", "pokeemerald-ref")
FRLG = os.path.join(PG, "frlg")
RS = os.path.join(PG, "ruby-sapphire")
EM = os.path.join(PG, "emerald")

TABLE_LEN = 6 * 256 * 4 + 4
CAVE_LEN = 0x2000

GAMES = {
    "fr": {"family": "frlg", "elf": os.path.join(FRLG_ROOT, "pokefirered.elf"),
           "clean": os.path.join(CLEAN, "Pokemon - FireRed Version (USA).gba"),
           "cleanSha1": "41cb23d8dccc8ebd7c649cd8fbb58eeace6e2fdc", "revision": "USA rev 0", "name": "FireRed",
           "bases": {"unnerf": os.path.join(FRLG, "out-q4", "fr", "firered-usa-r0+unnerf+choices.gba")},
           "postgame": {"unnerf": (os.path.join(FRLG, "out-q4", "fr", "firered-usa-r0+unnerf+postgame.from-unnerf.ips"),
                                   os.path.join(FRLG, "out-q4", "fr", "firered-usa-r0+unnerf+postgame.gba"))},
           "recipe": os.path.join(FRLG, "recipes", "firered-r0-choices.json"), "recipeStem": "firered-usa-r0+unnerf+choices+caps",
           "hu": os.path.join(FRLG, "hack-unnerf"), "fid": ("F20-level255", "F21-evtotal"), "cave": 0xCA0000},
    "lg": {"family": "frlg", "elf": os.path.join(FRLG_ROOT, "pokeleafgreen.elf"),
           "clean": os.path.join(CLEAN, "Pokemon - LeafGreen Version (USA).gba"),
           "cleanSha1": "574fa542ffebb14be69902d1d36f1ec0a4afd71e", "revision": "USA rev 0", "name": "LeafGreen",
           "bases": {"unnerf": os.path.join(FRLG, "out-q4", "lg", "leafgreen-usa-r0+unnerf+choices.gba")},
           "postgame": {"unnerf": (os.path.join(FRLG, "out-q4", "lg", "leafgreen-usa-r0+unnerf+postgame.from-unnerf.ips"),
                                   os.path.join(FRLG, "out-q4", "lg", "leafgreen-usa-r0+unnerf+postgame.gba"))},
           "recipe": os.path.join(FRLG, "recipes", "leafgreen-r0-choices.json"), "recipeStem": "leafgreen-usa-r0+unnerf+choices+caps",
           "hu": os.path.join(FRLG, "hack-unnerf"), "fid": ("F20-level255", "F21-evtotal"), "cave": 0xCA0000},
    "ruby": {"family": "rs", "elf": os.path.join(RS_ROOT, "pokeruby.elf"),
             "clean": os.path.join(RS_IN, "Pokemon - Ruby Version (USA).gba"),
             "cleanSha1": "f28b6ffc97847e94a6c21a63cacf633ee5c8df1e", "revision": "USA rev 0", "name": "Ruby",
             "bases": {"unnerf": os.path.join(RS, "out-q3", "ruby-en-r0+unnerf+choices.gba"),
                       "unnerf-published": os.path.join(RS, "out-q3", "ruby-en-r0+unnerf-published+choices.gba")},
             "postgame": {"unnerf": (os.path.join(RS, "out-q3", "ruby-en-r0.postgame.ips"),
                                     os.path.join(RS, "out-q3", "ruby-en-r0+unnerf+postgame.gba")),
                          "unnerf-published": (os.path.join(RS, "out-q3", "ruby-en-r0.postgame.ips"),
                                               os.path.join(RS, "out-q3", "ruby-en-r0+unnerf-published+postgame.gba"))},
             "recipe": os.path.join(RS, "recipes", "ruby-r0-choices.json"), "recipeStem": "ruby-en-r0+unnerf+choices+caps",
             "hu": os.path.join(RS, "hack-unnerf"), "fid": ("F12-level255", "F13-evtotal"), "cave": 0x6C4000},
    "sapphire": {"family": "rs", "elf": os.path.join(RS_ROOT, "pokesapphire.elf"),
                 "clean": os.path.join(RS_IN, "Pokemon - Sapphire Version (USA).gba"),
                 "cleanSha1": "3ccbbd45f8553c36463f13b938e833f652b793e4", "revision": "USA rev 0", "name": "Sapphire",
                 "bases": {"unnerf": os.path.join(RS, "out-q3", "sapphire-en-r0+unnerf+choices.gba"),
                           "unnerf-published": os.path.join(RS, "out-q3", "sapphire-en-r0+unnerf-published+choices.gba")},
                 "postgame": {"unnerf": (os.path.join(RS, "out-q3", "sapphire-en-r0.postgame.ips"),
                                         os.path.join(RS, "out-q3", "sapphire-en-r0+unnerf+postgame.gba")),
                              "unnerf-published": (os.path.join(RS, "out-q3", "sapphire-en-r0.postgame.ips"),
                                                   os.path.join(RS, "out-q3", "sapphire-en-r0+unnerf-published+postgame.gba"))},
                 "recipe": os.path.join(RS, "recipes", "sapphire-r0-choices.json"), "recipeStem": "sapphire-en-r0+unnerf+choices+caps",
                 "hu": os.path.join(RS, "hack-unnerf"), "fid": ("F12-level255", "F13-evtotal"), "cave": 0x6C4000},
    "emerald": {"family": "em", "elf": os.path.join(EM_ROOT, "pokeemerald.elf"),
                "clean": os.path.join(EM, "base", "emerald-clean.gba"),
                "cleanSha1": "f3ae088181bf583e55daf962a92bb46f4f1d07b7", "revision": "USA/Europe", "name": "Emerald",
                "bases": {"unnerf": os.path.join(EM, "out-q4", "Emerald_UnNerf_AllChoices.gba")},
                "postgame": {"unnerf": (os.path.join(EM, "out-q4", "4_Emerald_Postgame_main.ips"),
                                        os.path.join(EM, "out-q4", "Emerald_UnNerf_Postgame_main.gba"))},
                "recipe": None, "cave": 0xE4C000},
}

GETLEVEL_CMP = {
    "frlg": {"Cmd_getexp": 2, "PlayerHandleExpUpdate": 1, "OakOldManHandleExpUpdate": 1, "PokedudeHandleExpUpdate": 1,
             "PokemonUseItemEffects": 1, "PokemonItemUseNoEffect": 1, "TakeSelectedPokemonFromDaycare": 1,
             "MoveBattleBarGraphically": 1, "ItemUseCB_RareCandy": 1, "BufferMonSkills": 1},
    "em": {"Cmd_getexp": 2, "PlayerHandleExpUpdate": 1, "PlayerPartnerHandleExpUpdate": 1, "PokemonUseItemEffects": 1,
           "TakeSelectedPokemonFromDaycare": 1, "MoveBattleBarGraphically": 1, "ItemUseCB_RareCandy": 1},
    "rs": {"atk23_getexp": 2, "PlayerHandleExpBarUpdate": 1, "PokemonUseItemEffects": 1,
           "TakeSelectedPokemonFromDaycare": 1, "sub_8045D58": 1, "DoRareCandyItemEffect": 1},
}
WHAT_GETLEVEL = {
    "Cmd_getexp": "experience gain: level-100 skip", "atk23_getexp": "experience gain: level-100 skip",
    "PlayerHandleExpUpdate": "battle exp bar: level-100 stop", "PlayerHandleExpBarUpdate": "battle exp bar: level-100 stop",
    "OakOldManHandleExpUpdate": "battle exp bar (Oak/old man controller): level-100 stop",
    "PokedudeHandleExpUpdate": "battle exp bar (Pokedude controller): level-100 stop",
    "PlayerPartnerHandleExpUpdate": "battle exp bar (partner controller): level-100 stop",
    "PokemonUseItemEffects": "Rare Candy: level-100 refusal", "PokemonItemUseNoEffect": "Rare Candy: level-100 no-effect check",
    "TakeSelectedPokemonFromDaycare": "Day Care: level-100 skip of the gained experience",
    "MoveBattleBarGraphically": "battle exp bar: empty bar at the maximum level", "sub_8045D58": "battle exp bar: empty bar at the maximum level",
    "ItemUseCB_RareCandy": "Rare Candy (party menu): level-100 refusal", "DoRareCandyItemEffect": "Rare Candy (party menu): level-100 refusal",
    "BufferMonSkills": "summary: experience to the next level shown below the maximum level",
}
FUNC_CMP = {
    "frlg": [("GetLevelFromMonExp", 100, 1, "level from experience: loop bound"),
             ("GetLevelFromBoxMonExp", 100, 1, "level from experience (boxed): loop bound"),
             ("ApplyDaycareExperience", 99, 1, "Day Care: level-up loop count"),
             ("TryIncrementMonLevel", 99, 1, "Day Care level-up: below-maximum check"),
             ("UpdateExpBarObjs", 99, 1, "summary: exp bar below the maximum level")],
    "em": [("GetLevelFromMonExp", 100, 1, "level from experience: loop bound"),
           ("GetLevelFromBoxMonExp", 100, 1, "level from experience (boxed): loop bound"),
           ("ApplyDaycareExperience", 99, 1, "Day Care: level-up loop count"),
           ("DrawExperienceProgressBar", 99, 1, "summary: exp bar below the maximum level"),
           ("PrintExpPointsNextLevel", 99, 1, "summary: experience to the next level below the maximum level")],
    "rs": [("GetLevelFromMonExp", 100, 1, "level from experience: loop bound"),
           ("GetLevelFromBoxMonExp", 100, 1, "level from experience (boxed): loop bound"),
           ("ApplyDaycareExperience", 99, 1, "Day Care: level-up loop count"),
           ("DrawExperienceProgressBar", 99, 1, "summary: exp bar below the maximum level")],
}
MAXIDX_FUNCS = {"SetMonExpWithMaxLevelCheck", "TryIncrementMonLevel"}
EV_FUNCS = {
    "frlg": {"MonGainEVs": (1, 0, 1), "PokemonUseItemEffects": (2, 0, 2), "PokemonItemUseNoEffect": (0, 2, 0)},
    "em": {"MonGainEVs": (1, 0, 1), "PokemonUseItemEffects": (2, 0, 2)},
    "rs": {"MonGainEVs": (1, 0, 1), "PokemonUseItemEffects": (2, 0, 2)},
}
EV_RIBBON = {"AreLeadMonEVsMaxedOut", "Special_AreLeadMonEVsMaxedOut", "ScrSpecial_AreLeadMonEVsMaxedOut"}


class CapsError(Exception):
    pass


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def rd(p):
    with open(p, "rb") as f:
        return f.read()


def wr(p, b):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "wb") as f:
        f.write(b)
    os.replace(tmp, p)


INS = re.compile(r"^\s*([0-9a-f]+):\t([0-9a-f ]+?)\s*\t(\S+)(?:\t(.*))?$")
FN = re.compile(r"^([0-9a-f]{8}) <(.+)>:")


def disasm(elf, cache):
    if not os.path.exists(cache) or os.path.getmtime(cache) < os.path.getmtime(elf):
        out = subprocess.run(["arm-none-eabi-objdump", "-d", elf], check=True, capture_output=True, text=True).stdout
        wr(cache, out.encode())
    funcs = []
    cur = None
    with open(cache) as f:
        for line in f:
            m = FN.match(line)
            if m:
                cur = {"name": m.group(2), "addr": int(m.group(1), 16), "ins": []}
                funcs.append(cur)
                continue
            if cur is None:
                continue
            m = INS.match(line.rstrip("\n"))
            if m:
                ops = (m.group(4) or "").split("@")[0].strip()
                cur["ins"].append({"a": int(m.group(1), 16), "m": m.group(3), "o": ops})
    return funcs


def symbols(elf):
    out = subprocess.run(["arm-none-eabi-nm", elf], check=True, capture_output=True, text=True).stdout
    s = {}
    for line in out.splitlines():
        p = line.split()
        if len(p) == 3:
            s.setdefault(p[2], int(p[0], 16))
    return s


def imm_of(ins, mnem, reg=None):
    if ins["m"] != mnem:
        return None
    m = re.match(r"(r\d+), (?:(r\d+), )?#(\d+)$", ins["o"])
    if not m:
        return None
    if reg is not None and m.group(1) != reg:
        return None
    return m.group(1), m.group(2), int(m.group(3))


class Sites:
    def __init__(self, rom, block):
        self.rom = rom
        self.block = block
        self.list = []

    def hw(self, addr):
        return struct.unpack_from("<H", self.rom, addr - GBA)[0]

    def put(self, addr, post, what, func):
        off = addr - GBA
        pre = bytes(self.rom[off:off + len(post)])
        if pre == post:
            raise CapsError("%s: site 0x%X already holds the patched bytes" % (self.block, addr))
        for s in self.list:
            if s["off"] < off + len(post) and off < s["off"] + len(s["post"]):
                raise CapsError("%s: sites overlap at 0x%X" % (self.block, addr))
        self.list.append({"off": off, "pre": pre, "post": bytes(post), "what": what, "func": func})

    def put_hw(self, addr, new, what, func):
        self.put(addr, struct.pack("<H", new), what, func)


def set_imm8(hw, imm):
    return (hw & 0xFF00) | imm


def set_shift(hw, sh):
    return (hw & ~(0x1F << 6)) | (sh << 6)


def set_cond(hw, cond):
    return (hw & 0xF0FF) | (cond << 8)


def exp_formula(g, n):
    c = n * n * n
    if g == 0:
        return c
    if g == 1:
        if n <= 50:
            return (100 - n) * c // 50
        if n <= 68:
            return (150 - n) * c // 100
        if n <= 98:
            return ((1911 - 10 * n) // 3) * c // 500
        if n <= 100:
            return (160 - n) * c // 100
        return 3 * c // 5
    if g == 2:
        if n <= 15:
            return ((n + 1) // 3 + 24) * c // 50
        if n <= 36:
            return (n + 14) * c // 50
        return ((n // 2) + 32) * c // 50
    if g == 3:
        return 6 * c // 5 - 15 * n * n + 100 * n - 140
    if g == 4:
        return 4 * c // 5
    if g == 5:
        return 5 * c // 4
    raise ValueError(g)


def build_table(rom, tab, family):
    old = [list(struct.unpack_from("<101I", rom, tab - GBA + g * 404)) for g in range(6)]
    new = []
    for g in range(6):
        if exp_formula(g, 100) != old[g][100]:
            raise CapsError("growth %d: formula at 100 gives %d, ROM has %d" % (g, exp_formula(g, 100), old[g][100]))
        row = old[g] + [exp_formula(g, n) for n in range(101, 256)]
        for n in range(1, 256):
            if row[n] < row[n - 1] or row[n] > 0xFFFFFFFF:
                raise CapsError("growth %d not rising or too large at %d" % (g, n))
        if family == "rs":
            row[0] = 0xFFFFFFFF
        new.append(row)
    pad = 0xFFFFFFFF if family == "rs" else 0
    return struct.pack("<%dI" % (6 * 256 + 1), *(sum(new, []) + [pad])), new


def level255_sites(g, rom, funcs, syms, newtab):
    fam = g["family"]
    S = Sites(rom, "LEVEL255")
    tab = syms["gExperienceTables"]
    lit = "0x%08x" % tab
    refs = [(f, i) for f in funcs for i in f["ins"] if i["m"] == ".word" and i["o"] == lit]
    rom_refs = {o for o in range(0, len(rom) - 3, 4) if struct.unpack_from("<I", rom, o)[0] == tab}
    if rom_refs != {i["a"] - GBA for _, i in refs}:
        raise CapsError("gExperienceTables: ROM pointers %d, disassembly literals %d" % (len(rom_refs), len(refs)))
    for o in range(0, len(rom) - 3, 4):
        w = struct.unpack_from("<I", rom, o)[0]
        if tab < w < tab + 6 * 404 and (rom[o + 3] == 0x08):
            fn = [f["name"] for f in funcs if any(i["a"] == o + GBA and i["m"] == ".word" for i in f["ins"])]
            if fn:
                raise CapsError("pointer into gExperienceTables (+0x%X) at 0x%X in %s" % (w - tab, o, fn))
    for f, i in refs:
        S.put(i["a"], struct.pack("<I", newtab), "gExperienceTables pointer -> extended table (256 levels per curve)", f["name"])
    tabfuncs = []
    for f, _ in refs:
        if f not in tabfuncs:
            tabfuncs.append(f)
    for f in tabfuncs:
        n = 0
        L = f["ins"]
        for k, i in enumerate(L[:-1]):
            a = imm_of(i, "movs")
            if not a:
                continue
            nx = imm_of(L[k + 1], "lsls")
            if not nx or nx[0] != a[0] or nx[1] != a[0] or nx[2] != 1:
                continue
            if a[2] == 202:
                S.put_hw(i["a"], set_imm8(S.hw(i["a"]), 128), "curve stride 404 -> 1024 bytes (movs)", f["name"])
                S.put_hw(L[k + 1]["a"], set_shift(S.hw(L[k + 1]["a"]), 3), "curve stride 404 -> 1024 bytes (lsls)", f["name"])
                n += 1
            elif a[2] == 200:
                if f["name"] not in MAXIDX_FUNCS:
                    raise CapsError("index 400 in %s at 0x%X (not a known maximum-level index)" % (f["name"], i["a"]))
                S.put_hw(i["a"], set_imm8(S.hw(i["a"]), 255), "table[curve][MAX_LEVEL] 100 -> 255 (movs)", f["name"])
                S.put_hw(L[k + 1]["a"], set_shift(S.hw(L[k + 1]["a"]), 2), "table[curve][MAX_LEVEL] 100 -> 255 (lsls)", f["name"])
        if n == 0:
            raise CapsError("%s reads gExperienceTables with no stride 404 found" % f["name"])
    found = {}
    left = []
    for f in funcs:
        L = f["ins"]
        for k, i in enumerate(L):
            if i["m"] != "bl" or not re.search(r"<Get(Box)?MonData2?>", i["o"]):
                continue
            if not any(imm_of(y, "movs", "r1") and imm_of(y, "movs", "r1")[2] == 56 for y in L[max(0, k - 4):k]):
                continue
            for y in L[k + 1:k + 5]:
                c = imm_of(y, "cmp")
                if c and c[2] in (99, 100):
                    if f["name"] in GETLEVEL_CMP[fam]:
                        S.put_hw(y["a"], set_imm8(S.hw(y["a"]), 255 if c[2] == 100 else 254),
                                 WHAT_GETLEVEL[f["name"]] + " (cmp #%d -> #%d)" % (c[2], 255 if c[2] == 100 else 254), f["name"])
                        found[f["name"]] = found.get(f["name"], 0) + 1
                    else:
                        left.append("%s 0x%X cmp #%d" % (f["name"], y["a"], c[2]))
                    break
    if found != GETLEVEL_CMP[fam]:
        raise CapsError("GetMonData(LEVEL) checks found %s, expected %s" % (found, GETLEVEL_CMP[fam]))
    done = {s["off"] for s in S.list}
    for name, imm, cnt, what in FUNC_CMP[fam]:
        fs = [f for f in funcs if f["name"] == name]
        if len(fs) != 1:
            raise CapsError("%s: %d functions" % (name, len(fs)))
        hits = [i for i in fs[0]["ins"] if imm_of(i, "cmp") and imm_of(i, "cmp")[2] == imm and i["a"] - GBA not in done]
        if len(hits) != cnt:
            raise CapsError("%s: %d cmp #%d, expected %d" % (name, len(hits), imm, cnt))
        for i in hits:
            S.put_hw(i["a"], set_imm8(S.hw(i["a"]), 255 if imm == 100 else 254),
                     what + " (cmp #%d -> #%d)" % (imm, 255 if imm == 100 else 254), name)
    if fam == "em":
        f = [f for f in funcs if f["name"] == "TryIncrementMonLevel"][0]
        L = f["ins"]
        hits = [k for k, i in enumerate(L) if imm_of(i, "cmp") and imm_of(i, "cmp")[2] == 100]
        if len(hits) != 1 or L[hits[0] + 1]["m"] != "bhi.n":
            raise CapsError("Emerald TryIncrementMonLevel: next-level check not found")
        i, b = L[hits[0]], L[hits[0] + 1]
        S.put_hw(i["a"], set_imm8(S.hw(i["a"]), 0), "Day Care level-up: next level > 100 check -> next level wrapped to 0 (cmp)", f["name"])
        S.put_hw(b["a"], set_cond(S.hw(b["a"]), 0), "Day Care level-up: bhi -> beq (refuse past 255)", f["name"])
    if fam == "rs":
        f = [f for f in funcs if f["name"] == "sub_8043FC0"][0]
        L = f["ins"]
        hits = [k for k, i in enumerate(L) if imm_of(i, "cmp", "r6") and imm_of(i, "cmp", "r6")[2] == 100]
        if len(hits) != 1 or L[hits[0] + 1]["m"] != "bne.n" or not imm_of(L[hits[0] + 3], "movs", "r1") \
                or imm_of(L[hits[0] + 3], "movs", "r1")[2] != 100:
            raise CapsError("R/S healthbox level text: pattern not found")
        i, b, mv = L[hits[0]], L[hits[0] + 1], L[hits[0] + 3]
        S.put_hw(i["a"], set_imm8(S.hw(i["a"]), 99), "battle healthbox level text: three digits from 100 up (cmp)", f["name"])
        S.put_hw(b["a"], set_cond(S.hw(b["a"]), 9), "battle healthbox level text: bne -> bls", f["name"])
        S.put_hw(mv["a"], 0x1C31, "battle healthbox level text: print the level, not the constant 100", f["name"])
    return S, left


def evtotal_sites(g, rom, funcs):
    fam = g["family"]
    S = Sites(rom, "EVTOTAL")
    for name, (n32, n32hi, nmov) in EV_FUNCS[fam].items():
        fs = [f for f in funcs if f["name"] == name]
        if len(fs) != 1:
            raise CapsError("%s: %d functions" % (name, len(fs)))
        L = fs[0]["ins"]
        c32 = c32hi = cmov = 0
        for k, i in enumerate(L):
            if i["m"] == ".word" and i["o"] == "0x000001fd":
                S.put(i["a"], struct.pack("<I", 0x5FF), "EV total check 509 -> 1535 (literal)", name)
                c32 += 1
            elif i["m"] == ".word" and i["o"] == "0x01fd0000":
                S.put(i["a"], struct.pack("<I", 0x05FF0000), "EV total check 509 -> 1535 (literal, shifted)", name)
                c32hi += 1
            a = imm_of(i, "movs")
            if a and a[2] == 255 and k + 2 < len(L):
                nx = imm_of(L[k + 1], "lsls")
                if nx and nx[0] == a[0] and nx[1] == a[0] and nx[2] == 1 and L[k + 2]["m"] == "cmp":
                    S.put_hw(i["a"], set_imm8(S.hw(i["a"]), 192), "EV total cap 510 -> 1536 (movs)", name)
                    S.put_hw(L[k + 1]["a"], set_shift(S.hw(L[k + 1]["a"]), 3), "EV total cap 510 -> 1536 (lsls)", name)
                    cmov += 1
        if (c32, c32hi, cmov) != (n32, n32hi, nmov):
            raise CapsError("%s: EV sites %s, expected %s" % (name, (c32, c32hi, cmov), (n32, n32hi, nmov)))
    callers = set()
    for f in funcs:
        if any(i["m"] == "bl" and "<GetMonEVCount>" in i["o"] for i in f["ins"]):
            callers.add(f["name"])
    extra = callers - set(EV_FUNCS[fam]) - EV_RIBBON
    if extra:
        raise CapsError("GetMonEVCount callers not covered: %s" % sorted(extra))
    return S, sorted(callers & EV_RIBBON)


def check_free(roms, off, n):
    for name, b in roms:
        if set(b[off:off + n]) != {0xFF}:
            raise CapsError("cave 0x%X+0x%X is not free in %s" % (off, n, name))


def ips_ranges(p):
    return [(o, o + len(b)) for o, b, _ in romio.ips_decode(rd(p))]


def apply_sites(rom, sites):
    out = bytearray(rom)
    for s in sites:
        if bytes(out[s["off"]:s["off"] + len(s["pre"])]) != s["pre"]:
            raise CapsError("pre-image differs at 0x%X (%s): base has %s, clean has %s" % (
                s["off"], s["func"], bytes(out[s["off"]:s["off"] + len(s["pre"])]).hex(), s["pre"].hex()))
        out[s["off"]:s["off"] + len(s["post"])] = s["post"]
    return bytes(out)


def hdr_ok(rom):
    c = 0
    for b in rom[0xA0:0xBD]:
        c = (c - b) & 0xFF
    return ((c - 0x19) & 0xFF) == rom[0xBD]


def recipe_feature(fid, block, sites, cave, table, tabinfo):
    f = {"id": fid, "method": "asm", "verdict": "applied", "block": block,
         "func": ", ".join(sorted({s["func"] for s in sites})),
         "where": [], "sites": []}
    for s in sorted(sites, key=lambda x: x["off"]):
        f["sites"].append({"rom": "0x%06X" % s["off"], "pre": s["pre"].hex(), "post": s["post"].hex(),
                           "what": "%s: %s" % (s["func"], s["what"])})
    if block == "LEVEL255":
        f["where"] = ["Maximum level 255. Experience past 100 follows each curve's own formula (Erratic past 100: 3n^3/5, "
                      "equal to its n^3(160-n)/100 piece at 100, because that piece stops rising at 120). gExperienceTables "
                      "is rebuilt with 256 levels per curve at 0x%06X and every reader is repointed." % cave,
                      "Level-100 stops lifted: experience gain, battle exp bar, Rare Candy, Day Care, summary; "
                      "wild, trainer and battle-facility levels are retail."]
        f["cave"] = {"rom": "0x%06X" % cave, "bytes": table.hex(), "pre": ("ff" * len(table)), "sha1": sha1(table)}
        f["table"] = tabinfo
    else:
        f["where"] = ["EV total: the 510 cap in battle gains and vitamins is raised to 1536 (more than 6 x 255), so every "
                      "stat can reach 255; per-stat maximum 255 and the vitamin limit of 100 per stat stay retail; "
                      "the Effort Ribbon check (510 or more) stays retail."]
    return f


def run(game, blocks, outdir, build_dir, use_recipe=True):
    g = GAMES[game]
    fam = g["family"]
    clean = rd(g["clean"])
    if sha1(clean) != g["cleanSha1"]:
        raise CapsError("%s clean ROM SHA-1 %s" % (game, sha1(clean)))
    funcs = disasm(g["elf"], os.path.join(build_dir, game + ".dis"))
    syms = symbols(g["elf"])
    bases = {k: rd(p) for k, p in g["bases"].items()}
    roms = [("clean", clean)] + [(k, b) for k, b in bases.items()]
    for k, (ips, rom) in g["postgame"].items():
        roms.append(("postgame " + k, rd(rom)))
    check_free(roms, g["cave"], CAVE_LEN)
    newtab = GBA + g["cave"]
    table, rows = build_table(clean, syms["gExperienceTables"], fam)
    lv, left = level255_sites(g, clean, funcs, syms, newtab)
    lv.list.append({"off": g["cave"], "pre": b"\xff" * len(table), "post": table, "func": "gExperienceTables (extended)",
                    "what": "extended experience table, 6 curves x 256 levels + 1 pad word"})
    ev, ribbon = evtotal_sites(g, clean, funcs)
    chosen = []
    if "LEVEL255" in blocks:
        chosen += lv.list
    if "EVTOTAL" in blocks:
        chosen += ev.list
    report = {"game": game, "blocks": blocks, "clean": g["clean"], "cleanSha1": sha1(clean), "outputs": {},
              "levelChecksLeftRetail": left, "evRibbonLeftRetail": ribbon,
              "sites": {"LEVEL255": len(lv.list), "EVTOTAL": len(ev.list)},
              "table": {"rom": "0x%06X" % g["cave"], "len": len(table), "sha1": sha1(table),
                        "lv255": {str(i): rows[i][255] for i in range(6)},
                        "lv100": {str(i): rows[i][100] for i in range(6)}}}
    os.makedirs(outdir, exist_ok=True)
    for bk, base in bases.items():
        result = apply_sites(base, chosen)
        if not hdr_ok(result):
            raise CapsError("header check")
        tag = "" if bk == "unnerf" else "-" + bk.replace("unnerf-", "")
        stem = os.path.basename(g["bases"][bk])[:-4]
        ent = {"base": g["bases"][bk], "baseSha1": sha1(base), "resultSha1": sha1(result)}
        if not chosen:
            if result != base:
                raise CapsError("no blocks but the ROM changed")
            ent["note"] = "no blocks: the build reproduces the newest build byte for byte; nothing written"
        else:
            rp = os.path.join(outdir, stem + "+caps.gba")
            wr(rp, result)
            p1 = os.path.join(outdir, stem + "+caps.from-newest.ips")
            wr(p1, romio.ips_make(base, result))
            p2 = os.path.join(outdir, stem + "+caps.full.ips")
            wr(p2, romio.ips_make(clean, result))
            ent["files"] = {os.path.basename(x): sha1(rd(x)) for x in (rp, p1, p2)}
            pg_ips, pg_rom = g["postgame"][bk]
            pgr = ips_ranges(pg_ips)
            clash = [hex(s["off"]) for s in chosen for a, b in pgr if s["off"] < b and a < s["off"] + len(s["post"])]
            ent["postgameIps"] = os.path.basename(pg_ips)
            ent["postgameOverlap"] = clash
            if not clash:
                stacked = romio.ips_apply(result, rd(pg_ips))
                ent["postgameStackedSha1"] = sha1(stacked)
                ent["postgameStackedHeader"] = hdr_ok(stacked)
        report["outputs"][bk] = ent
    if use_recipe and g.get("recipe") and chosen:
        r = json.load(open(g["recipe"]))
        r = copy.deepcopy(r)
        r["id"] = g["recipeStem"]
        r["producer"] = {"stream": "caps-gen3", "label": "v104-quant6-C2-caps-gen3", "report": "results-logs/v104/quant6/C2-caps-gen3.md",
                         "date": "2026-12-02"}
        tabinfo = {"stride": 1024, "levels": 256, "curves": ["Medium Fast", "Erratic", "Fluctuating", "Medium Slow", "Fast", "Slow"],
                   "sentinel0": fam == "rs"}
        if "LEVEL255" in blocks:
            r["features"].append(recipe_feature(g["fid"][0], "LEVEL255", [s for s in lv.list if s["off"] != g["cave"]],
                                                g["cave"], table, tabinfo))
            r["caves"].append({"rom": "0x%06X" % g["cave"], "len": CAVE_LEN,
                               "evidence": "0xFF run in the clean dump, the newest Un-Nerf build and its post-game build; only the LEVEL255 pointers reach it"})
        if "EVTOTAL" in blocks:
            r["features"].append(recipe_feature(g["fid"][1], "EVTOTAL", ev.list, None, None, None))
        r["caps"] = {"blocks": blocks, "parent": r.get("choices", {}).get("parent"), "parentResultSha1": report["outputs"]["unnerf"]["baseSha1"],
                     "status": "DRAFT, built only, never played"}
        r["result"] = dict(r["result"])
        r["result"]["sha1"] = report["outputs"]["unnerf"]["resultSha1"]
        r["result"]["size"] = len(clean)
        rpath = os.path.join(outdir, g["recipeStem"] + ".json")
        wr(rpath, (json.dumps(r, indent=1) + "\n").encode())
        vr = copy.deepcopy(r)
        vr["build"] = dict(vr["build"])
        vr["build"]["inputs"] = [g["clean"]]
        vpath = os.path.join(build_dir, game + "-" + "-".join(blocks) + "-verify.json")
        wr(vpath, (json.dumps(vr) + "\n").encode())
        gdir = os.path.join(outdir, "recipe-build")
        os.makedirs(gdir, exist_ok=True)
        p = subprocess.run([sys.executable, os.path.join(g["hu"], "tools", "g3_inplace.py"), vpath, "--out", gdir,
                            "--stem", g["recipeStem"], "--report", os.path.join(gdir, "report.json")],
                           capture_output=True, text=True)
        rep = None
        if p.returncode == 0:
            rep = json.load(open(os.path.join(gdir, "report.json")))
        report["recipe"] = {"path": rpath, "sha1": sha1(rd(rpath)), "g3_inplace_rc": p.returncode,
                            "stderr": p.stderr.strip()[-600:],
                            "resultSha1": rep and rep["result"]["sha1"],
                            "matches": bool(rep) and rep["result"]["sha1"] == report["outputs"]["unnerf"]["resultSha1"],
                            "checks": rep and rep["checks"]}
        if not report["recipe"]["matches"]:
            raise CapsError("recipe build differs or failed: %s" % report["recipe"])
    sig = signatures(g, game, clean, lv, ev, funcs)
    report["signatures"] = sig
    wr(os.path.join(outdir, "caps-report.json"), (json.dumps(report, indent=1) + "\n").encode())
    return report


def signatures(g, game, clean, lv, ev, funcs):
    rows = []

    def row(block, s, where):
        rows.append({"game": g["name"], "revision": g["revision"], "block": block,
                     "where": "%s; running memory 0x%08X (%s)" % (where, GBA + s["off"], s["func"]),
                     "offset": "0x%06X" % s["off"], "retail_hex": s["pre"].hex() if len(s["pre"]) <= 16 else "ff*%d" % len(s["pre"]),
                     "patched_hex": s["post"].hex() if len(s["post"]) <= 16 else s["post"][:16].hex() + "... sha1 " + sha1(s["post"])})

    pick = [s for s in lv.list if s["func"] == "GetLevelFromBoxMonExp"]
    for s in sorted(pick, key=lambda x: x["off"]):
        row("LEVEL255", s, "ROM file offset")
    gx = [s for s in lv.list if s["func"] in ("Cmd_getexp", "atk23_getexp")]
    row("LEVEL255", sorted(gx, key=lambda x: x["off"])[0], "ROM file offset")
    tb = [s for s in lv.list if s["func"] == "gExperienceTables (extended)"][0]
    rows.append({"game": g["name"], "revision": g["revision"], "block": "LEVEL255",
                 "where": "ROM file offset, extended experience table, level 101 of Medium Fast; running memory 0x%08X" % (GBA + tb["off"] + 101 * 4),
                 "offset": "0x%06X" % (tb["off"] + 101 * 4), "retail_hex": "ffffffff",
                 "patched_hex": tb["post"][101 * 4:101 * 4 + 4].hex()})
    for s in sorted([s for s in ev.list if s["func"] == "MonGainEVs"], key=lambda x: x["off"]):
        row("EVTOTAL", s, "ROM file offset")
    s = sorted([s for s in ev.list if s["func"] == "PokemonUseItemEffects"], key=lambda x: x["off"])[0]
    row("EVTOTAL", s, "ROM file offset")
    return rows


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("games", nargs="+")
    ap.add_argument("--blocks", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--build", required=True)
    a = ap.parse_args(argv)
    blocks = [b for b in a.blocks.replace(",", " ").split() if b]
    for b in blocks:
        if b not in ("LEVEL255", "EVTOTAL"):
            print("unknown block %s" % b, file=sys.stderr)
            return 2
    rc = 0
    for game in a.games:
        try:
            rep = run(game, blocks, os.path.join(a.out, game), a.build)
            print("%s %s OK %s" % (game, "+".join(blocks) or "none",
                                   {k: v["resultSha1"] for k, v in rep["outputs"].items()}))
        except CapsError as e:
            print("%s REFUSED: %s" % (game, e), file=sys.stderr)
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
