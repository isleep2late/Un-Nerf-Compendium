# c7build.py config: Pocket Monsters Aka/Midori/Ao, English translation pocketrgb-en (round 6 tree)
import re
W = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work"
B = W + "/w1live-q15b/gen1/rgb-en"
L255ROMS = W + "/oak/rgb-jp/c1caps/build-level/en"
D1 = W + "/oak/rgb-jp/c7rematch"  # round 7 (lane D1) build: POOL must equal it
EXT = ".gbc"
SWITCH = "constants.asm"
MAKE_PREFIX = "PATH=/home/gyarados/AI/is2l-cloud/scratch/v103-w11-builds/src/rgbds-0.6.1:$PATH "
CUR_SPECIES = "wd0b5"
TREE_ASM = "unc_rematch_tree_rgb.asm"
EXTRA_FILES = [("unc_rematch_compat_old.inc", "engine/unc_rematch_compat.inc")]
TREES = {
    "en": {"targets": ["pocketred.gbc", "pocketgreen.gbc", "pocketblue.gbc"],
           "json": {"pocketred": "red", "pocketgreen": "red", "pocketblue": "blue"},
           "vdef": {"pocketred": "_RED", "pocketgreen": "_GREEN", "pocketblue": "_BLUE"},
           "neither_expect": {"pocketred": "5c88b7cae150c751c95bb20d73235013bac8d134",
                              "pocketgreen": "84fa7c3e8cfa42fdd609c778800c5e0bdec5434a",
                              "pocketblue": "752c5aa3e7e72166693abc8593718ca55bd2f890"}},
}
LEADER_TEXTS = ["PewterGymText1", "CeruleanGymText1", "LTSurgeText", "CeladonGymText1",
                "FuchsiaGymText1", "SaffronGymText1", "CinnabarGymText1", "ViridianGymText1",
                "LoreleiText1", "BrunoText1", "AgathaText1", "LanceText1", "GaryText1"]
FILES = ["PewterGym", "CeruleanGym", "VermilionGym", "CeladonGym", "FuchsiaGym", "SaffronGym",
         "CinnabarGym", "ViridianGym", "LoreleisRoom", "BrunosRoom", "AgathasRoom", "LancesRoom", "ChampionsRoom"]
LEADER_FILES = dict(zip(LEADER_TEXTS, FILES))


def champ_ready(T):
    src = open(T + "/scripts/ChampionsRoom.asm").read()
    i = src.index("ChampionsRoom_ScriptPointers:")
    ptrs = re.findall(r"^\s*dw\s+(\w+)", src[i:i + 400], re.M)
    k = ptrs.index("GaryScript2")
    body = src[src.index("GaryScript2:"):src.index("GaryScript3:")]
    assert "call DisplayTextID" in body and "OPP_" in body
    return k
