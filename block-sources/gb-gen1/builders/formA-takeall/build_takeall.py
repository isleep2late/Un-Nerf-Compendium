import os, sys, json, hashlib
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "w1live-q15b", "gen1", "c7tools"))
sys.path.insert(0, os.path.join(H, "..", "..", "..", "shared", "gymteams", "writers"))
import formA_rematch as F
import gen1_asm as G
CLS = {"BROCK": 34, "MISTY": 35, "LT_SURGE": 36, "ERIKA": 37, "KOGA": 38, "BLAINE": 39, "SABRINA": 40,
       "GIOVANNI": 29, "LORELEI": 44, "BRUNO": 33, "AGATHA": 46, "LANCE": 47, "RIVAL3": 43}
GAME = {"midori": "midori", "ao": "ao", "aka": "aka"}
_orig = F.gen_sources


def gen_sources(key, wd, out, sites, L, clean, l255, live=False):
    _orig(key, wd, out, sites, L, clean, l255, live)
    if not os.environ.get("UNC_GYMTEAMS"):
        return
    lines = G.block(GAME[key], "UncGymTeams")
    for c, v in CLS.items():
        lines = [x.replace("db OPP_%s," % c, "db %d," % (v + 200)) for x in lines]
    assert not any("OPP_" in x for x in lines)
    os.makedirs(wd + "/data", exist_ok=True)
    open(wd + "/data/unc_gymteams.inc", "w").write("\n".join(lines) + "\n")
    r = F.ram(key)
    with open(wd + "/formA_defs.inc", "a") as f:
        f.write("DEF UNC_GYMTEAMS EQU 1\nDEF wTrainerNo EQU $%04x\n" % r["wTrainerNo"])
    m = open(wd + "/main.asm").read()
    m += 'INCLUDE "%s/unc_gymteams.asm"\n' % H
    open(wd + "/main.asm", "w").write(m)


F.gen_sources = gen_sources
F.HERE = H
if __name__ == "__main__":
    sys.argv = [sys.argv[0]] + sys.argv[1:]
    F.main()
