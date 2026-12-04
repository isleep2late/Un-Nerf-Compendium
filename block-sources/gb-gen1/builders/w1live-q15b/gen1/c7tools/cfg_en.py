# c7build.py config: English Red/Blue/Yellow (pret pokered/pokeyellow trees of round 6)
import re
W = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work"
B = W + "/w1live-q15b/gen1/en-rby"
L255ROMS = W + "/oak/en-rby/c1caps/roms/level"
D1 = W + "/oak/en-rby/c7rematch"  # round 7 (lane D1) build: POOL must equal it
EXT = ".gbc"
SWITCH = "data/maps/unnerf_switches.asm"
MAKE_PREFIX = "PATH=/home/gyarados/.local/bin:$PATH "
CUR_SPECIES = "wCurSpecies"
TREE_ASM = "unc_rematch_tree_en.asm"
TREES = {
    "pokered": {"targets": ["pokered.gbc", "pokeblue.gbc"], "json": {"pokered": "red", "pokeblue": "blue"},
                "vdef": {"pokered": "_RED", "pokeblue": "_BLUE"},
                "neither_expect": {"pokered": "ffb93427ff73c42732b4d1b55c5f43a4e2d87658",
                                   "pokeblue": "8cf3b30f569de47b7364a0916680ed126d566df3"}},
    "pokeyellow": {"targets": ["pokeyellow.gbc"], "json": {"pokeyellow": "yellow"},
                   "neither_expect": {"pokeyellow": "bf24678b7198b9141d67be4252d05c74b52a80b0"}},
}
LEADER_TEXTS = ["PewterGymBrockText", "CeruleanGymMistyText", "VermilionGymLTSurgeText",
                "CeladonGymErikaText", "FuchsiaGymKogaText", "SaffronGymSabrinaText",
                "CinnabarGymBlaineText", "ViridianGymGiovanniText", "LoreleisRoomLoreleiText",
                "BrunosRoomBrunoText", "AgathasRoomAgathaText", "LancesRoomLanceText",
                "ChampionsRoomRivalText"]
FILES = ["PewterGym", "CeruleanGym", "VermilionGym", "CeladonGym", "FuchsiaGym", "SaffronGym",
         "CinnabarGym", "ViridianGym", "LoreleisRoom", "BrunosRoom", "AgathasRoom", "LancesRoom", "ChampionsRoom"]
LEADER_FILES = dict(zip(LEADER_TEXTS, FILES))


def champ_ready(T):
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
    raise SystemExit("no ready script")
