#!/usr/bin/env python3
import json, glob, os, re, sys

REF = sys.argv[1]
OUT = sys.argv[2]
REPORT = sys.argv[3]

VITAMINS = {
    "ITEM_HP_UP", "ITEM_PROTEIN", "ITEM_IRON", "ITEM_CARBOS", "ITEM_CALCIUM",
    "ITEM_ZINC", "ITEM_PP_UP", "ITEM_PP_MAX", "ITEM_RARE_CANDY", "ITEM_MASTER_BALL",
}

def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()

def repeatable_tms():
    s = set()
    for f in glob.glob(os.path.join(REF, "data/maps/*/scripts.inc")):
        s |= set(re.findall(r"\.2byte (ITEM_TM_[A-Z0-9_]+)", read(f)))
    gc = read(os.path.join(REF, "data/maps/MauvilleCity_GameCorner/scripts.inc"))
    s |= set(re.findall(r"additem (ITEM_TM_[A-Z0-9_]+)", gc))
    s |= {"ITEM_TM_RETURN", "ITEM_TM_FRUSTRATION"}
    return s

def ball_items():
    m = {}
    txt = read(os.path.join(REF, "data/scripts/item_ball_scripts.inc"))
    for lab, item in re.findall(r"^(\w+)::\s*\n\s*finditem (ITEM_[A-Z0-9_]+)", txt, re.M):
        m[lab] = item
    return m

def wanted(item, rep):
    if item.startswith("ITEM_TM_"):
        return item not in rep
    return item in VITAMINS

def main():
    rep = repeatable_tms()
    balls = ball_items()
    rows = []
    for f in sorted(glob.glob(os.path.join(REF, "data/maps/*/map.json"))):
        mapname = os.path.basename(os.path.dirname(f))
        j = json.loads(read(f))
        for o in j.get("object_events", []) or []:
            scr = o.get("script", "")
            if scr in balls and wanted(balls[scr], rep):
                fl = o.get("flag", "0")
                if fl and fl != "0":
                    rows.append(("ball", mapname, balls[scr], fl))
        for b in j.get("bg_events", []) or []:
            if b.get("type") == "hidden_item" and wanted(b.get("item", ""), rep):
                rows.append(("hidden", mapname, b["item"], b["flag"]))

    gifts = [
        ("gym", "RustboroCity_Gym", "ITEM_TM_ROCK_TOMB", "FLAG_RECEIVED_TM_ROCK_TOMB"),
        ("gym", "DewfordTown_Gym", "ITEM_TM_BULK_UP", "FLAG_RECEIVED_TM_BULK_UP"),
        ("gym", "MauvilleCity_Gym", "ITEM_TM_SHOCK_WAVE", "FLAG_RECEIVED_TM_SHOCK_WAVE"),
        ("gym", "LavaridgeTown_Gym_1F", "ITEM_TM_OVERHEAT", "FLAG_RECEIVED_TM_OVERHEAT"),
        ("gym", "PetalburgCity_Gym", "ITEM_TM_FACADE", "FLAG_RECEIVED_TM_FACADE"),
        ("gym", "FortreeCity_Gym", "ITEM_TM_AERIAL_ACE", "FLAG_RECEIVED_TM_AERIAL_ACE"),
        ("gym", "MossdeepCity_Gym", "ITEM_TM_CALM_MIND", "FLAG_RECEIVED_TM_CALM_MIND"),
        ("gym", "SootopolisCity_Gym_1F", "ITEM_TM_WATER_PULSE", "FLAG_RECEIVED_TM_WATER_PULSE"),
        ("npc", "SlateportCity_OceanicMuseum_1F", "ITEM_TM_THIEF", "FLAG_RECEIVED_TM_THIEF"),
        ("npc", "SlateportCity_OceanicMuseum_1F", "giver returns", "FLAG_HIDE_SLATEPORT_CITY_OCEANIC_MUSEUM_FAMILIAR_AQUA_GRUNT"),
        ("npc", "Route114_FossilManiacsHouse", "ITEM_TM_DIG", "FLAG_RECEIVED_TM_DIG"),
        ("npc", "LilycoveCity_House2", "ITEM_TM_REST", "FLAG_RECEIVED_TM_REST"),
        ("npc", "SSTidalRooms", "ITEM_TM_SNATCH", "FLAG_RECEIVED_TM_SNATCH"),
        ("npc", "SSTidalRooms", "giver returns", "FLAG_HIDE_SS_TIDAL_ROOMS_SNATCH_GIVER"),
        ("npc", "Route104", "ITEM_TM_BULLET_SEED", "FLAG_RECEIVED_TM_BULLET_SEED"),
        ("npc", "Route114", "ITEM_TM_ROAR", "FLAG_RECEIVED_TM_ROAR"),
        ("npc", "Route123", "ITEM_TM_GIGA_DRAIN", "FLAG_RECEIVED_TM_GIGA_DRAIN"),
        ("npc", "SootopolisCity_House1", "ITEM_TM_BRICK_BREAK", "FLAG_RECEIVED_TM_BRICK_BREAK"),
        ("npc", "DewfordTown_Hall", "ITEM_TM_SLUDGE_BOMB", "FLAG_RECEIVED_TM_SLUDGE_BOMB"),
        ("npc", "VerdanturfTown_BattleTentLobby", "ITEM_TM_ATTRACT", "FLAG_RECEIVED_TM_ATTRACT"),
        ("npc", "SlateportCity_BattleTentLobby", "ITEM_TM_TORMENT", "FLAG_RECEIVED_TM_TORMENT"),
        ("npc", "FortreeCity_House2", "ITEM_TM_HIDDEN_POWER", "FLAG_RECEIVED_TM_HIDDEN_POWER"),
        ("npc", "GraniteCave_StevensRoom", "ITEM_TM_STEEL_WING (post-game script)", "FLAG_HIDE_GRANITE_CAVE_STEVEN"),
    ]

    legend = [
        ("legend", "DesertRuins", "Regirock", "FLAG_DEFEATED_REGIROCK"),
        ("legend", "IslandCave", "Regice", "FLAG_DEFEATED_REGICE"),
        ("legend", "AncientTomb", "Registeel", "FLAG_DEFEATED_REGISTEEL"),
        ("legend", "MarineCave_End", "Kyogre", "FLAG_DEFEATED_KYOGRE"),
        ("legend", "TerraCave_End", "Groudon", "FLAG_DEFEATED_GROUDON"),
        ("legend", "SkyPillar_Top", "Rayquaza", "FLAG_DEFEATED_RAYQUAZA"),
        ("legend", "SouthernIsland_Interior", "Latias/Latios", "FLAG_DEFEATED_LATIAS_OR_LATIOS"),
        ("legend", "SouthernIsland_Interior", "Latias/Latios", "FLAG_CAUGHT_LATIAS_OR_LATIOS"),
        ("legend", "FarawayIsland_Interior", "Mew", "FLAG_DEFEATED_MEW"),
        ("legend", "FarawayIsland_Interior", "Mew", "FLAG_CAUGHT_MEW"),
        ("legend", "BirthIsland_Exterior", "Deoxys", "FLAG_DEFEATED_DEOXYS"),
        ("legend", "BirthIsland_Exterior", "Deoxys", "FLAG_BATTLED_DEOXYS"),
        ("legend", "NavelRock_Bottom", "Lugia", "FLAG_DEFEATED_LUGIA"),
        ("legend", "NavelRock_Bottom", "Lugia", "FLAG_CAUGHT_LUGIA"),
        ("legend", "NavelRock_Top", "Ho-Oh", "FLAG_DEFEATED_HO_OH"),
        ("legend", "NavelRock_Top", "Ho-Oh", "FLAG_CAUGHT_HO_OH"),
        ("static", "NewMauville_Inside", "Voltorb 1", "FLAG_DEFEATED_VOLTORB_1_NEW_MAUVILLE"),
        ("static", "NewMauville_Inside", "Voltorb 2", "FLAG_DEFEATED_VOLTORB_2_NEW_MAUVILLE"),
        ("static", "NewMauville_Inside", "Voltorb 3", "FLAG_DEFEATED_VOLTORB_3_NEW_MAUVILLE"),
        ("static", "AquaHideout_B1F", "Electrode 1", "FLAG_DEFEATED_ELECTRODE_1_AQUA_HIDEOUT"),
        ("static", "AquaHideout_B1F", "Electrode 2", "FLAG_DEFEATED_ELECTRODE_2_AQUA_HIDEOUT"),
        ("static", "Route119", "Kecleon 1", "FLAG_HIDE_ROUTE_119_KECLEON_1"),
        ("static", "Route119", "Kecleon 2", "FLAG_HIDE_ROUTE_119_KECLEON_2"),
        ("static", "Route120", "Kecleon 1", "FLAG_HIDE_ROUTE_120_KECLEON_1"),
        ("static", "Route120", "Kecleon 2", "FLAG_HIDE_ROUTE_120_KECLEON_2"),
        ("static", "Route120", "Kecleon 3", "FLAG_HIDE_ROUTE_120_KECLEON_3"),
        ("static", "Route120", "Kecleon 4", "FLAG_HIDE_ROUTE_120_KECLEON_4"),
        ("static", "Route120", "Kecleon 5", "FLAG_HIDE_ROUTE_120_KECLEON_5"),
    ]

    if os.environ.get("PG_EM_SUDOWOODO") == "1":
        legend.append(("static", "BattleFrontier_OutsideEast", "Sudowoodo", "FLAG_DEFEATED_SUDOWOODO"))

    giftmons = [
        ("giftmon", "LavaridgeTown", "Wynaut egg", "FLAG_RECEIVED_LAVARIDGE_EGG"),
        ("giftmon", "MossdeepCity_StevensHouse", "Beldum ball", "FLAG_HIDE_MOSSDEEP_CITY_STEVENS_HOUSE_BELDUM_POKEBALL"),
        ("giftmon", "Route119_WeatherInstitute_2F", "Castform", "FLAG_RECEIVED_CASTFORM"),
    ]
    condrows = [
        ("giftitem-if-chosen", "DesertUnderpass", "the fossil the player did not take at Mirage Tower",
         "FLAG_HIDE_DESERT_UNDERPASS_FOSSIL"),
    ]
    giftitems = [
        ("giftitem", "DewfordTown_House2", "ITEM_SILK_SCARF", "FLAG_RECEIVED_SILK_SCARF"),
        ("giftitem", "FortreeCity_House4", "ITEM_MENTAL_HERB", "FLAG_RECEIVED_MENTAL_HERB"),
        ("giftitem", "LavaridgeTown_HerbShop", "ITEM_CHARCOAL", "FLAG_RECEIVED_CHARCOAL"),
        ("giftitem", "MossdeepCity", "ITEM_KINGS_ROCK", "FLAG_RECEIVED_KINGS_ROCK"),
        ("giftitem", "MossdeepCity_SpaceCenter_1F", "ITEM_SUN_STONE", "FLAG_RECEIVED_SUN_STONE_MOSSDEEP"),
        ("giftitem", "MtPyre_1F", "ITEM_CLEANSE_TAG", "FLAG_RECEIVED_CLEANSE_TAG"),
        ("giftitem", "PetalburgWoods", "ITEM_MIRACLE_SEED", "FLAG_RECEIVED_MIRACLE_SEED"),
        ("giftitem", "LittlerootTown_BrendansHouse_1F/MaysHouse_1F", "ITEM_AMULET_COIN", "FLAG_RECEIVED_AMULET_COIN"),
        ("giftitem", "Route104", "ITEM_WHITE_HERB", "FLAG_RECEIVED_WHITE_HERB"),
        ("giftitem", "Route109", "ITEM_SOFT_SAND", "FLAG_RECEIVED_SOFT_SAND"),
        ("giftitem", "Route111_WinstrateFamilysHouse", "ITEM_MACHO_BRACE", "FLAG_RECEIVED_MACHO_BRACE"),
        ("giftitem", "RustboroCity_DevonCorp_3F", "ITEM_EXP_SHARE", "FLAG_RECEIVED_EXP_SHARE"),
        ("giftitem", "RustboroCity_PokemonSchool", "ITEM_QUICK_CLAW", "FLAG_RECEIVED_QUICK_CLAW"),
        ("giftitem", "SlateportCity_PokemonFanClub", "ITEM_SOOTHE_BELL", "FLAG_RECEIVED_SOOTHE_BELL"),
        ("giftitem", "ShoalCave_LowTideLowerRoom", "ITEM_FOCUS_BAND", "FLAG_RECEIVED_FOCUS_BAND"),
    ]
    if os.environ.get("PG_NO_GIFTS") == "1":
        giftmons = []
        giftitems = []
        condrows = []

    allrows = rows + gifts + legend + giftmons + giftitems
    seen = set()
    lines = ["#include \"constants/flags.h\"", "", "\t.section .rodata.pgflags,\"a\"", "\t.align 1", "\t.global PG_RegenFlags", "PG_RegenFlags:"]
    n = 0
    for kind, mapname, what, fl in allrows:
        if fl in seen:
            continue
        seen.add(fl)
        lines.append("\t.2byte %s" % fl)
        n += 1
    lines.append("\t.2byte 0xFFFF")
    lines.append("")
    with open(OUT, "w") as f:
        f.write("\n".join(lines))
    with open(REPORT, "w") as f:
        f.write("kind\tmap\twhat\tflag\n")
        for r in allrows + condrows:
            f.write("\t".join(r) + "\n")
    print("flags:", n, "balls/hidden:", len(rows))

main()
