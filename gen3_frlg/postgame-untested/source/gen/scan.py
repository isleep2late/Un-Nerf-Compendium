#!/usr/bin/env python3
import glob
import json
import os
import re
import sys

PRET = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/AI/pret/pokefirered")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "tables.json")

REGEN_ITEMS = {"ITEM_HP_UP", "ITEM_PROTEIN", "ITEM_IRON", "ITEM_CARBOS", "ITEM_CALCIUM", "ITEM_ZINC", "ITEM_RARE_CANDY"}


def flag_values():
    vals = {"SYS_FLAGS": 0x800}
    txt = open(os.path.join(PRET, "include/constants/flags.h")).read()
    defs = dict(re.findall(r"#define\s+(\w+)\s+(.+?)\s*(?://.*)?$", txt, re.M))

    def ev(name, depth=0):
        if name in vals:
            return vals[name]
        e = defs[name]
        e = re.sub(r"\b([A-Z_][A-Z0-9_]*)\b", lambda m: str(ev(m.group(1), depth + 1)), e)
        v = eval(e)
        vals[name] = v
        return v

    for k in defs:
        try:
            ev(k)
        except Exception:
            pass
    return vals


def sold_tms():
    sold = set()
    for p in glob.glob(os.path.join(PRET, "data/maps/*/scripts.inc")):
        t = open(p).read()
        sold |= set(re.findall(r"\.2byte (ITEM_TM\d\d)", t))
        if "PrizeRoom" in p:
            sold |= set(re.findall(r"setvar VAR_TEMP_1, (ITEM_TM\d\d)", t))
    return sold


def item_ball_items():
    t = open(os.path.join(PRET, "data/scripts/item_ball_scripts.inc")).read()
    return dict(re.findall(r"^(\w+)::\s*\n\s*finditem (ITEM_\w+)", t, re.M))


def main():
    fv = flag_values()
    sold = sold_tms()
    balls = item_ball_items()
    rows = []
    for mj in sorted(glob.glob(os.path.join(PRET, "data/maps/*/map.json"))):
        m = json.load(open(mj))
        name = m["name"]
        for o in m.get("object_events", []):
            item = balls.get(o.get("script", ""))
            if not item:
                continue
            want = (item.startswith("ITEM_TM") and item not in sold) or item in REGEN_ITEMS
            if want and o.get("flag", "0") != "0":
                rows.append({"map": name, "kind": "ball", "item": item, "flag": o["flag"], "value": fv[o["flag"]]})
        for b in m.get("bg_events", []):
            if b.get("type") != "hidden_item":
                continue
            item = b["item"]
            want = (item.startswith("ITEM_TM") and item not in sold) or item in REGEN_ITEMS
            if want:
                rows.append({"map": name, "kind": "hidden", "item": item, "flag": b["flag"], "value": fv[b["flag"]]})
    gifts = [
        ("PewterCity_Gym", "ITEM_TM39", "FLAG_GOT_TM39_FROM_BROCK"),
        ("CeruleanCity_Gym", "ITEM_TM03", "FLAG_GOT_TM03_FROM_MISTY"),
        ("VermilionCity_Gym", "ITEM_TM34", "FLAG_GOT_TM34_FROM_SURGE"),
        ("CeladonCity_Gym", "ITEM_TM19", "FLAG_GOT_TM19_FROM_ERIKA"),
        ("FuchsiaCity_Gym", "ITEM_TM06", "FLAG_GOT_TM06_FROM_KOGA"),
        ("SaffronCity_Gym", "ITEM_TM04", "FLAG_GOT_TM04_FROM_SABRINA"),
        ("CinnabarIsland_Gym", "ITEM_TM38", "FLAG_GOT_TM38_FROM_BLAINE"),
        ("ViridianCity_Gym", "ITEM_TM26", "FLAG_GOT_TM26_FROM_GIOVANNI"),
        ("ViridianCity_Gym", "Giovanni himself", "FLAG_HIDE_VIRIDIAN_GIOVANNI"),
        ("SaffronCity_MrPsychicsHouse", "ITEM_TM29", "FLAG_GOT_TM29_FROM_MR_PSYCHIC"),
        ("Route12_NorthEntrance_2F", "ITEM_TM27", "FLAG_GOT_TM27"),
        ("CeladonCity_DepartmentStore_Roof", "ITEM_TM16", "FLAG_GOT_TM16_FROM_THIRSTY_GIRL"),
        ("CeladonCity_DepartmentStore_Roof", "ITEM_TM20", "FLAG_GOT_TM20_FROM_THIRSTY_GIRL"),
        ("CeladonCity_DepartmentStore_Roof", "ITEM_TM33", "FLAG_GOT_TM33_FROM_THIRSTY_GIRL"),
        ("FiveIsland_MemorialPillar", "ITEM_TM42", "FLAG_GOT_TM42_AT_MEMORIAL_PILLAR"),
        ("SilphCo_11F", "ITEM_MASTER_BALL", "FLAG_GOT_MASTER_BALL_FROM_SILPH"),
    ]
    for mp, item, fl in gifts:
        if item.startswith("ITEM_TM") and item in sold:
            continue
        rows.append({"map": mp, "kind": "gift", "item": item, "flag": fl, "value": fv[fl]})
    legend = [
        ("CeruleanCave_B1F", "SPECIES_MEWTWO", ["FLAG_FOUGHT_MEWTWO"]),
        ("SeafoamIslands_B4F", "SPECIES_ARTICUNO", ["FLAG_FOUGHT_ARTICUNO"]),
        ("PowerPlant", "SPECIES_ZAPDOS", ["FLAG_FOUGHT_ZAPDOS"]),
        ("MtEmber_Summit", "SPECIES_MOLTRES", ["FLAG_FOUGHT_MOLTRES"]),
        ("NavelRock_Base", "SPECIES_LUGIA", ["FLAG_FOUGHT_LUGIA", "FLAG_LUGIA_FLEW_AWAY"]),
        ("NavelRock_Summit", "SPECIES_HO_OH", ["FLAG_FOUGHT_HO_OH", "FLAG_HO_OH_FLEW_AWAY"]),
        ("BirthIsland_Exterior", "SPECIES_DEOXYS", ["FLAG_FOUGHT_DEOXYS", "FLAG_DEOXYS_FLEW_AWAY"]),
    ]
    statics = [
        ("Route12", "SPECIES_SNORLAX", ["FLAG_HIDE_ROUTE_12_SNORLAX", "FLAG_WOKE_UP_ROUTE_12_SNORLAX"]),
        ("Route16", "SPECIES_SNORLAX", ["FLAG_HIDE_ROUTE_16_SNORLAX"]),
        ("PowerPlant", "SPECIES_ELECTRODE", ["FLAG_FOUGHT_POWER_PLANT_ELECTRODE_1"]),
        ("PowerPlant", "SPECIES_ELECTRODE", ["FLAG_FOUGHT_POWER_PLANT_ELECTRODE_2"]),
    ]
    leg = [{"map": a, "species": b, "flags": [{"flag": f, "value": fv[f]} for f in c]} for a, b, c in legend]
    sta = [{"map": a, "species": b, "flags": [{"flag": f, "value": fv[f]} for f in c]} for a, b, c in statics]
    out = {"soldTMs": sorted(sold), "items": rows, "legendaries": leg, "statics": sta,
           "constants": {k: fv[k] for k in ["FLAG_SYS_GAME_CLEAR", "FLAG_RECEIVED_AURORA_TICKET", "FLAG_RECEIVED_MYSTIC_TICKET",
                                            "FLAG_MYSTERY_GIFT_DONE", "FLAG_HIDE_MG_DELIVERYMEN"]}}
    json.dump(out, open(OUT, "w"), indent=1)
    tms = sorted(set(r["item"] for r in rows if r["item"].startswith("ITEM_TM")))
    print("rows %d, distinct TMs %d: %s" % (len(rows), len(tms), " ".join(t[5:] for t in tms)))
    allt = set("ITEM_TM%02d" % i for i in range(1, 51))
    print("TMs with no regenerating source:", sorted(allt - set(tms) - sold))


if __name__ == "__main__":
    main()
