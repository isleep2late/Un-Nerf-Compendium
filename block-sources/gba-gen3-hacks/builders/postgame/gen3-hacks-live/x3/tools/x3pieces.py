"""UNTESTED DRAFT (lane X3; lane K1 adds SoulGold: its legendary objects read from its own map tables, see sg_legends). PIECES for Heart & Soul and Elite Redux: battled legendaries come back after the first
Champion win (lane H2's method). The legendary objects are read from the hack's own public source: every object in
data/maps/*/map.json whose graphics id is a legendary Pokemon, with its hide flag (Heart & Soul: flags_hns.h values;
Elite Redux: flags.h). On each map transition, once the Champion's trainer flag is set, those flags are cleared."""
import glob
import json
import os
import struct

import h3

REFTREE = "/home/gyarados/AI/Games/is2l/bundle-2026-10-12/scratch/hu-ref"
LEG = set("""ARTICUNO ZAPDOS MOLTRES MEWTWO MEW RAIKOU ENTEI SUICUNE LUGIA HO_OH HOOH CELEBI REGIROCK REGICE REGISTEEL
LATIAS LATIOS KYOGRE GROUDON RAYQUAZA JIRACHI DEOXYS UXIE MESPRIT AZELF DIALGA PALKIA HEATRAN REGIGIGAS GIRATINA CRESSELIA
MANAPHY DARKRAI SHAYMIN ARCEUS VICTINI COBALION TERRAKION VIRIZION TORNADUS THUNDURUS RESHIRAM ZEKROM LANDORUS KYUREM
MELOETTA GENESECT XERNEAS YVELTAL ZYGARDE DIANCIE HOOPA VOLCANION""".split())
TREE = {"heart-and-soul": "heart-and-soul-2.0.6", "elite-redux": "elite-redux"}
HOOK = {"heart-and-soul": ("ClearTempFieldEventData", 0x0811E3A0, "refsym unique+callgraph"),
        "elite-redux": ("TrySpawnObjectEvents", 0x08119938, "refsym unique+callgraph; RunOnTransitionMapScript "
                        "0x081F60D8 starts with a BL and cannot be wrapped"),
        "soulgold-gba": ("TrySpawnObjectEvents", 0x0813E9C8, "refsym unique (lane K1)")}


def sg_legends(hk):
    """lane K1: SoulGold has no public source. Its legendary encounters set VAR_0x8004 = species and VAR_0x8005 =
    level and call a battle special (setvar 0x8004, <legend>; setvar 0x8005, <level>; read from its own scripts).
    Every map object (map tables walked with lane H2's walker on the Emerald layout) whose own script does this within
    its first 0x130 bytes and has a hide flag 0x20-0x3FFF is a battled legendary object."""
    import re
    import struct as st
    import k1lib as KL
    rom = hk.rom
    KL.setup(hk.key, rom)
    spn = {v: k[8:] for k, v in hk.d.c["species"].items()}
    leg = {v: n for v, n in spn.items() if n in LEG or n.replace("_", "") in LEG}
    pat = re.compile(rb"\x16\x04\x80(" + b"|".join(re.escape(st.pack("<H", v)) for v in leg) + rb")\x16\x05\x80(.)\x00",
                     re.S)
    rows, flags = [], set()
    for g, n, h in KL.maps(rom, int(hk.d.rs["gMapGroups"]["addr"], 16)):
        for e in KL.map_events(rom, h)["objects"]:
            if e["script"] is None or not 0x20 <= e["flag"] < 0x4000:
                continue
            m = pat.search(rom[e["script"]:e["script"] + 0x130])
            if m:
                sp = st.unpack("<H", m.group(1))[0]
                flags.add(e["flag"])
                rows.append({"map": "%d.%d" % (g, n), "localId": e["localId"], "species": leg[sp], "level": m.group(2)[0],
                             "flag": "0x%03X" % e["flag"], "script": "0x%07X" % (0x08000000 + e["script"])})
    return sorted(flags), rows


def legend_flags(hk):
    fl = hk.d.c["flags"]
    rows, flags = [], set()
    for f in sorted(glob.glob(os.path.join(REFTREE, TREE[hk.key], "data", "maps", "*", "map.json"))):
        m = json.load(open(f))
        for o in m.get("object_events", []):
            g = str(o.get("graphics_id", ""))
            fn = str(o.get("flag", "0"))
            name = g.split("SPECIES_")[-1] if "SPECIES_" in g else g.replace("OBJ_EVENT_GFX_", "")
            if name in LEG and fn in fl and 0x20 <= fl[fn] < 0x1000:
                flags.add(fl[fn])
                rows.append({"map": m.get("name"), "gfx": g, "flag": fn, "value": "0x%03X" % fl[fn]})
    return sorted(flags), rows


def build(hk):
    if hk.key not in TREE and hk.key != "soulgold-gba":
        raise h3.H3Error("PIECES needs the hack's map sources")
    blk = h3.Block("PIECES")
    blk.defs.update(hk.common())
    blk.defs.update({"A_FlagGet": "0x%08Xu" % hk.a["FlagGet"], "A_FlagClear": "0x%08Xu" % hk.a["FlagClear"]})
    js = json.load(open(os.path.join(hk.gen_dir, hk.key + ".rematch.json")))
    champ = [L for L in js["leaders"] if L["role"] == "champion"][0]
    tfs = hk.d.c["flags"].get("TRAINER_FLAGS_START", 0x500)
    if hk.key == "soulgold-gba":
        tfs = 0x500   # read from SoulGold's HasTrainerBeenFought 0x080BF208: movs r3,#160 ; lsls r3,#19 (>> 16)
    blk.defs["PC_CHAMP_FLAG"] = "0x%X" % (tfs + champ["trainer_ids"][0])
    name, addr, how = HOOK[hk.key]
    blk.hooks = [h3.hook_site(hk.rom, "PcHook", addr, "wrap")]
    blk.targets = {"PcHook": "pc_PcHook"}
    flags, rows = sg_legends(hk) if hk.key == "soulgold-gba" else legend_flags(hk)
    blk.asm += h3.asm_bytes("pc_flags", struct.pack("<%dH" % (len(flags) + 1), *(flags + [0xFFFF])), 1)
    blk.info = {"legend_flags": rows, "hook": "%s 0x%08X (%s), wrapped" % (name, addr, how),
                "unlock": "flag 0x%X = TRAINER_FLAGS_START + %d (%s)" % (tfs + champ["trainer_ids"][0],
                                                                     champ["trainer_ids"][0], champ["name"]),
                "flags_source": "SoulGold's own map tables and scripts (lane K1)" if hk.key == "soulgold-gba" else hk.d.flag_src,
                "not_in_this_block": "all three starters and both of every either/or gift or fossil: block CHOICES (lane K1)"}
    return blk
