#!/usr/bin/env python3
"""Independent checker for out/<game>.json (UNC REMATCH team tables).

Written separately from rematch_teams.py / idtables.py / rosters.py: the expected rosters, rewards,
type numbering and id sources below are this checker's own, parsed from the decomp/PKHeX copies in
src/ (comment values, not the generator's parser) and the Showdown snapshots in data/.

Usage: python3 -B check_teams.py [out_dir] [--determinism N] [--no-runtime]
  --determinism N : regenerate N games in-process (network/subprocess blocked) and compare bytes.
Exit 0 when nothing FAILs.
"""
import ast
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:]]
OUT = os.path.join(HERE, "out")
DET_N = 6
RUNTIME = True
i = 0
while i < len(args):
    a = args[i]
    if a == "--determinism":
        DET_N = int(args[i + 1]); i += 2; continue
    if a == "--no-runtime":
        RUNTIME = False; i += 1; continue
    OUT = a; i += 1

FAILS = []
INFO = []


def fail(game, msg):
    FAILS.append("%s: %s" % (game, msg))


def tid(s):
    return re.sub(r"[^a-z0-9]", "", str(s or "").lower())


# ── expected rosters (this checker's own list) ───────────────────────────
E = {}
K = ["brock", "misty", "lt_surge", "erika", "koga", "sabrina", "blaine", "giovanni", "lorelei", "bruno", "agatha",
     "lance", "champion"]
for g in ("red", "blue", "yellow", "firered", "leafgreen", "letsgopikachu", "letsgoeevee"):
    E[g] = set(K)
JOHTO = {"falkner", "bugsy", "whitney", "morty", "chuck", "jasmine", "pryce", "clair", "will", "koga", "bruno",
         "karen", "champion"}
KANTO2 = {"lt_surge", "sabrina", "erika", "janine", "misty", "brock", "blaine", "blue", "red"}
for g in ("gold", "silver", "crystal", "heartgold", "soulsilver"):
    E[g] = JOHTO | KANTO2
HOENN = {"roxanne", "brawly", "wattson", "flannery", "norman", "winona", "tate_liza", "sidney", "phoebe", "glacia",
         "drake", "champion"}
E["ruby"] = E["sapphire"] = HOENN | {"wallace_gym"}
E["emerald"] = HOENN | {"juan"}
E["omegaruby"] = E["alphasapphire"] = HOENN | {"wallace_gym"}
SINNOH = {"roark", "gardenia", "maylene", "crasher_wake", "fantina", "byron", "candice", "volkner", "aaron", "bertha",
          "flint", "lucian", "champion"}
for g in ("diamond", "pearl", "platinum", "brilliantdiamond", "shiningpearl"):
    E[g] = set(SINNOH)
UNOVA = {"cilan", "chili", "cress", "lenora", "burgh", "elesa", "clay", "skyla", "brycen", "shauntal", "marshal",
         "grimsley", "caitlin", "champion"}
E["black"] = UNOVA | {"drayden"}
E["white"] = UNOVA | {"iris_gym"}
E["black2"] = E["white2"] = {"cheren", "roxie", "burgh", "elesa", "clay", "skyla", "drayden", "marlon", "shauntal",
                             "marshal", "grimsley", "caitlin", "champion"}
E["x"] = E["y"] = {"viola", "grant", "korrina", "ramos", "clemont", "valerie", "olympia", "wulfric", "malva",
                   "siebold", "wikstrom", "drasna", "champion"}
ALOLA = {"ilima", "lana", "kiawe", "mallow", "sophocles", "acerola_captain", "mina", "hala_kahuna", "olivia_kahuna",
         "nanu", "hapu", "olivia_e4", "acerola_e4", "kahili", "champion"}
E["sun"] = E["moon"] = ALOLA | {"hala_e4"}
E["ultrasun"] = E["ultramoon"] = ALOLA | {"molayne"}
GALAR = {"milo", "nessa", "kabu", "opal", "piers", "raihan", "marnie", "bede", "hop", "champion"}
E["sword"] = GALAR | {"bea", "gordie"}
E["shield"] = GALAR | {"allister", "melony"}
E["scarlet"] = E["violet"] = {"katy", "brassius", "iono", "kofu", "larry_gym", "ryme", "tulip", "grusha", "rika",
                              "poppy", "larry_e4", "hassel", "champion", "nemona", "crispin", "amarys", "lacey",
                              "drayton", "kieran"}

# theme type of each themed leader (first type), None = mixed
THEME = {
    "brock": "Rock", "misty": "Water", "lt_surge": "Electric", "erika": "Grass", "koga": "Poison",
    "sabrina": "Psychic", "blaine": "Fire", "giovanni": "Ground", "lorelei": "Ice", "bruno": "Fighting",
    "agatha": "Ghost", "lance": "Dragon", "champion": None, "falkner": "Flying", "bugsy": "Bug",
    "whitney": "Normal", "morty": "Ghost", "chuck": "Fighting", "jasmine": "Steel", "pryce": "Ice",
    "clair": "Dragon", "will": "Psychic", "karen": "Dark", "janine": "Poison", "blue": None, "red": None,
    "roxanne": "Rock", "brawly": "Fighting", "wattson": "Electric", "flannery": "Fire", "norman": "Normal",
    "winona": "Flying", "tate_liza": "Psychic", "wallace_gym": "Water", "juan": "Water", "sidney": "Dark",
    "phoebe": "Ghost", "glacia": "Ice", "drake": "Dragon", "roark": "Rock", "gardenia": "Grass",
    "maylene": "Fighting", "crasher_wake": "Water", "fantina": "Ghost", "byron": "Steel", "candice": "Ice",
    "volkner": "Electric", "aaron": "Bug", "bertha": "Ground", "flint": "Fire", "lucian": "Psychic",
    "cilan": "Grass", "chili": "Fire", "cress": "Water", "lenora": "Normal", "burgh": "Bug", "elesa": "Electric",
    "clay": "Ground", "skyla": "Flying", "brycen": "Ice", "drayden": "Dragon", "iris_gym": "Dragon",
    "shauntal": "Ghost", "marshal": "Fighting", "grimsley": "Dark", "caitlin": "Psychic", "cheren": "Normal",
    "roxie": "Poison", "marlon": "Water", "viola": "Bug", "grant": "Rock", "korrina": "Fighting",
    "ramos": "Grass", "clemont": "Electric", "valerie": "Fairy", "olympia": "Psychic", "wulfric": "Ice",
    "malva": "Fire", "siebold": "Water", "wikstrom": "Steel", "drasna": "Dragon", "ilima": "Normal",
    "lana": "Water", "kiawe": "Fire", "mallow": "Grass", "sophocles": "Electric", "acerola_captain": "Ghost",
    "mina": "Fairy", "hala_kahuna": "Fighting", "olivia_kahuna": "Rock", "nanu": "Dark", "hapu": "Ground",
    "hala_e4": "Fighting", "molayne": "Steel", "olivia_e4": "Rock", "acerola_e4": "Ghost", "kahili": "Flying",
    "milo": "Grass", "nessa": "Water", "kabu": "Fire", "bea": "Fighting", "allister": "Ghost", "opal": "Fairy",
    "gordie": "Rock", "melony": "Ice", "piers": "Dark", "raihan": "Dragon", "marnie": "Dark", "bede": "Fairy",
    "hop": None, "katy": "Bug", "brassius": "Grass", "iono": "Electric", "kofu": "Water", "larry_gym": "Normal",
    "ryme": "Ghost", "tulip": "Psychic", "grusha": "Ice", "rika": "Ground", "poppy": "Steel", "larry_e4": "Flying",
    "hassel": "Dragon", "nemona": None, "crispin": "Fire", "amarys": "Steel", "lacey": "Fairy",
    "drayton": "Dragon", "kieran": None,
}

# rewards: (tm number, move) per roster group; this checker's own knowledge
RW = {}
RW["gen1"] = {"brock": (34, "Bide"), "misty": (11, "Bubble Beam"), "lt_surge": (24, "Thunderbolt"),
              "erika": (21, "Mega Drain"), "koga": (6, "Toxic"), "sabrina": (46, "Psywave"),
              "blaine": (38, "Fire Blast"), "giovanni": (27, "Fissure")}
RW["gen2"] = {"falkner": (31, "Mud-Slap"), "bugsy": (49, "Fury Cutter"), "whitney": (45, "Attract"),
              "morty": (30, "Shadow Ball"), "chuck": (1, "Dynamic Punch"), "jasmine": (23, "Iron Tail"),
              "pryce": (16, "Icy Wind"), "clair": (24, "Dragon Breath")}
RW["rse"] = {"roxanne": (39, "Rock Tomb"), "brawly": (8, "Bulk Up"), "wattson": (34, "Shock Wave"),
             "flannery": (50, "Overheat"), "norman": (42, "Facade"), "winona": (40, "Aerial Ace"),
             "tate_liza": (4, "Calm Mind"), "wallace_gym": (3, "Water Pulse"), "juan": (3, "Water Pulse")}
RW["frlg"] = {"brock": (39, "Rock Tomb"), "misty": (3, "Water Pulse"), "lt_surge": (34, "Shock Wave"),
              "erika": (19, "Giga Drain"), "koga": (6, "Toxic"), "sabrina": (4, "Calm Mind"),
              "blaine": (38, "Fire Blast"), "giovanni": (26, "Earthquake")}
RW["dppt"] = {"roark": (76, "Stealth Rock"), "gardenia": (86, "Grass Knot"), "maylene": (60, "Drain Punch"),
              "crasher_wake": (55, "Brine"), "fantina": (65, "Shadow Claw"), "byron": (91, "Flash Cannon"),
              "candice": (72, "Avalanche"), "volkner": (57, "Charge Beam")}
RW["hgss"] = {"falkner": (51, "Roost"), "bugsy": (89, "U-turn"), "whitney": (45, "Attract"),
              "morty": (30, "Shadow Ball"), "chuck": (1, "Focus Punch"), "jasmine": (23, "Iron Tail"),
              "pryce": (7, "Hail"), "clair": (59, "Dragon Pulse"), "lt_surge": (57, "Charge Beam"),
              "sabrina": (48, "Skill Swap"), "misty": (3, "Water Pulse"), "erika": (19, "Giga Drain"),
              "janine": (84, "Poison Jab"), "brock": (80, "Rock Slide"), "blaine": (50, "Overheat"),
              "blue": (92, "Trick Room")}
RW["bw"] = {"cilan": (83, "Work Up"), "chili": (83, "Work Up"), "cress": (83, "Work Up"),
            "lenora": (67, "Retaliate"), "burgh": (76, "Struggle Bug"), "elesa": (72, "Volt Switch"),
            "clay": (78, "Bulldoze"), "skyla": (62, "Acrobatics"), "brycen": (79, "Frost Breath"),
            "drayden": (82, "Dragon Tail"), "iris_gym": (82, "Dragon Tail")}
RW["b2w2"] = {"cheren": (83, "Work Up"), "roxie": (9, "Venoshock"), "burgh": (76, "Struggle Bug"),
              "elesa": (72, "Volt Switch"), "clay": (78, "Bulldoze"), "skyla": (62, "Acrobatics"),
              "drayden": (82, "Dragon Tail"), "marlon": (55, "Scald")}
RW["xy"] = {"viola": (83, "Infestation"), "grant": (39, "Rock Tomb"), "korrina": (98, "Power-Up Punch"),
            "ramos": (86, "Grass Knot"), "clemont": (24, "Thunderbolt"), "valerie": (99, "Dazzling Gleam"),
            "olympia": (4, "Calm Mind"), "wulfric": (13, "Ice Beam")}
RW["oras"] = {"roxanne": (39, "Rock Tomb"), "brawly": (8, "Bulk Up"), "wattson": (72, "Volt Switch"),
              "flannery": (50, "Overheat"), "norman": (67, "Retaliate"), "winona": (19, "Roost"),
              "tate_liza": (4, "Calm Mind"), "wallace_gym": (55, "Scald")}
RW["swsh"] = {"milo": (10, "Magical Leaf"), "nessa": (36, "Whirlpool"), "kabu": (38, "Will-O-Wisp"),
              "bea": (42, "Revenge"), "allister": (77, "Hex"), "opal": (87, "Draining Kiss"),
              "gordie": (48, "Rock Tomb"), "melony": (46, "Avalanche"), "piers": (85, "Snarl"),
              "raihan": (99, "Breaking Swipe")}
RW["sv"] = {"katy": (21, "Pounce"), "brassius": (20, "Trailblaze"), "iono": (48, "Volt Switch"),
            "kofu": (22, "Chilling Water"), "larry_gym": (25, "Facade"), "ryme": (114, "Shadow Ball"),
            "tulip": (120, "Psychic"), "grusha": (124, "Ice Spinner")}
ZC = {"ilima": "Normalium Z", "lana": "Waterium Z", "kiawe": "Firium Z", "mallow": "Grassium Z",
      "sophocles": "Electrium Z", "acerola_captain": "Ghostium Z", "mina": "Fairium Z", "hala_kahuna": "Fightinium Z",
      "olivia_kahuna": "Rockium Z", "nanu": "Darkinium Z", "hapu": "Groundium Z"}
RWG = {"red": "gen1", "blue": "gen1", "yellow": "gen1", "gold": "gen2", "silver": "gen2", "crystal": "gen2",
       "ruby": "rse", "sapphire": "rse", "emerald": "rse", "firered": "frlg", "leafgreen": "frlg",
       "diamond": "dppt", "pearl": "dppt", "platinum": "dppt", "heartgold": "hgss", "soulsilver": "hgss",
       "black": "bw", "white": "bw", "black2": "b2w2", "white2": "b2w2", "x": "xy", "y": "xy", "omegaruby": "oras",
       "alphasapphire": "oras", "sword": "swsh", "shield": "swsh", "scarlet": "sv", "violet": "sv"}
FROM_SCRIPT = {"letsgopikachu", "letsgoeevee", "brilliantdiamond", "shiningpearl"}

GEN = {"red": 1, "blue": 1, "yellow": 1, "gold": 2, "silver": 2, "crystal": 2, "ruby": 3, "sapphire": 3,
       "emerald": 3, "firered": 3, "leafgreen": 3, "diamond": 4, "pearl": 4, "platinum": 4, "heartgold": 4,
       "soulsilver": 4, "black": 5, "white": 5, "black2": 5, "white2": 5, "x": 6, "y": 6, "omegaruby": 6,
       "alphasapphire": 6, "sun": 7, "moon": 7, "ultrasun": 7, "ultramoon": 7, "letsgopikachu": 7,
       "letsgoeevee": 7, "sword": 8, "shield": 8, "brilliantdiamond": 8, "shiningpearl": 8, "scarlet": 9,
       "violet": 9}
DEX = {g: "gen%d" % n for g, n in GEN.items()}
DEX.update({"letsgopikachu": "gen7letsgo", "letsgoeevee": "gen7letsgo", "brilliantdiamond": "gen8bdsp",
            "shiningpearl": "gen8bdsp"})

# ── type numbering (own tables) ─────────────────────────────────────────
T1 = {"Normal": 0, "Fighting": 1, "Flying": 2, "Poison": 3, "Ground": 4, "Rock": 5, "Bug": 7, "Ghost": 8,
      "Fire": 20, "Water": 21, "Grass": 22, "Electric": 23, "Psychic": 24, "Ice": 25, "Dragon": 26}
T2 = dict(T1, Steel=9, Dark=27)
T34 = {n: i for i, n in enumerate(["Normal", "Fighting", "Flying", "Poison", "Ground", "Rock", "Bug", "Ghost",
                                   "Steel", "???", "Fire", "Water", "Grass", "Electric", "Psychic", "Ice", "Dragon",
                                   "Dark"])}
T5 = {n: i for i, n in enumerate(["Normal", "Fighting", "Flying", "Poison", "Ground", "Rock", "Bug", "Ghost",
                                  "Steel", "Fire", "Water", "Grass", "Electric", "Psychic", "Ice", "Dragon", "Dark",
                                  "Fairy"])}


def types_for(gen):
    if gen == 1:
        return T1
    if gen == 2:
        return T2
    if gen <= 4:
        return T34
    if gen == 5:
        return {k: v for k, v in T5.items() if k != "Fairy"}
    return T5


NATURES = ["Hardy", "Lonely", "Brave", "Adamant", "Naughty", "Bold", "Docile", "Relaxed", "Impish", "Lax", "Timid",
           "Hasty", "Serious", "Jolly", "Naive", "Modest", "Mild", "Quiet", "Bashful", "Rash", "Calm", "Gentle",
           "Sassy", "Careful", "Quirky"]

# ── decomp / PKHeX parsing (comment values) ─────────────────────────────
SRC = os.path.join(HERE, "src")


def asm_comment_vals(path, ops):
    """name -> value read from the ';  $XX' / '; xx' comment after the op (hex)."""
    out = {}
    pat = re.compile(r"^\s*(%s)\s+(\w+)\s*;\s*\$?([0-9A-Fa-f]+)\b" % "|".join(ops))
    for line in open(path, encoding="utf-8", errors="replace"):
        m = pat.match(line)
        if m:
            out[m.group(2)] = int(m.group(3), 16)
    return out


def cs_table(name):
    src = open(os.path.join(SRC, "pkhex", "SpeciesConverter.cs"), encoding="utf-8").read()
    body = re.search(name + r"\s*=>\s*\[(.*?)\];", src, re.S).group(1)
    return [int(x, 16) if "x" in x else int(x, 10) for x in re.findall(r"-?0x[0-9A-Fa-f]+|-?\d+", body)]


T1_I2N = cs_table("Table1InternalToNational")
T3_I2N = cs_table("Table3InternalToNational")
T9_I2N = cs_table("Table9InternalToNational")


def national_of(gen, iid):
    if gen == 1:
        return T1_I2N[iid] if 0 <= iid < len(T1_I2N) else None
    if gen == 3:
        s = iid - 277
        return iid + T3_I2N[s] if 0 <= s < len(T3_I2N) else (iid if iid <= 251 else None)
    if gen == 9:
        s = iid - 917
        return iid + T9_I2N[s] if 0 <= s < len(T9_I2N) else iid
    return iid


def defines(path, prefix):
    out = {}
    for m in re.finditer(r"#define\s+(%s\w+)\s+(\d+)\b" % prefix, open(path, encoding="utf-8").read()):
        out[m.group(1)] = int(m.group(2))
    return out


GB_TRAINERS = {
    "red": asm_comment_vals(os.path.join(SRC, "pret/pokered/trainer_constants.asm"), ["trainer_const"]),
    "yellow": asm_comment_vals(os.path.join(SRC, "pret/pokeyellow/trainer_constants.asm"), ["trainer_const"]),
    "crystal": asm_comment_vals(os.path.join(SRC, "pret/pokecrystal/trainer_constants.asm"), ["trainerclass"]),
}
GB_TM = {
    "red": asm_comment_vals(os.path.join(SRC, "pret/pokered/item_constants.asm"), ["add_tm"]),
    "yellow": asm_comment_vals(os.path.join(SRC, "pret/pokeyellow/item_constants.asm"), ["add_tm"]),
    "crystal": asm_comment_vals(os.path.join(SRC, "pret/pokecrystal/item_constants.asm"), ["add_tm"]),
}
GB_TM_ORDER = {}
for k in GB_TM:
    names = []
    for line in open(os.path.join(SRC, "pret", {"red": "pokered", "yellow": "pokeyellow", "crystal": "pokecrystal"}[k],
                                  "item_constants.asm"), encoding="utf-8"):
        m = re.match(r"^\s*add_tm\s+(\w+)\s*;\s*\$?([0-9A-Fa-f]+)", line)
        if m:
            names.append((m.group(1), int(m.group(2), 16)))
    GB_TM_ORDER[k] = names  # TM n = names[n-1]
CRYSTAL_ITEMS = asm_comment_vals(os.path.join(SRC, "pret/pokecrystal/item_constants.asm"), ["const"])
FRLG_ITEMS = defines(os.path.join(SRC, "pret/pokefirered/items.h"), "ITEM_")
FRLG_ABIL = defines(os.path.join(SRC, "pret/pokefirered/abilities.h"), "ABILITY_")
TR3 = {"emerald": defines(os.path.join(SRC, "pret/pokeemerald/opponents.h"), "TRAINER_"),
       "ruby": defines(os.path.join(SRC, "pret/pokeruby-opponents.h"), "TRAINER_"),
       "firered": defines(os.path.join(SRC, "pret/pokefirered/opponents.h"), "TRAINER_")}
TR_EXPECT = {
    "gen1": {"brock": "BROCK", "misty": "MISTY", "lt_surge": "LT_SURGE", "erika": "ERIKA", "koga": "KOGA",
             "sabrina": "SABRINA", "blaine": "BLAINE", "giovanni": "GIOVANNI", "lorelei": "LORELEI",
             "bruno": "BRUNO", "agatha": "AGATHA", "lance": "LANCE", "champion": "RIVAL3"},
    "gen2": {"falkner": "FALKNER", "bugsy": "BUGSY", "whitney": "WHITNEY", "morty": "MORTY", "chuck": "CHUCK",
             "jasmine": "JASMINE", "pryce": "PRYCE", "clair": "CLAIR", "will": "WILL", "koga": "KOGA",
             "bruno": "BRUNO", "karen": "KAREN", "champion": "CHAMPION", "lt_surge": "LT_SURGE",
             "sabrina": "SABRINA", "erika": "ERIKA", "janine": "JANINE", "misty": "MISTY", "brock": "BROCK",
             "blaine": "BLAINE", "blue": "BLUE", "red": "RED"},
}
SNAPS = {}


def snap(dex):
    if dex not in SNAPS:
        SNAPS[dex] = json.load(open(os.path.join(HERE, "data", "showdown-%s.json" % dex)))
    return SNAPS[dex]


SP_MAX = {1: 190, 2: 251, 3: 411, 4: 493, 5: 649, 6: 721, 7: 809, 8: 898, 9: 1025}


def avail_species(sd, gen):
    return {k: s for k, s in sd["species"].items()
            if s["isNonstandard"] is None and s["num"] > 0 and not s["forme"] and s["gen"] <= gen}


def gen1_stat(b, lv, hp):
    return min(((b + 15) * 2 + 63) * lv // 100 + (lv + 10 if hp else 5), 999)


def check_file(path):
    d = json.load(open(path))
    g = d["game"]
    gen = GEN.get(g)
    if gen is None or os.path.basename(path) != g + ".json":
        fail(g, "unknown game or file name mismatch"); return d
    if d["gen"] != gen or d["showdown_dex"] != DEX[g]:
        fail(g, "gen/dex mismatch %s %s" % (d["gen"], d["showdown_dex"]))
    lv = d["levels"]
    if lv.get("by_round") != [100, 100, 150, 200, 250, 255] or lv.get("after") != 255:
        fail(g, "level ladder %s" % lv)
    sd = snap(DEX[g])
    av = avail_species(sd, gen)
    names = {s["name"] for s in av.values()}
    fe = {k for k, s in av.items() if not any(e in names for e in s["evos"])}
    tmap = types_for(gen)
    keys = [ld["key"] for ld in d["leaders"]]
    if len(keys) != len(set(keys)):
        fail(g, "duplicate leader keys")
    if set(keys) != E[g]:
        fail(g, "roster: missing %s extra %s" % (sorted(E[g] - set(keys)), sorted(set(keys) - E[g])))
    lgpe = DEX[g] == "gen7letsgo"
    for ld in d["leaders"]:
        k = ld["key"]
        theme = THEME.get(k, "?")
        tt = ld["theme_types"]
        got_theme = None if tt == "mixed" else tt[0]["name"]
        if got_theme != theme:
            fail(g, "%s theme %s expected %s" % (k, got_theme, theme))
        if tt != "mixed":
            for t in tt:
                if tmap.get(t["name"]) != t["id"]:
                    fail(g, "%s theme type id %s" % (k, t))
        # reward
        r = ld["reward"]
        grp = RWG.get(g)
        if g in FROM_SCRIPT:
            exp_r = "script" if (grp is None and k in ("brock", "misty", "lt_surge", "erika", "koga", "sabrina",
                                                       "blaine", "giovanni", "roark", "gardenia", "maylene",
                                                       "crasher_wake", "fantina", "byron", "candice", "volkner")) else None
            if (exp_r == "script") != bool(r and r.get("from_script")):
                fail(g, "%s reward %s" % (k, r))
        elif gen == 7:
            if k in ZC:
                if not r or r.get("item") != ZC[k]:
                    fail(g, "%s z reward %s" % (k, r))
                else:
                    it = snap("gen7")["items"].get(tid(ZC[k]))
                    if not it or it["num"] != r.get("item_id"):
                        fail(g, "%s z item id %s" % (k, r.get("item_id")))
            elif r:
                fail(g, "%s unexpected reward %s" % (k, r))
        else:
            exp = RW.get(grp, {}).get(k)
            if exp is None:
                if r:
                    fail(g, "%s unexpected reward %s" % (k, r))
            elif not r or r.get("tm") != exp[0] or tid(r.get("move")) != tid(exp[1]):
                fail(g, "%s reward %s expected TM%s %s" % (k, r, exp[0], exp[1]))
            else:
                iid = r.get("item_id")
                if gen in (1, 2):
                    flav = "crystal" if gen == 2 else ("yellow" if g == "yellow" else "red")
                    nm, val = GB_TM_ORDER[flav][exp[0] - 1]
                    if iid != val:
                        fail(g, "%s TM%02d item id %s, decomp says %s (%s)" % (k, exp[0], iid, val, nm))
                elif gen == 3:
                    m = [v for n, v in FRLG_ITEMS.items() if re.match(r"ITEM_TM%02d(_|$)" % exp[0], n)]
                    if not m or iid != m[0]:
                        fail(g, "%s TM%02d item id %s decomp %s" % (k, exp[0], iid, m))
                elif gen == 4:
                    want = 328 + exp[0] - 1
                    if iid != want:
                        fail(g, "%s TM%02d item id %s expected %s" % (k, exp[0], iid, want))
                elif gen in (5, 6, 7):
                    n = exp[0]
                    want = 328 + n - 1 if n <= 92 else (618 + n - 93 if n <= 95 else 690 + n - 96)
                    if iid != want:
                        fail(g, "%s TM%02d item id %s expected %s" % (k, n, iid, want))
        # trainer ref
        if gen <= 2:
            flav = "crystal" if gen == 2 else ("yellow" if g == "yellow" else "red")
            want = TR_EXPECT["gen%d" % gen][k]
            tr = ld["trainer_ref"]
            if not tr or tr["constant"] != want or tr["value"] != GB_TRAINERS[flav].get(want):
                fail(g, "%s trainer_ref %s, decomp %s = %s" % (k, tr, want, GB_TRAINERS[flav].get(want)))
        elif gen == 3:
            tab = TR3["firered" if g in ("firered", "leafgreen") else ("ruby" if g in ("ruby", "sapphire") else "emerald")]
            tr = ld["trainer_ref"]
            if not tr or tab.get(tr["constant"]) != tr["value"]:
                fail(g, "%s trainer_ref %s" % (k, tr))
        # teams
        if len(ld["teams"]) != d["teams_per_leader"]:
            fail(g, "%s has %d teams" % (k, len(ld["teams"])))
        fills_seen = set()
        for team in ld["teams"]:
            party = team["party"]
            where = "%s team %d" % (k, team["index"])
            if len(party) != 6:
                fail(g, "%s has %d members" % (where, len(party)))
            real_ids = [m["species"]["id"] for m in party if not m.get("disguise")]
            if len(real_ids) != len(set(real_ids)):
                fail(g, "%s duplicate real species" % where)
            shown = [m["species"]["id"] for m in party]
            if len(shown) != len(set(shown)):
                fail(g, "%s duplicate shown species (sprites) %s" % (where, [m["species"]["name"] for m in party]))
            if theme is not None:
                n_real = sum(1 for m in party if m.get("filler") in (None, "dual_type"))
                pool = sum(1 for x in fe if theme in av[x]["types"])
                if n_real < min(6, pool):
                    INFO.append("%s: %s %d real %s picks, %d in pool" % (g, where, n_real, theme, pool))
            for m in party:
                check_mon(g, gen, sd, av, fe, tmap, ld, theme, m, where, lgpe)
                if m.get("filler") in ("off_type", "gen1_disguise"):
                    fills_seen.add(m["filler"])
        if theme is not None:
            if len(fills_seen) > 1 or (fills_seen and ld["fill"] not in fills_seen) or (not fills_seen and ld["fill"]):
                fail(g, "%s leader fill %s but teams use %s" % (k, ld["fill"], fills_seen))
    if d.get("id_gaps"):
        fail(g, "id_gaps %s" % d["id_gaps"][:3])
    return d


def check_mon(g, gen, sd, av, fe, tmap, ld, theme, m, where, lgpe):
    sp = m["species"]
    s = av.get(tid(sp["name"]))
    if not s:
        fail(g, "%s species %s not in this game" % (where, sp["name"])); return
    if sp["national"] != s["num"]:
        fail(g, "%s %s national %s != %s" % (where, sp["name"], sp["national"], s["num"]))
    if not (1 <= sp["id"] <= SP_MAX[gen] or (gen == 9 and sp["id"] <= 1100)):
        fail(g, "%s species id %s out of range" % (where, sp["id"]))
    if national_of(gen, sp["id"]) != s["num"]:
        fail(g, "%s species id %s maps to national %s, name says %s" % (where, sp["id"], national_of(gen, sp["id"]),
                                                                        s["num"]))
    if lgpe and not (s["num"] <= 151 or s["num"] in (808, 809)):
        fail(g, "%s %s not in Let's Go" % (where, sp["name"]))
    dis = m.get("disguise")
    filler = m.get("filler")
    if dis:
        if gen != 1 or filler != "gen1_disguise":
            fail(g, "%s disguise outside Gen 1 or without filler" % where)
        if dis["base"]["name"] not in ("Mewtwo", "Mew"):
            fail(g, "%s disguise base %s" % (where, dis["base"]))
        if dis["sprite_species"]["id"] != sp["id"]:
            fail(g, "%s sprite id mismatch" % where)
        if tid(sp["name"]) not in fe:
            fail(g, "%s disguise sprite %s is not fully evolved" % (where, sp["name"]))
        bs = av[tid(dis["base"]["name"])]["baseStats"]
        if national_of(1, dis["base"]["id"]) != av[tid(dis["base"]["name"])]["num"]:
            fail(g, "%s disguise base id" % where)
        for L, st in dis["stats_by_level"].items():
            L = int(L)
            want = {"hp": gen1_stat(bs["hp"], L, True), "atk": gen1_stat(bs["atk"], L, False),
                    "def": gen1_stat(bs["def"], L, False), "spe": gen1_stat(bs["spe"], L, False),
                    "spc": gen1_stat(bs["spa"], L, False)}
            if st != want:
                fail(g, "%s disguise stats L%d %s != %s" % (where, L, st, want))
        if sorted(int(x) for x in dis["stats_by_level"]) != [100, 150, 200, 250, 255]:
            fail(g, "%s disguise levels" % where)
        if theme is not None and theme not in [t["name"] for t in m["types"]]:
            fail(g, "%s disguise without theme type %s" % (where, theme))
    else:
        if filler == "gen1_disguise":
            fail(g, "%s gen1_disguise filler without disguise block" % where)
        if tid(sp["name"]) not in fe:
            fail(g, "%s %s not fully evolved" % (where, sp["name"]))
        if [t["name"] for t in m["types"]] != list(s["types"]):
            fail(g, "%s %s types %s != species %s" % (where, sp["name"], m["types"], s["types"]))
        if theme is not None:
            if filler in (None, "dual_type"):
                if theme not in s["types"]:
                    fail(g, "%s %s lacks theme %s and is not declared filler" % (where, sp["name"], theme))
            elif filler == "off_type":
                if gen == 1 and not lgpe:
                    fail(g, "%s off_type filler in Gen 1" % where)
                if ld["fill"] != "off_type":
                    fail(g, "%s off_type not declared on leader" % where)
                mv_types = [sd["moves"][tid(x["name"])]["type"] for x in m["moves"]]
                if theme not in mv_types:
                    fail(g, "%s off-type pick without a %s move" % (where, theme))
            else:
                fail(g, "%s unknown filler %s" % (where, filler))
    for t in m["types"]:
        if tmap.get(t["name"]) != t["id"]:
            fail(g, "%s type %s id %s expected %s" % (where, t["name"], t["id"], tmap.get(t["name"])))
    mv = m["moves"]
    if len(mv) != 4 or len({x["id"] for x in mv}) != 4:
        fail(g, "%s %s moves %s" % (where, sp["name"], [x["name"] for x in mv]))
    for x in mv:
        md = sd["moves"].get(tid(x["name"]))
        if not md or md["isNonstandard"] is not None or md["gen"] > gen or md["isZ"] or md["isMax"]:
            fail(g, "%s move %s not in this game" % (where, x["name"])); continue
        if x["id"] != md["num"]:
            fail(g, "%s move %s id %s != %s" % (where, x["name"], x["id"], md["num"]))
    if gen == 1 or lgpe:
        if m.get("item"):
            fail(g, "%s item in a game without held items" % where)
    else:
        it = m.get("item")
        if it:
            idd = sd["items"].get(tid(it["name"]))
            if not idd or idd["isNonstandard"] is not None or idd["gen"] > gen:
                fail(g, "%s item %s not in this game" % (where, it["name"]))
            elif gen == 2:
                cname = re.sub(r"[^A-Z0-9]", "_", it["name"].upper()).replace("__", "_")
                cands = {tid(n): v for n, v in CRYSTAL_ITEMS.items()}
                want = cands.get(tid(it["name"])) or cands.get(tid(it["name"]).replace("glasses", "glasses"))
                if want is not None and want != it["id"]:
                    fail(g, "%s item %s id %s decomp %s" % (where, it["name"], it["id"], want))
                if not 1 <= it["id"] <= 255:
                    fail(g, "%s item id range" % where)
            elif gen == 3:
                want = {tid(n[5:]): v for n, v in FRLG_ITEMS.items()}.get(tid(it["name"]))
                if want != it["id"]:
                    fail(g, "%s item %s id %s decomp %s" % (where, it["name"], it["id"], want))
            elif it["id"] != idd["num"]:
                fail(g, "%s item %s id %s != %s" % (where, it["name"], it["id"], idd["num"]))
    if gen >= 3 and not lgpe:
        for key in ("ability", "ability_natural"):
            ab = m.get(key)
            if not ab:
                fail(g, "%s missing %s" % (where, key)); continue
            ad = sd["abilities"].get(tid(ab["name"]))
            if not ad or ad["gen"] > gen:
                fail(g, "%s %s %s not in gen" % (where, key, ab["name"])); continue
            want = ({tid(n[8:]): v for n, v in FRLG_ABIL.items()}.get(tid(ab["name"])) if gen == 3 else ad["num"])
            if ab["id"] != want:
                fail(g, "%s %s %s id %s expected %s" % (where, key, ab["name"], ab["id"], want))
        if not dis:
            sl = s["abilities"]
            nat = m["ability_natural"]
            slot_key = {0: "0", 1: "1", 2: "H"}.get(nat["slot"])
            if sl.get(slot_key) != nat["name"]:
                fail(g, "%s ability_natural %s not slot %s of %s" % (where, nat, slot_key, sp["name"]))
            if gen == 3 and m["ability"]["name"] not in sl.values():
                fail(g, "%s Gen 3 ability %s not the species' own" % (where, m["ability"]["name"]))
    if gen >= 3:
        n = m.get("nature")
        if not n or NATURES.index(n["name"]) != n["id"]:
            fail(g, "%s nature %s" % (where, n))
    if gen <= 2:
        if set(m.get("dvs", {}).values()) != {15} or set(m.get("stat_exp", {}).values()) != {65535}:
            fail(g, "%s DVs/stat exp" % where)
    elif lgpe:
        if set(m.get("avs", {}).values()) != {200} or "evs" in m:
            fail(g, "%s Let's Go should carry AVs 200 (no EVs in LGPE battles): %s" % (where, {k: m.get(k) for k in ("evs", "avs")}))
    else:
        ev = 255 if gen <= 5 else 252
        if set(m.get("ivs", {}).values()) != {31} or set(m.get("evs", {}).values()) != {ev}:
            fail(g, "%s IVs/EVs" % where)


# ── network / model API: static scan ────────────────────────────────────
BANNED = {"socket", "requests", "urllib", "urllib3", "http", "httpx", "aiohttp", "websocket", "websockets",
          "anthropic", "openai", "google", "teamgen", "teamgen_standard", "claude_login", "gemini_login", "showdown",
          "subprocess", "romhack_validate", "romhack_player", "asyncio"}
ALLOW_FUNC_LEVEL = {("teamgen_local.py", "teamgen"), ("teamgen_local.py", "subprocess"),
                    ("romhack_team.py", "romhack_validate")}


def static_scan():
    files = ["rematch_teams.py", "facility_pools.py", "rosters.py", "idtables.py", "psymew_copy/romhack_team.py",
             "psymew_copy/romhack_data.py", "multibot_copy/teamgen_local.py"]
    for f in files:
        tree = ast.parse(open(os.path.join(HERE, f), encoding="utf-8").read())
        for node in ast.walk(tree):
            mods = []
            if isinstance(node, ast.Import):
                mods = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                mods = [(node.module or "").split(".")[0]]
            for mod in mods:
                if mod in BANNED:
                    top = node in tree.body
                    if top and (os.path.basename(f), mod) not in ALLOW_FUNC_LEVEL:
                        fail("static", "%s imports %s at module level" % (f, mod))
                    elif top:
                        INFO.append("static: %s imports %s at module level (allowed: only used by functions the "
                                    "generator never calls)" % (f, mod))
    # the generator may only use these teamgen_local / romhack_team names
    src = open(os.path.join(HERE, "rematch_teams.py"), encoding="utf-8").read()
    used_tl = set(re.findall(r"\bteamgen_local\.(\w+)", src)) - {"py"}
    if used_tl - {"_SETS", "assemble"}:
        fail("static", "rematch_teams uses teamgen_local.%s" % sorted(used_tl - {"_SETS", "assemble"}))
    used_rt = set(re.findall(r"romhack_team\.(\w+)", src))
    if "resolve" in used_rt or "romhack_validate" in src.replace("romhack_validate.py", ""):
        fail("static", "rematch_teams reaches romhack_team.resolve/romhack_validate")


def runtime_guard_and_determinism(n_games):
    import socket
    import subprocess
    calls = []

    def blocked(*a, **k):
        calls.append(a[:1])
        raise RuntimeError("network/subprocess blocked by check_teams")
    socket.socket.connect = blocked
    socket.create_connection = blocked
    socket.getaddrinfo = blocked
    subprocess.Popen = blocked
    subprocess.run = blocked
    os.system = blocked
    sys.path.insert(0, HERE)
    import rematch_teams
    games = ["red", "yellow", "crystal", "emerald", "heartgold", "black", "x", "ultramoon", "letsgoeevee", "shield",
             "shiningpearl", "violet"][:n_games]
    for g in games:
        seed = json.load(open(os.path.join(OUT, g + ".json")))["seed"]
        tpl = json.load(open(os.path.join(OUT, g + ".json")))["teams_per_leader"]
        a = json.dumps(rematch_teams.generate_game(g, tpl, seed), indent=1, ensure_ascii=False)
        b = json.dumps(rematch_teams.generate_game(g, tpl, seed), indent=1, ensure_ascii=False)
        disk = open(os.path.join(OUT, g + ".json"), encoding="utf-8").read()
        if a != b:
            fail(g, "not deterministic in-process")
        if a != disk:
            fail(g, "regenerated bytes differ from out/%s.json" % g)
        other = json.dumps(rematch_teams.generate_game(g, tpl, seed + "-x"), ensure_ascii=False)
        if other == a:
            fail(g, "seed has no effect")
    if calls:
        fail("runtime", "network/subprocess attempted: %s" % calls)
    bad = sorted(m for m in sys.modules if m.split(".")[0] in BANNED - {"socket", "subprocess", "asyncio", "urllib",
                                                                          "http", "romhack_validate"})
    rv = sys.modules.get("romhack_validate")
    stub = os.path.join(HERE, "psymew_copy", "romhack_validate.py")
    if rv is not None and (os.path.abspath(rv.__file__) != stub or "import" in open(stub).read()):
        bad.append("romhack_validate (not the offline stub)")
    if bad:
        fail("runtime", "banned modules loaded: %s" % bad)
    INFO.append("runtime: determinism checked in-process for %s; network/subprocess calls 0; banned modules 0"
                % ",".join(games))


# ── G0: facility pools, Academy Ace Tournament, SV tera (own expectations) ─────────────────
import hashlib
import struct
FAC_EXPECT = {"crystal": {"battle_tower"}, "ruby": {"battle_tower"}, "sapphire": {"battle_tower"},
              "emerald": {"battle_tower", "battle_dome", "battle_palace", "battle_arena", "battle_factory",
                          "battle_pike", "battle_pyramid"},
              "firered": {"trainer_tower"}, "leafgreen": {"trainer_tower"},
              "diamond": {"battle_tower"}, "pearl": {"battle_tower"}}
for _g in ("platinum", "heartgold", "soulsilver"):
    FAC_EXPECT[_g] = {"battle_tower", "battle_factory", "battle_arcade", "battle_castle", "battle_hall"}
for _g in ("black", "white"):
    FAC_EXPECT[_g] = {"battle_subway"}
for _g in ("black2", "white2"):
    FAC_EXPECT[_g] = {"battle_subway", "pwt"}
for _g in ("x", "y", "omegaruby", "alphasapphire"):
    FAC_EXPECT[_g] = {"battle_maison"}
for _g in ("sun", "moon", "ultrasun", "ultramoon"):
    FAC_EXPECT[_g] = {"battle_tree"}
for _g in ("sword", "shield"):
    FAC_EXPECT[_g] = {"battle_tower", "restricted_sparring"}
for _g in ("brilliantdiamond", "shiningpearl"):
    FAC_EXPECT[_g] = {"battle_tower"}
FAC_EXPECT["legendsarceus"] = {"eternal_battle_reverie"}
PER_TRAINER = {"trainer_tower", "pwt", "eternal_battle_reverie"}
TOURNEY_EXPECT = {"nemona", "arven", "penny", "geeta", "clavell", "hassel", "jacq", "dendra", "raifort", "saguaro",
                  "salvatore", "tyme", "miriam"}
T6 = types_for(6)


def la_own():
    """Own read of PKHeX personal_la (0xB0 per entry: stats 0-5, types 6/7, present bit 0x21.6, species 0x5C,
    form 0x5E) and lvlmove_la.pkl ('la', u16 count, u16 offsets, move u16[] + level u8[])."""
    raw = open(os.path.join(SRC, "pkhex", "personal_la"), "rb").read()
    present = {}
    for i in range(len(raw) // 0xB0):
        d = raw[i * 0xB0:(i + 1) * 0xB0]
        if (d[0x21] >> 6) & 1:
            present[(d[0x5C] | d[0x5D] << 8, d[0x5E])] = (i, list(d[0:6]), (d[6], d[7]))
    pkl = open(os.path.join(SRC, "pkhex", "lvlmove_la.pkl"), "rb").read()
    n = pkl[2] | pkl[3] << 8
    offs = [pkl[4 + 2 * j] | pkl[5 + 2 * j] << 8 for j in range(n + 1)]
    moves = set()
    idx_present = {v[0] for v in present.values()}
    for j in range(n):
        if j in idx_present:
            b = pkl[offs[j]:offs[j + 1]]
            c = len(b) // 3
            moves.update(b[2 * k] | b[2 * k + 1] << 8 for k in range(c))
    names = open(os.path.join(SRC, "pkhex", "text_Moves_en.txt"), encoding="utf-8-sig").read().splitlines()
    cs = open(os.path.join(SRC, "pkhex", "PersonalInfo8LA.cs"), encoding="utf-8").read()
    nm = {tid(x): i for i, x in enumerate(names)}
    for x in re.findall(r"\(int\)Move\.(\w+)", cs.split("MoveShopMoves")[-1]):
        moves.add(nm[tid(x)])
    moves.discard(0)
    return present, moves, names


def check_la_mon(g, present, la_moves, names, m, where):
    sp = m["species"]
    key = (sp["id"], sp.get("form", 0))
    if key not in present:
        fail(g, "%s %s form %s not present in Legends: Arceus" % (where, sp["name"], key[1])); return
    _, st, ty = present[key]
    want = [ty[0]] + ([ty[1]] if ty[1] != ty[0] else [])
    if [t["id"] for t in m["types"]] != want:
        fail(g, "%s %s types %s != personal_la %s" % (where, sp["name"], m["types"], want))
    for t in m["types"]:
        if T6.get(t["name"]) != t["id"]:
            fail(g, "%s type id %s" % (where, t))
    mv = m["moves"]
    if len(mv) != 4 or len({x["id"] for x in mv}) != 4:
        fail(g, "%s moves %s" % (where, mv))
    for x in mv:
        if x["id"] not in la_moves:
            fail(g, "%s move %s (%s) not in LA's move set" % (where, x["name"], x["id"]))
        elif tid(names[x["id"]]) != tid(x["name"]):
            fail(g, "%s move id %s is %s, not %s" % (where, x["id"], names[x["id"]], x["name"]))
    if m.get("item") or m.get("ability"):
        fail(g, "%s item/ability in Legends: Arceus" % where)
    if set(m.get("ivs", {}).values()) != {31} or set(m.get("effort_levels", {}).values()) != {10}:
        fail(g, "%s IVs/effort levels" % where)
    if NATURES.index(m["nature"]["name"]) != m["nature"]["id"]:
        fail(g, "%s nature" % where)


def check_team_shape(g, where, party, size, pool=None, idx=None):
    if len(party) != size:
        fail(g, "%s team size %d != %d" % (where, len(party), size))
    sp = [(m["species"]["national"], m["species"].get("form", 0)) for m in party]
    if len(sp) != len(set(sp)):
        fail(g, "%s duplicate species in a team" % where)
    if pool is not None:
        if [pool[j] for j in idx] != party:
            fail(g, "%s party differs from its pool_indices" % where)


def check_facility(path):
    d = json.load(open(path))
    g = d["game"]
    if os.path.basename(path) != g + ".facility.json" or g not in FAC_EXPECT:
        fail(g, "facility: unknown game or file name"); return
    if d["schema"] != "is2l-unc-facility-pools/1":
        fail(g, "facility schema")
    keys = {f["key"] for f in d["facilities"]}
    if keys != FAC_EXPECT[g]:
        fail(g, "facility set %s expected %s" % (sorted(keys), sorted(FAC_EXPECT[g])))
    if set(d["blocks"]) != {"FACILITY255", "FACILITYHACKMONS"} or d["levels"].get("FACILITY255") != 255:
        fail(g, "facility blocks/levels")
    pool = d["pool"]
    if len(pool) != d["pool_size"] or [m["pool_index"] for m in pool] != list(range(len(pool))):
        fail(g, "facility pool indexes")
    if d["id_gaps"]:
        fail(g, "facility id gaps %s" % d["id_gaps"][:5])
    for f in d["facilities"]:
        if (f["key"] in PER_TRAINER) != (f["data_model"] == "per_trainer") or \
                (f["data_model"] == "per_trainer") != ("teams" in f):
            fail(g, "facility %s data model / teams" % f["key"])
        for t in f.get("teams", []):
            check_team_shape(g, "%s team %d" % (f["key"], t["index"]), t["party"], f["team_size"], pool,
                             t["pool_indices"])
    if g == "legendsarceus":
        present, la_moves, names = la_own()
        for m in pool:
            check_la_mon(g, present, la_moves, names, m, "pool %d" % m["pool_index"])
        nat = {}
        for m in pool:
            nat.setdefault(m["species"]["national"], set()).add(m["species"].get("form", 0))
        INFO.append("legendsarceus: pool %d sets, %d species/forms, %d LA moves known; all in personal_la/lvlmove_la"
                    % (len(pool), len({(m['species']['national'], m['species'].get('form', 0)) for m in pool}),
                       len(la_moves)))
        return
    gen = GEN[g]
    sd = snap(DEX[g])
    av = avail_species(sd, gen)
    names = {s["name"] for s in av.values()}
    fe = {k for k, s in av.items() if not any(e in names for e in s["evos"])}
    tmap = types_for(gen)
    fake = {"fill": None}
    for m in pool:
        if m.get("disguise") or m.get("filler"):
            fail(g, "pool %d disguise/filler in a facility pool" % m["pool_index"])
        check_mon(g, gen, sd, av, fe, tmap, fake, None, m, "pool %d" % m["pool_index"], False)
    types_seen = {t["name"] for m in pool for t in m["types"]}
    INFO.append("%s facility: pool %d, %d species, %d types seen" % (
        g, len(pool), len({m["species"]["national"] for m in pool}), len(types_seen)))


def check_tera_field(g, sd, m, where):
    tt = m.get("tera_type")
    if not tt or T6.get(tt["name"]) != tt["id"]:
        fail(g, "%s tera_type %s" % (where, tt)); return
    r = tt.get("reason", "")
    if r.startswith("boost best move "):
        mvname = r[len("boost best move "):].rsplit(" (", 1)[0]
        mvs = {x["name"] for x in m["moves"]}
        if mvname not in mvs or sd["moves"][tid(mvname)]["type"] != tt["name"]:
            fail(g, "%s tera %s does not match its best move %s" % (where, tt["name"], mvname))
    elif not r.startswith("cover weaknesses"):
        fail(g, "%s tera reason %r" % (where, r))


def check_tournament(path):
    d = json.load(open(path))
    g = d["game"]
    if g not in ("scarlet", "violet") or os.path.basename(path) != g + ".tournament.json":
        fail(g, "tournament: game/file"); return
    keys = [e["key"] for e in d["entrants"]]
    if set(keys) != TOURNEY_EXPECT or len(keys) != len(set(keys)):
        fail(g, "tournament roster %s" % sorted(keys))
    sd = snap("gen9")
    av = avail_species(sd, 9)
    names = {s["name"] for s in av.values()}
    fe = {k for k, s in av.items() if not any(e in names for e in s["evos"])}
    fake = {"fill": None}
    for e in d["entrants"]:
        if len(e["teams"]) != d["teams_per_entrant"]:
            fail(g, "%s team count" % e["key"])
        for t in e["teams"]:
            check_team_shape(g, "%s team %d" % (e["key"], t["index"]), t["party"], 6)
            for m in t["party"]:
                w = "%s team %d %s" % (e["key"], t["index"], m["species"]["name"])
                check_mon(g, 9, sd, av, fe, T6, fake, None, m, w, False)
                check_tera_field(g, sd, m, w)
    if d["id_gaps"]:
        fail(g, "tournament id gaps")


def check_tera(path):
    d = json.load(open(path))
    g = d["game"]
    src = os.path.join(OUT, d["source_file"])
    raw = open(src, "rb").read()
    if hashlib.sha256(raw).hexdigest() != d["source_sha256"]:
        fail(g, "tera: source sha256 differs from %s" % d["source_file"]); return
    base = json.loads(raw)
    sd = snap("gen9")
    if [ld["key"] for ld in base["leaders"]] != [ld["key"] for ld in d["leaders"]]:
        fail(g, "tera: leader keys")
    n = 0
    for bl, tl in zip(base["leaders"], d["leaders"]):
        for bt, tt in zip(bl["teams"], tl["teams"]):
            if len(bt["party"]) != len(tt["tera"]):
                fail(g, "tera: %s team %d size" % (bl["key"], bt["index"]))
            for i, (m, x) in enumerate(zip(bt["party"], tt["tera"])):
                if x["slot"] != i or x["species"]["id"] != m["species"]["id"]:
                    fail(g, "tera: %s team %d slot %d species" % (bl["key"], bt["index"], i))
                check_tera_field(g, sd, dict(m, tera_type=x["tera_type"]), "tera %s team %d slot %d" % (
                    bl["key"], bt["index"], i))
                n += 1
    INFO.append("%s tera: %d members covered, source sha256 matches" % (g, n))


def check_rematch_sha():
    want = {}
    for line in open(os.path.join(HERE, "logs", "out-sha256.txt")):
        h, f = line.split()
        want[f] = h
    bad = [f for f, h in want.items() if hashlib.sha256(open(os.path.join(OUT, f), "rb").read()).hexdigest() != h]
    if bad:
        fail("sha256", "rematch out files changed: %s" % bad)
    INFO.append("rematch out/<game>.json: %d files byte-identical to logs/out-sha256.txt" % (len(want) - len(bad)))


def facility_determinism():
    import facility_pools as FP
    for g in ("crystal", "firered", "legendsarceus", "ultramoon"):
        p = os.path.join(OUT, g + ".facility.json")
        d = json.load(open(p))
        nt = next((len(f["teams"]) for f in d["facilities"] if "teams" in f), 64)
        a = json.dumps(FP.facility_game(g, d["pool_size"], nt, d["seed"]), indent=1, ensure_ascii=False)
        if a != open(p, encoding="utf-8").read():
            fail(g, "facility regenerated bytes differ")
        if json.dumps(FP.facility_game(g, d["pool_size"], nt, d["seed"] + "-x"), indent=1, ensure_ascii=False) == a:
            fail(g, "facility seed has no effect")
    d = json.load(open(os.path.join(OUT, "violet.tournament.json")))
    a = json.dumps(FP.tournament_game("violet", d["teams_per_entrant"], d["seed"]), indent=1, ensure_ascii=False)
    if a != open(os.path.join(OUT, "violet.tournament.json"), encoding="utf-8").read():
        fail("violet", "tournament regenerated bytes differ")
    a = json.dumps(FP.tera_game("scarlet", OUT), indent=1, ensure_ascii=False)
    if a != open(os.path.join(OUT, "scarlet.tera.json"), encoding="utf-8").read():
        fail("scarlet", "tera regenerated bytes differ")
    INFO.append("runtime: facility determinism checked for crystal,firered,legendsarceus,ultramoon; violet "
                "tournament; scarlet tera")


def main():
    files = sorted(f for f in glob.glob(os.path.join(OUT, "*.json")) if os.path.basename(f).count(".") == 1)
    if {os.path.basename(f)[:-5] for f in files} != set(GEN):
        fail("out", "file set %s" % sorted({os.path.basename(f)[:-5] for f in files} ^ set(GEN)))
    for f in files:
        check_file(f)
    fac = sorted(glob.glob(os.path.join(OUT, "*.facility.json")))
    if {os.path.basename(f).split(".")[0] for f in fac} != set(FAC_EXPECT):
        fail("out", "facility file set %s" % sorted({os.path.basename(f).split(".")[0] for f in fac} ^
                                                     set(FAC_EXPECT)))
    for f in fac:
        check_facility(f)
    for g in ("scarlet", "violet"):
        for kind, fn in (("tournament", check_tournament), ("tera", check_tera)):
            p = os.path.join(OUT, "%s.%s.json" % (g, kind))
            if os.path.exists(p):
                fn(p)
            else:
                fail(g, "missing %s.%s.json" % (g, kind))
    check_rematch_sha()
    files = files + fac
    static_scan()
    if RUNTIME and DET_N:
        runtime_guard_and_determinism(DET_N)
        facility_determinism()
    for x in INFO:
        print("INFO", x)
    seen = {}
    for x in FAILS:
        key = re.sub(r"team \d+", "team *", x)
        key = re.sub(r"^(\w+):", r"\1:", key)
        seen.setdefault(key, 0)
        seen[key] += 1
    for k, v in seen.items():
        print("FAIL", k, "" if v == 1 else "(x%d)" % v)
    print("check_teams: %d files, %d FAIL lines (%d distinct), %d INFO" % (len(files), len(FAILS), len(seen),
                                                                           len(INFO)))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
