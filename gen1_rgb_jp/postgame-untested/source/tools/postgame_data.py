import os, re

MAPS = {
    "VIRIDIAN_CITY": (0x01, 20, 18),
    "PEWTER_CITY": (0x02, 20, 18),
    "CERULEAN_CITY": (0x03, 20, 18),
    "VERMILION_CITY": (0x05, 20, 18),
    "FUCHSIA_CITY": (0x07, 20, 18),
    "SAFFRON_CITY": (0x0A, 20, 18),
    "ROUTE_1": (0x0C, 10, 18),
    "ROUTE_2": (0x0D, 10, 36),
    "ROUTE_6": (0x11, 10, 18),
    "ROUTE_12": (0x17, 10, 54),
    "ROUTE_13": (0x18, 30, 9),
    "ROUTE_14": (0x19, 10, 27),
    "ROUTE_16": (0x1B, 20, 9),
    "ROUTE_18": (0x1D, 25, 9),
    "ROUTE_23": (0x22, 10, 72),
    "ROUTE_24": (0x23, 10, 18),
    "ROUTE_25": (0x24, 30, 9),
    "SS_ANNE_B1F": (0x62, 15, 4),
    "SS_ANNE_B1F_ROOMS": (0x68, 12, 8),
    "LANCES_ROOM": (0x71, 13, 13),
}

def _cells(xs, ys, old, new):
    return [((x, y), old, new) for y in ys for x in xs]

RECIPES = [
    ("R1-bay", "ROUTE_1", [((1, 6), 0x6E, 0x0F), ((0, 7), 0x0A, 0x13), ((0, 8), 0x0A, 0x13), ((1, 7), 0x4D, 0x0B), ((1, 8), 0x4D, 0x0B), ((1, 9), 0x4D, 0x13)]),
    ("R1-top-strips", "ROUTE_1", _cells([2, 3, 7, 8], [0], 0x52, 0x0A)),
    ("Lance-side-room", "LANCES_ROOM", _cells([10], [4, 5, 6], 0x03, 0x4B) + _cells([11], [4, 5, 6], 0x03, 0x4C) + [((10, 7), 0x01, 0x5B), ((11, 7), 0x01, 0x55)]),
    ("R25-lake", "ROUTE_25", [((22, 6), 0x52, 0x0A)]),
    ("R6-pond", "ROUTE_6", [((1, 14), 0x63, 0x51)]),
    ("Fuchsia-pond", "FUCHSIA_CITY", [((6, 8), 0x6D, 0x4C)]),
    ("R12-pond", "ROUTE_12", [((9, 2), 0x43, 0x19), ((9, 3), 0x6B, 0x19)]),
    ("R24-pond", "ROUTE_24", [((7, 11), 0x4D, 0x53), ((8, 17), 0x43, 0x6B), ((9, 17), 0x43, 0x6B)]),
    ("R16-pond", "ROUTE_16", [((7, 7), 0x51, 0x31), ((6, 8), 0x4E, 0x50), ((7, 8), 0x1D, 0x6B), ((8, 8), 0x1F, 0x6B), ((9, 8), 0x1F, 0x6B)]),
    ("R2-grass", "ROUTE_2", [((3, 7), 0x52, 0x0A), ((1, 9), 0x1A, 0x0A)]),
    ("R2-north", "ROUTE_2", [((1, 5), 0x6D, 0x40)]),
    ("R2-south", "ROUTE_2", [((3, 21), 0x52, 0x0A), ((0, 21), 0x52, 0x0A)]),
    ("SSAnne-cabin6", "SS_ANNE_B1F", [((13, 1), 0x05, 0x19)]),
    ("R13-channel", "ROUTE_13", _cells(range(2, 9), [8], 0x1F, 0x6B) + _cells(range(9, 17), [8], 0x43, 0x6B) + [((17, 8), 0x19, 0x15), ((12, 6), 0x77, 0x08)]),
    ("R14-east-water", "ROUTE_14", _cells([9], range(10, 25), None, 0x19) + [((9, 25), 0x43, 0x0F), ((8, 15), 0x4D, 0x0A)]),
    ("R18-field", "ROUTE_18", [((21, 6), 0x4D, 0x53)]),
    ("R23-a", "ROUTE_23", [((2, 4), 0x42, 0x2A)]),
    ("R23-b", "ROUTE_23", [((4, 7), 0x42, 0x2A)]),
    ("R23-c", "ROUTE_23", [((2, 8), 0x42, 0x2A)]),
    ("R23-d", "ROUTE_23", [((0, 68), 0x18, 0x41), ((0, 69), 0x2C, 0x41), ((0, 71), 0x01, 0x2C)]),
    ("R23-e", "ROUTE_23", [((8, 68), 0x1A, 0x41), ((8, 69), 0x28, 0x41)]),
    ("Saffron-top-left", "SAFFRON_CITY", [((1, 0), 0x52, 0x0A), ((5, 0), 0x4F, 0x0F)]),
    ("Saffron-top-right", "SAFFRON_CITY", [((19, 0), 0x39, 0x08), ((19, 1), 0x00, 0x4D)]),
    ("Viridian-SW", "VIRIDIAN_CITY", [((2, 15), 0x77, 0x31), ((5, 17), 0x0A, 0x0F), ((6, 17), 0x4D, 0x0F)]),
    ("Viridian-SE", "VIRIDIAN_CITY", [((15, 15), 0x77, 0x31), ((14, 17), 0x4E, 0x0F)]),
    ("Pewter-SE", "PEWTER_CITY", _cells(range(15, 19), [17], 0x0A, 0x77) + [((17, 14), 0x4D, 0x53)] + _cells([19], range(13, 17), 0x0A, 0x4D) + [((19, 17), 0x0A, 0x4F)]),
    ("Pewter-SW", "PEWTER_CITY", [((2, 16), 0x51, 0x0A), ((0, 17), 0x0A, 0x0F)] + _cells(range(1, 6), [17], 0x0A, 0x52)),
    ("Cerulean-SW", "CERULEAN_CITY", _cells([0], range(13, 17), 0x74, 0x4E) + [((0, 17), 0x74, 0x50)] + _cells(range(1, 5), [17], 0x74, 0x77) + [((2, 16), 0x50, 0x52)]),
    ("Vermilion-NE", "VERMILION_CITY", _cells(range(15, 19), [0], 0x31, 0x51) + [((19, 0), 0x31, 0x3A)] + _cells([19], range(1, 4), 0x31, 0x4D) + [((15, 1), 0x77, 0x08)]),
    ("Vermilion-NE-edges", "VERMILION_CITY", _cells(range(12, 15), [0], 0x31, 0x51) + _cells([19], range(4, 6), 0x31, 0x4D) + [((19, 6), 0x77, 0x4F)]),
]

KIND_GRASS, KIND_WATER, KIND_ANY = 1, 2, 3
LIST_SETS = 0x00
LIST_GLITCH = 0x80
GLITCH_RATE = 0x0F
AREAS = [
    ("ROUTE_1", 2, 3, 14, 17, KIND_GRASS, 0),
    ("ROUTE_2", 0, 7, 20, 21, KIND_GRASS, 25),
    ("ROUTE_25", 56, 59, 2, 13, KIND_WATER, 25),
    ("ROUTE_25", 36, 59, 14, 17, KIND_WATER, 25),
    ("ROUTE_24", 16, 19, 22, 34, KIND_WATER, 25),
    ("ROUTE_6", 0, 6, 32, 35, KIND_WATER, 25),
    ("ROUTE_12", 16, 18, 4, 7, KIND_WATER, 25),
    ("ROUTE_16", 14, 23, 16, 17, KIND_WATER, 25),
    ("FUCHSIA_CITY", 5, 11, 16, 18, KIND_WATER, 25),
    ("ROUTE_13", 4, 34, 14, 16, KIND_WATER, 25),
    ("ROUTE_14", 16, 18, 20, 49, KIND_WATER, 25),
    ("ROUTE_14", 20, 255, 0, 255, KIND_ANY | LIST_GLITCH, GLITCH_RATE),
    ("ROUTE_14", 0, 255, 54, 255, KIND_ANY | LIST_GLITCH, GLITCH_RATE),
]
SET_AREAS = [a for a in AREAS if not a[5] & LIST_GLITCH]
GLITCH_AREAS = [a for a in AREAS if a[5] & LIST_GLITCH]

CABIN_WARPS = {
    "SS_ANNE_B1F": (6, [(27, 3, 10, "SS_ANNE_B1F_ROOMS")]),
    "SS_ANNE_B1F_ROOMS": (10, [(22, 15, 6, "SS_ANNE_B1F"), (23, 15, 6, "SS_ANNE_B1F")]),
}

HIDDEN_MAX_ELIXER = {"old": ("UNUSED_MAP_6F", 0x6F, 14, 11), "new": ("LANCES_ROOM", 0x71, 22, 1), "item": 0x53}

OVERWORLD_MAP = 0xC6E8
CUT_SOURCE_BLOCKS = {0x32, 0x33, 0x34, 0x35, 0x60, 0x0B, 0x3C, 0x3F, 0x3D}
CUT_ALLOWED = {("ROUTE_1", 0x0B)}

def ow_offset(name, bx, by):
    mid, w, h = MAPS[name]
    assert 0 <= bx < w and 0 <= by < h, (name, bx, by)
    return (by + 3) * (w + 6) + bx + 3

def warp_landing(name, x, y):
    mid, w, h = MAPS[name]
    return OVERWORLD_MAP + 7 + w + (w + 6) * (y >> 1) + (x >> 1), y, x

def merged():
    per = {}
    order = []
    for rname, mname, rows in RECIPES:
        if mname not in per:
            per[mname] = {}
            order.append(mname)
        for (bx, by), old, new in rows:
            assert (bx, by) not in per[mname] or per[mname][(bx, by)][1] == new, (rname, bx, by)
            per[mname][(bx, by)] = (old, new, rname)
    return order, per

def check_old_blocks(blocks_of):
    order, per = merged()
    for m in order:
        data = blocks_of(m)
        mid, w, h = MAPS[m]
        assert len(data) >= w * h, m
        for (bx, by), (old, new, rn) in per[m].items():
            cur = data[by * w + bx]
            assert old is None or cur == old, (m, bx, by, hex(cur), hex(old))
            assert cur != new, (m, bx, by)
            assert new not in CUT_SOURCE_BLOCKS or (m, new) in CUT_ALLOWED, (m, bx, by, hex(new))
    return True

def block_table_lines():
    order, per = merged()
    L = ["UnNerfBlockEdits:"]
    n = 0
    for m in order:
        mid, w, h = MAPS[m]
        rows = sorted(per[m].items(), key=lambda kv: (kv[0][1], kv[0][0]))
        L.append("\tdb $%02x, %d" % (mid, len(rows)))
        for (bx, by), (old, new, rn) in rows:
            L.append("\tdw wOverworldMap + %d" % ow_offset(m, bx, by))
            L.append("\tdb $%02x" % new)
            n += 1
    L.append("\tdb $ff")
    return L, n, len(order)

def check_glitch_rows():
    for m, x0, x1, y0, y1, kind, rate in GLITCH_AREAS:
        mid, w, h = MAPS[m]
        assert m == "ROUTE_14" and kind == KIND_ANY | LIST_GLITCH and rate == GLITCH_RATE
        assert x0 >= 2 * w or y0 >= 2 * h
    i = AREAS.index(GLITCH_AREAS[0])
    assert all(a[5] & LIST_GLITCH for a in AREAS[i:])
    return True

def area_table_lines():
    assert check_glitch_rows()
    L = ["UnNerfAreaTable:"]
    for m, x0, x1, y0, y1, kind, rate in AREAS:
        L.append("\tdb $%02x, %d, %d, %d, %d, $%02x, %d" % (MAPS[m][0], x0, x1, y0, y1, kind, rate))
    L.append("\tdb $ff")
    return L

def ram_warp_lines():
    L = ["UnNerfRamWarps:"]
    for m in ("SS_ANNE_B1F", "SS_ANNE_B1F_ROOMS"):
        native, ws = CABIN_WARPS[m]
        L.append("\tdb $%02x, %d, %d" % (MAPS[m][0], native, len(ws)))
        for x, y, di, dm in ws:
            L.append("\tdb %d, %d, %d, $%02x" % (y, x, di, MAPS[dm][0]))
    L.append("\tdb $ff")
    L.append("UnNerfRamWarpLandings:")
    for m in ("SS_ANNE_B1F", "SS_ANNE_B1F_ROOMS"):
        native, ws = CABIN_WARPS[m]
        for k, (x, y, di, dm) in enumerate(ws):
            vp, yy, xx = warp_landing(m, x, y)
            L.append("\tdb $%02x, %d" % (MAPS[m][0], native + k))
            L.append("\tdw $%04x" % vp)
            L.append("\tdb %d, %d" % (yy, xx))
    L.append("\tdb $ff")
    return L

def write_inc(path, ram_warps):
    L, n, nm = block_table_lines()
    L += area_table_lines()
    if ram_warps:
        L += ram_warp_lines()
    open(path, "w").write("\n".join(L) + "\n")
    return n, nm

def blocks_from_tree(tree):
    files = {}
    pending = []
    for line in open(os.path.join(tree, "maps.asm")):
        for m in re.finditer(r"(\w+)_Blocks:", line):
            pending.append(m.group(1))
        m = re.search(r'INCBIN\s+"(maps/[^"]+)"', line)
        if m:
            for p in pending:
                files[p] = m.group(1)
            pending = []
    names = {"VIRIDIAN_CITY": "ViridianCity", "PEWTER_CITY": "PewterCity", "CERULEAN_CITY": "CeruleanCity", "VERMILION_CITY": "VermilionCity", "FUCHSIA_CITY": "FuchsiaCity", "SAFFRON_CITY": "SaffronCity", "ROUTE_1": "Route1", "ROUTE_2": "Route2", "ROUTE_6": "Route6", "ROUTE_12": "Route12", "ROUTE_13": "Route13", "ROUTE_14": "Route14", "ROUTE_16": "Route16", "ROUTE_18": "Route18", "ROUTE_23": "Route23", "ROUTE_24": "Route24", "ROUTE_25": "Route25", "SS_ANNE_B1F": "SSAnneB1F", "SS_ANNE_B1F_ROOMS": "SSAnneB1FRooms", "LANCES_ROOM": "LancesRoom"}
    return lambda m: open(os.path.join(tree, files[names[m]]), "rb").read()
