import os, re

MAPS = {
    "VIRIDIAN_CITY": 0x01, "CERULEAN_CITY": 0x03, "CELADON_CITY": 0x06, "ROUTE_2": 0x0D, "ROUTE_4": 0x0F,
    "ROUTE_9": 0x14, "ROUTE_12": 0x17, "ROUTE_15": 0x1A, "ROUTE_22": 0x21, "ROUTE_24": 0x23, "ROUTE_25": 0x24,
    "VIRIDIAN_GYM": 0x2D, "PEWTER_GYM": 0x36, "MT_MOON_1F": 0x3B, "MT_MOON_B2F": 0x3D, "CERULEAN_GYM": 0x41,
    "POWER_PLANT": 0x53, "VERMILION_GYM": 0x5C, "SS_ANNE_1F_ROOMS": 0x66, "SS_ANNE_2F_ROOMS": 0x67,
    "SS_ANNE_B1F_ROOMS": 0x68, "VICTORY_ROAD_1F": 0x6C, "LANCES_ROOM": 0x71, "CELADON_MART_3F": 0x7C,
    "CELADON_MART_ROOF": 0x7E, "CELADON_GYM": 0x86, "POKEMON_TOWER_4F": 0x91, "POKEMON_TOWER_6F": 0x93,
    "WARDENS_HOUSE": 0x9B, "FUCHSIA_GYM": 0x9D, "POKEMON_MANSION_1F": 0xA5, "CINNABAR_GYM": 0xA6,
    "CINNABAR_LAB_METRONOME_ROOM": 0xA9, "INDIGO_PLATEAU_LOBBY": 0xAE, "COPYCATS_HOUSE_2F": 0xB0,
    "SAFFRON_GYM": 0xB2, "MR_PSYCHICS_HOUSE": 0xB7, "ROUTE_12_GATE_2F": 0xC3, "VICTORY_ROAD_3F": 0xC6,
    "ROCKET_HIDEOUT_B3F": 0xC9, "ROCKET_HIDEOUT_B4F": 0xCA, "SILPH_CO_2F": 0xCF, "SILPH_CO_5F": 0xD2,
    "SILPH_CO_6F": 0xD3, "SILPH_CO_7F": 0xD4, "POKEMON_MANSION_2F": 0xD6, "POKEMON_MANSION_3F": 0xD7,
    "POKEMON_MANSION_B1F": 0xD8, "SAFARI_ZONE_EAST": 0xD9, "SAFARI_ZONE_NORTH": 0xDA, "SILPH_CO_10F": 0xEA,
    "ROUTE_16": 0x1B, "SEAFOAM_ISLANDS_B4F": 0xA2, "VICTORY_ROAD_2F": 0xC2, "CERULEAN_CAVE_B1F": 0xE3, "SILPH_CO_11F": 0xEB,
}

ITEMS = {"HP_UP": 0x23, "PROTEIN": 0x24, "IRON": 0x25, "CARBOS": 0x26, "CALCIUM": 0x27, "RARE_CANDY": 0x28, "PP_UP": 0x4F, "ETHER": 0x50}

def tm(n):
    return 0xC8 + n

BALLS = [
    ("SILPH_CO_7F", 0xA9, 11, "TM03", tm(3)),
    ("ROUTE_4", 0x1B, 3, "TM04", tm(4)),
    ("SS_ANNE_1F_ROOMS", 0x72, 10, "TM08", tm(8)),
    ("ROCKET_HIDEOUT_B3F", 0x81, 3, "TM10", tm(10)),
    ("MT_MOON_1F", 0x6C, 13, "TM12", tm(12)),
    ("POKEMON_MANSION_B1F", 0xC0, 5, "TM14", tm(14)),
    ("ROUTE_12", 0x1E, 9, "TM16", tm(16)),
    ("ROUTE_25", 0x26, 10, "TM19", tm(19)),
    ("ROUTE_15", 0x20, 11, "TM20", tm(20)),
    ("POKEMON_MANSION_B1F", 0xC1, 6, "TM22", tm(22)),
    ("POWER_PLANT", 0x59, 13, "TM25", tm(25)),
    ("SILPH_CO_10F", 0xB4, 4, "TM26", tm(26)),
    ("ROUTE_9", 0x1C, 10, "TM30", tm(30)),
    ("SAFARI_ZONE_NORTH", 0xC8, 2, "TM40", tm(40)),
    ("VICTORY_ROAD_1F", 0xD4, 3, "TM43", tm(43)),
    ("SS_ANNE_B1F_ROOMS", 0x76, 10, "TM44", tm(44)),
    ("ROUTE_24", 0x25, 8, "TM45", tm(45)),
    ("VICTORY_ROAD_3F", 0x79, 6, "TM47", tm(47)),
    ("MT_MOON_1F", 0x69, 10, "RARE_CANDY", 0x28),
    ("POKEMON_MANSION_B1F", 0xBE, 3, "RARE_CANDY", 0x28),
    ("POKEMON_TOWER_6F", 0x3E, 4, "RARE_CANDY", 0x28),
    ("POWER_PLANT", 0x58, 12, "RARE_CANDY", 0x28),
    ("ROCKET_HIDEOUT_B3F", 0x82, 4, "RARE_CANDY", 0x28),
    ("SS_ANNE_2F_ROOMS", 0x74, 9, "RARE_CANDY", 0x28),
    ("SILPH_CO_10F", 0xB5, 5, "RARE_CANDY", 0x28),
    ("VICTORY_ROAD_1F", 0xD5, 4, "RARE_CANDY", 0x28),
    ("WARDENS_HOUSE", 0x47, 2, "RARE_CANDY", 0x28),
    ("MT_MOON_B2F", 0x6F, 8, "HP_UP", 0x23),
    ("POKEMON_TOWER_4F", 0x3C, 6, "HP_UP", 0x23),
    ("POWER_PLANT", 0x57, 11, "HP_UP", 0x23),
    ("ROCKET_HIDEOUT_B4F", 0x84, 5, "HP_UP", 0x23),
    ("ROUTE_2", 0x1A, 2, "HP_UP", 0x23),
    ("SILPH_CO_6F", 0xA1, 9, "HP_UP", 0x23),
    ("SAFARI_ZONE_NORTH", 0xC7, 1, "PROTEIN", 0x24),
    ("SILPH_CO_5F", 0x9C, 7, "PROTEIN", 0x24),
    ("POKEMON_MANSION_3F", 0xBD, 4, "IRON", 0x25),
    ("ROCKET_HIDEOUT_B4F", 0x86, 7, "IRON", 0x25),
    ("ROUTE_12", 0x1F, 10, "IRON", 0x25),
    ("POKEMON_MANSION_1F", 0x49, 3, "CARBOS", 0x26),
    ("POWER_PLANT", 0x56, 10, "CARBOS", 0x26),
    ("SAFARI_ZONE_EAST", 0xC5, 3, "CARBOS", 0x26),
    ("SILPH_CO_10F", 0xB6, 6, "CARBOS", 0x26),
    ("POKEMON_MANSION_2F", 0xBB, 2, "CALCIUM", 0x27),
    ("SILPH_CO_7F", 0xA8, 10, "CALCIUM", 0x27),
]

PEOPLE = [
    ("VIRIDIAN_GYM", 0x32, 1, "HS_VIRIDIAN_GYM_GIOVANNI"),
    ("CERULEAN_CITY", 0x06, 2, "HS_CERULEAN_ROCKET"),
]

STANDING = [
    ("ROUTE_12", 0x1D, 1, "HS_ROUTE_12_SNORLAX"),
    ("ROUTE_16", 0x21, 7, "HS_ROUTE_16_SNORLAX"),
    ("POWER_PLANT", 0x55, 9, "HS_ZAPDOS"),
    ("VICTORY_ROAD_2F", 0x5B, 6, "HS_MOLTRES"),
    ("CERULEAN_CAVE_B1F", 0xD1, 1, "HS_MEWTWO"),
    ("SEAFOAM_ISLANDS_B4F", 0xE3, 3, "HS_ARTICUNO"),
]

STANDING_EVENTS = [
    ("ROUTE_12", "EVENT_FIGHT_ROUTE12_SNORLAX", 0x48E),
    ("ROUTE_12", "EVENT_BEAT_ROUTE12_SNORLAX", 0x48F),
    ("ROUTE_16", "EVENT_FIGHT_ROUTE16_SNORLAX", 0x4C8),
    ("ROUTE_16", "EVENT_BEAT_ROUTE16_SNORLAX", 0x4C9),
    ("POWER_PLANT", "EVENT_BEAT_ZAPDOS", 0x469),
    ("VICTORY_ROAD_2F", "EVENT_BEAT_MOLTRES", 0x53E),
    ("CERULEAN_CAVE_B1F", "EVENT_BEAT_MEWTWO", 0x8C1),
    ("SEAFOAM_ISLANDS_B4F", "EVENT_BEAT_ARTICUNO", 0x9DA),
]
TRAINER_FLAG_EVENTS = ("EVENT_BEAT_ZAPDOS", "EVENT_BEAT_MOLTRES", "EVENT_BEAT_MEWTWO", "EVENT_BEAT_ARTICUNO")

GIFT_EVENTS = [
    ("SILPH_CO_11F", "EVENT_GOT_MASTER_BALL", 0x78D),
]

ROOM_BALLS = [
    {"name": "lance", "map": "LANCES_ROOM", "key": "INDIGO_PLATEAU_LOBBY", "hs": 0xE4, "native": 1, "x": 20, "y": 2, "item": "RARE_CANDY", "text": 2, "texttable": True},
    {"name": "cabin", "map": "SS_ANNE_B1F_ROOMS", "key": "SS_ANNE_B1F_ROOMS", "hs": 0xE5, "native": 11, "x": 22, "y": 11, "item": "PP_UP", "text": 9, "texttable": False},
]
NUM_HS = 0xE4
LANCE_NATIVE_TEXTS = 1
CABIN_PICKUP_TEXTS = (9, 10, 11)

EVENTS = [
    ("PEWTER_GYM", "EVENT_GOT_TM34", 0x076),
    ("CERULEAN_GYM", "EVENT_GOT_TM11", 0x0BE),
    ("VERMILION_GYM", "EVENT_GOT_TM24", 0x166),
    ("CELADON_GYM", "EVENT_GOT_TM21", 0x1A8),
    ("FUCHSIA_GYM", "EVENT_GOT_TM06", 0x258),
    ("SAFFRON_GYM", "EVENT_GOT_TM46", 0x360),
    ("CINNABAR_GYM", "EVENT_GOT_TM38", 0x298),
    ("VIRIDIAN_GYM", "EVENT_GOT_TM27", 0x050),
    ("VIRIDIAN_CITY", "EVENT_GOT_TM42", 0x029),
    ("CELADON_CITY", "EVENT_GOT_TM41", 0x180),
    ("CELADON_MART_3F", "EVENT_GOT_TM18", 0x18F),
    ("CELADON_MART_ROOF", "EVENT_GOT_TM13", 0x18C),
    ("CELADON_MART_ROOF", "EVENT_GOT_TM48", 0x18D),
    ("CELADON_MART_ROOF", "EVENT_GOT_TM49", 0x18E),
    ("COPYCATS_HOUSE_2F", "EVENT_GOT_TM31", 0x340),
    ("MR_PSYCHICS_HOUSE", "EVENT_GOT_TM29", 0x3B0),
    ("ROUTE_12_GATE_2F", "EVENT_GOT_TM39", 0x480),
    ("CINNABAR_LAB_METRONOME_ROOM", "EVENT_GOT_TM35", 0x2D7),
    ("SILPH_CO_2F", "EVENT_GOT_TM36", 0x6FF),
    ("ROUTE_22", "EVENT_ROUTE22_RIVAL_WANTS_BATTLE", 0x527),
    ("ROUTE_22", "EVENT_2ND_ROUTE22_RIVAL_BATTLE", 0x521),
]
HS_ROUTE_22_RIVAL_2 = 0x23
ROUTE_22 = 0x21

def toggle_list():
    out = [(MAPS[m], hs, "%s %s" % (m, lbl)) for m, hs, sid, lbl, it in BALLS]
    out += [(MAPS[m], hs, n) for m, hs, sid, n in PEOPLE + STANDING]
    out += [(MAPS[b["key"]], b["hs"], "%s room ball" % b["name"]) for b in ROOM_BALLS]
    return out

def merge(rows):
    acc = {}
    order = []
    for mid, bit in rows:
        k = (mid, bit >> 3)
        if k not in acc:
            acc[k] = 0xFF
            order.append(k)
        acc[k] &= ~(1 << (bit & 7)) & 0xFF
    return [(m, b, acc[(m, b)]) for m, b in order]

def toggle_rows():
    return merge([(m, hs) for m, hs, n in toggle_list()])

def all_events():
    return EVENTS + GIFT_EVENTS + STANDING_EVENTS

def event_rows():
    return merge([(MAPS[m], e) for m, n, e in all_events()])

def ball_record(b, picture, move1, move2):
    return [picture, b["y"] + 4, b["x"] + 4, move1, move2, 0x80 | b["text"], ITEMS[b["item"]]]

def ball_writes(b, picture="BALL_PICTURE", move1="BALL_MOVE1", move2="BALL_MOVE2"):
    s = b["native"] + 1
    return [
        ("wSpriteStateData1 + $%02x" % (s * 16), picture),
        ("wSpriteStateData2 + $%02x" % (s * 16 + 4), "%d" % (b["y"] + 4)),
        ("wSpriteStateData2 + $%02x" % (s * 16 + 5), "%d" % (b["x"] + 4)),
        ("wSpriteStateData2 + $%02x" % (s * 16 + 6), move1),
        ("wMapSpriteData + %d" % (2 * (s - 1)), move2),
        ("wMapSpriteData + %d" % (2 * (s - 1) + 1), "%d" % b["text"]),
        ("wMapSpriteExtraData + %d" % (2 * (s - 1)), "$%02x" % ITEMS[b["item"]]),
        ("wMapSpriteExtraData + %d" % (2 * (s - 1) + 1), "0"),
        ("wNumSprites", "%d" % s),
    ]

def table_lines():
    L = ["UnNerfRegenToggles:"]
    for m, by, mask in toggle_rows():
        L.append("\tdb $%02x, $%02x, $%02x" % (m, by, mask))
    L.append("\tdb $ff")
    L.append("UnNerfRegenEvents:")
    for m, by, mask in event_rows():
        if by < 0x100:
            L.append("\tdb $%02x, $%02x, $%02x" % (m, by, mask))
    L.append("\tdb $ff")
    L.append("UnNerfRegenEventsHigh:")
    for m, by, mask in event_rows():
        if by >= 0x100:
            L.append("\tdb $%02x, $%02x, $%02x" % (m, by - 0x100, mask))
    L.append("\tdb $ff")
    L.append("UnNerfBallList:")
    for b in ROOM_BALLS:
        L.append("\tdb $%02x, %d, $%02x" % (MAPS[b["map"]], b["native"] + 1, b["hs"]))
    L.append("\tdb $ff")
    L.append("UnNerfBallSprites:")
    for b in ROOM_BALLS:
        w = ball_writes(b)
        L.append("\tdb $%02x, %d, %d" % (MAPS[b["map"]], b["native"], len(w)))
        for a, v in w:
            L.append("\tdw %s" % a)
            L.append("\tdb %s" % v)
    L.append("\tdb $ff")
    L.append("UnNerfBallTexts:")
    for b in ROOM_BALLS:
        if b["texttable"]:
            L.append("\tdb $%02x, 2" % MAPS[b["map"]])
            L.append("\tdw wMapTextPtr")
            L.append("\tdb LOW(UnNerfLanceTextPointers)")
            L.append("\tdw wMapTextPtr + 1")
            L.append("\tdb HIGH(UnNerfLanceTextPointers)")
    L.append("\tdb $ff")
    return L

def write_tables(path):
    open(path, "w").write("\n".join(table_lines()) + "\n")

def summary():
    return {"toggle_rows": len(toggle_rows()), "toggles": len(toggle_list()), "event_rows": len(event_rows()), "events": len(all_events())}

def _parse_consts(path, kw=("const",)):
    v = 0
    out = {}
    for line in open(path):
        line = line.split(";")[0].strip()
        if not line:
            continue
        t = line.replace(",", " ").split()
        if t[0] == "const_def":
            v = int(t[1].replace("$", "0x"), 0) if len(t) > 1 else 0
        elif t[0] in kw:
            out[t[1]] = v
            v += 1
        elif t[0] == "const_skip":
            v += int(t[1].replace("$", "0x"), 0) if len(t) > 1 else 1
        elif t[0] == "const_next":
            v = int(t[1].replace("$", "0x"), 0)
    return out

def check_tree(tree):
    EV = _parse_consts(os.path.join(tree, "constants/event_constants.asm"))
    HS = _parse_consts(os.path.join(tree, "constants/hide_show_constants.asm"))
    MP = _parse_consts(os.path.join(tree, "constants/map_constants.asm"), ("mapconst",))
    IT = _parse_consts(os.path.join(tree, "constants/item_constants.asm"))
    for n, v in MAPS.items():
        assert MP[n] == v, n
    for n, v in ITEMS.items():
        assert IT[n] == v, n
    for m, n, e in all_events():
        assert EV[n] == e, n
    assert len(HS) == NUM_HS and max(HS.values()) == NUM_HS - 1
    assert HS["HS_ROUTE_22_RIVAL_2"] == HS_ROUTE_22_RIVAL_2
    for m, hs, sid, n in PEOPLE + STANDING:
        assert HS[n] == hs, n
    rows = []
    for line in open(os.path.join(tree, "data/maps/hide_show_data.asm")):
        mm = re.match(r"\s*db\s+(\w+),\s*\$([0-9A-Fa-f]+),\s*(\w+)", line)
        if mm and mm.group(1) != "$FF":
            rows.append((mm.group(1), int(mm.group(2), 16)))
    assert len(rows) == NUM_HS
    hdr = {}
    for f in os.listdir(os.path.join(tree, "data/maps/headers")):
        mm = re.search(r"map_header\s+(\w+),\s*(\w+)", open(os.path.join(tree, "data/maps/headers", f)).read())
        if mm:
            hdr[mm.group(2)] = mm.group(1)
    def objs(mapname):
        out = []
        for line in open(os.path.join(tree, "data/maps/objects", hdr[mapname] + ".asm")):
            mm = re.match(r"\s*object\s+(\w+),\s*(\d+),\s*(\d+),\s*(\w+),\s*(\w+),\s*(\d+)(?:,\s*(\w+))?(?:,\s*(\w+))?", line)
            if mm:
                out.append(mm.groups())
        return out
    tms = {}
    for line in open(os.path.join(tree, "constants/item_constants.asm")):
        mm = re.match(r"\s*add_tm\s+(\w+)", line)
        if mm:
            tms["TM_" + mm.group(1)] = 0xC9 + len(tms)
    for m, hs, sid, lbl, it in BALLS:
        assert rows[hs] == (m, sid), (m, hs, rows[hs])
        o = objs(m)[sid - 1]
        assert o[0] == "SPRITE_POKE_BALL" and o[6] is not None and o[7] is None, (m, o)
        assert (tms[o[6]] if o[6] in tms else IT[o[6]]) == it, (m, o)
    for m, hs, sid, n in PEOPLE + STANDING:
        assert rows[hs] == (m, sid), n
    for m, hs, sid, n in STANDING:
        o = objs(m)[sid - 1]
        assert o[0] in ("SPRITE_SNORLAX", "SPRITE_BIRD", "SPRITE_MONSTER"), (m, o)
    assert rows[HS_ROUTE_22_RIVAL_2] == ("ROUTE_22", 2)
    for b in ROOM_BALLS:
        o = objs(b["map"])
        assert len(o) == b["native"], b["map"]
        assert b["hs"] >= NUM_HS
    o = objs("SS_ANNE_B1F_ROOMS")
    for k in CABIN_PICKUP_TEXTS:
        assert o[k - 1][0] == "SPRITE_POKE_BALL" and o[k - 1][5] == str(k)
    tp = open(os.path.join(tree, "scripts/SSAnneB1FRooms.asm")).read()
    ents = re.findall(r"dw (\w+)", tp[tp.index("SSAnneB1FRooms_TextPointers:"):].split("\n\n")[0])
    assert all(ents[k - 1] == "PickUpItemText" for k in CABIN_PICKUP_TEXTS)
    lp = open(os.path.join(tree, "scripts/LancesRoom.asm")).read()
    ents = re.findall(r"dw (\w+)", lp[lp.index("LancesRoom_TextPointers:"):].split("\n\n")[0])
    assert ents == ["LanceText1"] and LANCE_NATIVE_TEXTS == 1
    return True

def _hdr(rom, banks, ptrs, mid):
    b = rom[banks + mid]
    ha = rom[ptrs + 2 * mid] | rom[ptrs + 2 * mid + 1] << 8
    h = b * 0x4000 + ha - 0x4000
    w = lambda i: rom[h + i] | rom[h + i + 1] << 8
    n = bin(rom[h + 9] & 0x0F).count("1")
    return b, h, w(5), b * 0x4000 + w(10 + 11 * n) - 0x4000

def rom_objects(rom, banks, ptrs, mid):
    b, h, tp, o = _hdr(rom, banks, ptrs, mid)
    p = o + 1
    p += 1 + 4 * rom[p]
    p += 1 + 3 * rom[p]
    n = rom[p]
    p += 1
    out = []
    for _ in range(n):
        t = rom[p + 5]
        k = 8 if t & 0x40 else 7 if t & 0x80 else 6
        out.append(bytes(rom[p:p + k]))
        p += k
    return out, b * 0x4000 + tp - 0x4000

def check_rom(rom, A):
    banks, ptrs = A["MapHeaderBanks"], A["MapHeaderPointers"]
    mo = A["missable_objects"]
    for m, hs, sid, lbl, it in BALLS:
        assert rom[mo + 3 * hs:mo + 3 * hs + 2] == bytes([MAPS[m], sid]), (m, lbl)
        objs, tp = rom_objects(rom, banks, ptrs, MAPS[m])
        o = objs[sid - 1]
        assert len(o) == 7 and o[0] == A["ball_picture"] and o[6] == it and o[5] & 0x3F == sid, (m, lbl, o.hex())
    for m, hs, sid, n in PEOPLE + STANDING:
        assert rom[mo + 3 * hs:mo + 3 * hs + 2] == bytes([MAPS[m], sid]), n
    assert rom[mo + 3 * HS_ROUTE_22_RIVAL_2:mo + 3 * HS_ROUTE_22_RIVAL_2 + 2] == bytes([ROUTE_22, 2])
    assert rom[mo + 3 * NUM_HS] == 0xFF and rom[mo + 3 * (NUM_HS - 1)] != 0xFF
    for b in ROOM_BALLS:
        objs, tp = rom_objects(rom, banks, ptrs, MAPS[b["map"]])
        assert len(objs) == b["native"], b["map"]
    objs, tp = rom_objects(rom, banks, ptrs, MAPS["SS_ANNE_B1F_ROOMS"])
    for k in CABIN_PICKUP_TEXTS:
        assert objs[k - 1][0] == A["ball_picture"] and objs[k - 1][5] == 0x80 | k
        assert (rom[tp + 2 * (k - 1)] | rom[tp + 2 * (k - 1) + 1] << 8) == A["PickUpItemText"]
    objs, tp = rom_objects(rom, banks, ptrs, MAPS["LANCES_ROOM"])
    assert objs[0][5] == 0x41 and (rom[tp] | rom[tp + 1] << 8) == A["lance_text1"]
    ef = A["wEventFlags"]
    for m, n, e in all_events():
        a = ef + (e >> 3)
        setp = bytes([0x21, a & 255, a >> 8, 0xCB, 0xC6 + 8 * (e & 7)])
        resp = bytes([0x21, a & 255, a >> 8, 0xCB, 0x86 + 8 * (e & 7)])
        if n in TRAINER_FLAG_EVENTS:
            hits = 0
            for k in range(0, 4):
                a2 = ef + (e >> 3) - k
                bit = e - ((e >> 3) - k) * 8
                hits += len(re.findall(re.escape(bytes([bit])) + b"[\\x00-\\xf0]" + re.escape(bytes([a2 & 255, a2 >> 8])), rom))
            assert hits >= 1, n
            continue
        assert rom.count(setp) + rom.count(resp) >= 1 or n.startswith("EVENT_ROUTE22") or n.startswith("EVENT_2ND"), n
    return True
