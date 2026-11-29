import hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(HERE, "patterns.json")))

FREE = [
    ("home", 0x00, None),
    ("dock", 0x07, rb"\x55\x56\x7f\x56\x7f\x56\x57\x56\x7f\x56\x57"),
    ("truck", 0x12, rb"\x07\x07\x07\x07\x0c\x07\x07"),
    ("ship", 0x1D, rb"\x23\x23\x0c?\x18\xea"),
    ("catch", 0x09, rb"\x5a\xca\x4f\xca\xd8\xb7\xdf\xc3\xb2\xd9\xe7\x58"),
    ("hint", 0x17, rb"\xcd..\x3e\xa5\xcd..\xcd..\xc3..\x00"),
    ("texts", 0x11, rb"\x03\x28\x03\x1d.\x7d\xff"),
]
HOME_FREE = (0x0061, 0x0100)

def find(rom, name, n, skip=0):
    e = P["sites"]["%s|%d|%d" % (name, n, skip)]
    rx = re.compile(bytes.fromhex(e["regex"]), re.S)
    res = []
    for m in rx.finditer(rom):
        mp = {}
        for (pos, en), g in zip(e["operands"], m.groups()):
            mp[en] = g[0] | g[1] << 8
        res.append((m.start(), mp))
    return res

def one(rom, name, n, skip=0):
    r = find(rom, name, n, skip=skip)
    assert len(r) == 1, (name, len(r))
    return r[0]

def en(name):
    return P["sym"][name]

def free_space(rom):
    out = {}
    for name, bank, rx in FREE:
        if rx is None:
            assert rom[0x60] == 0xD9 and rom[0x100:0x104] == bytes([0x00, 0xC3, 0x50, 0x01])
            out[name] = {"bank": 0, "offset": HOME_FREE[0], "address": HOME_FREE[0], "size": HOME_FREE[1] - HOME_FREE[0]}
            continue
        s = bank * 0x4000
        ms = list(re.finditer(rx, rom[s:s + 0x4000], re.S))
        assert ms, name
        e = ms[-1].end()
        assert e >= 0x3F00, (name, hex(e))
        out[name] = {"bank": bank, "offset": s + e, "address": 0x4000 + e, "size": 0x4000 - e}
    return out

def discover(path):
    rom = open(path, "rb").read()
    assert len(rom) == 0x80000 and rom[0x147] == 0x03 and rom[0x148] == 0x04
    A = {}
    o, m = one(rom, "VermilionCityScript0", 40)
    rel = P["rel"]["city_jr"]
    assert rom[o + rel] == 0x20 and rom[o + rel - 2:o + rel] == bytes([0xCB, 0x57])
    A["city_jr"] = o + rel
    A["Predef"] = m[en("Predef")]
    o, m = one(rom, "VermilionCityText3", 0x4B, skip=1)
    A["sailor_text"] = o - 1
    assert rom[o - 1] == 0x08
    A["PrintText"] = m[en("PrintText")]
    A["TextScriptEnd"] = m[en("TextScriptEnd")]
    A["wVermilionCityCurScript"] = m[en("wVermilionCityCurScript")]
    A["sailor_jr"] = A["sailor_text"] + 6
    assert rom[A["sailor_jr"]] == 0x20
    A["sailor_ticket"] = A["sailor_text"] + P["rel"]["sailor_ticket"]
    A["sailor_end"] = A["sailor_text"] + P["rel"]["sailor_end"]
    p = A["sailor_ticket"]
    assert rom[p] == 0x21 and rom[p + 11] == 0x18 and rom[p + 13] == 0x21 and rom[p + 16] == 0xCD and A["sailor_end"] == p + 19
    A["FlashedText"] = rom[p + 1] | rom[p + 2] << 8
    A["NotHereText"] = rom[p + 14] | rom[p + 15] << 8
    o, m = one(rom, "VermilionDock_Script", 30)
    A["dock_script"] = o
    A["EnableAutoTextBoxDrawing"] = m[en("EnableAutoTextBoxDrawing")]
    ev = m[0xD803]
    A["wEventFlags"] = ev - (0xD803 - en("wEventFlags"))
    A["ev_byte"] = ev
    sa = 0x4000 + o % 0x4000
    hdr = rom.rfind(bytes([sa & 255, sa >> 8]), o - 0x20, o)
    assert hdr == o - 5
    A["dock_header"] = o - 12
    A["dock_width"] = rom[o - 10]
    tp = rom[o - 7] | rom[o - 6] << 8
    A["dock_textptrs"] = o - o % 0x4000 + tp - 0x4000
    ob = rom[o - 2] | rom[o - 1] << 8
    A["dock_object"] = o - o % 0x4000 + ob - 0x4000
    t1 = rom[A["dock_textptrs"]] | rom[A["dock_textptrs"] + 1] << 8
    A["dock_text1"] = o - o % 0x4000 + t1 - 0x4000
    o2, m = one(rom, "VermilionDock_EraseSSAnne", 0x14, skip=0x14)
    A["ow_5_2"] = m[0xC754]
    A["wOverworldMap"] = m[0xC754] - (0xC754 - en("wOverworldMap"))
    jo = rom.index(bytes([0x35, 0xC9, 0xC5, 0xD5, 0x21, 0x11, 0xC3]), A["dock_script"])
    assert rom[jo - 3] == 0x21
    A["wNumberOfWarps"] = rom[jo - 2] | rom[jo - 1] << 8
    o, m = one(rom, "_AddPartyMon.copyMonTypesAndMoves", 0x40)
    rel = P["rel"]["add_site"]
    A["add_site"] = o + rel
    assert rom[o + rel] == 0x3E and rom[o + rel + 2] == 0xCD and rom[o + rel + 5] == 0xD1
    A["predef_id"] = rom[o + rel + 1]
    A["wLearningMovesFromDayCare"] = m[en("wLearningMovesFromDayCare")]
    o, m = one(rom, "LoadEnemyMonData.copyStandardMoves", 0x30)
    rel = P["rel"]["bat_site"]
    A["bat_site"] = o + rel
    assert rom[o + rel] == 0x3E and rom[o + rel + 1] == A["predef_id"] and rom[o + rel + 2] == 0xCD
    assert (rom[A["add_site"] + 3] | rom[A["add_site"] + 4] << 8) == A["Predef"]
    assert (rom[A["bat_site"] + 3] | rom[A["bat_site"] + 4] << 8) == A["Predef"]
    A["wEnemyMonMoves"] = m[en("wEnemyMonMoves")]
    o, m = one(rom, "LoadEnemyMonData.storeDVs", 0x30)
    A["wEnemyMonDVs"] = m[en("wEnemyMonDVs")]
    A["wIsInBattle"] = m[en("wIsInBattle")]
    A["wCurEnemyLVL"] = m[en("wCurEnemyLVL")]
    o, m = one(rom, "LoadEnemyMonData", 0x18)
    A["wEnemyMonSpecies2"] = m[en("wEnemyMonSpecies2")]
    o, m = one(rom, "RedrawMapView", 0x14)
    A["RedrawMapView"] = 0x4000 + o % 0x4000
    A["RedrawMapView_bank"] = o // 0x4000
    assert m[en("wIsInBattle")] == A["wIsInBattle"]
    o, m = one(rom, "Bankswitch", 0x1B)
    A["Bankswitch"] = o
    o, m = one(rom, "VermilionCity_Script", 0x1E)
    A["wCurrentMapScriptFlags"] = m[en("wCurrentMapScriptFlags")]
    assert m[en("wVermilionCityCurScript")] == A["wVermilionCityCurScript"]
    o, m = one(rom, "TryPushingBoulder", 0x10)
    A["wd728"] = m[en("wd728")]
    o, m = one(rom, "Route12Script0", 0x30)
    A["wCurOpponent"] = m[en("wCurOpponent")]
    assert m[en("wCurEnemyLVL")] == A["wCurEnemyLVL"]
    o, m = one(rom, "Route12Script3", 0x18)
    A["wBattleResult"] = m[en("wBattleResult")]
    o, m = one(rom, "_AddPartyMon", 0x0C)
    A["wPartyCount"] = m[en("wPartyCount")]
    o, m = one(rom, "SendNewMonToBox", 0x30)
    A["wNumInBox"] = m[en("wNumInBox")]
    A["wcf91"] = m[en("wcf91")]
    o, m = one(rom, "LoadMapHeader.loadSignData", 0x2E)
    A["wNumSigns"] = m[en("wNumSigns")]
    A["wSignCoords"] = m[en("wSignCoords")]
    A["wSignTextIDs"] = m[en("wSignTextIDs")]
    assert A["wSignCoords"] == A["wNumSigns"] + 1 and A["wSignTextIDs"] == A["wSignCoords"] + 32
    o, m = one(rom, "LoadMapHeader.loadWarpData", 0x16)
    assert m[en("wNumberOfWarps")] == A["wNumberOfWarps"], (m, A["wNumberOfWarps"])
    pk = bytes([25, 35, 55, 30, 90, 50, 23, 23, 190, 82])
    assert rom.count(pk) == 1
    A["pikachu_tmhm"] = rom.index(pk) + 20
    rc = bytes([26, 60, 90, 55, 100, 90, 23, 23, 75, 122])
    assert rom.count(rc) == 1
    A["raichu_tmhm"] = rom.index(rc) + 20
    H = {}
    for name, n, syms in (("EnterMap", 0x30, ["wJoyIgnore", "wd72e", "wd732", "wd72c"]), ("OverworldLoop", 0x30, ["wWalkCounter", "wd72d", "wCurOpponent", "wd730"]), ("WarpFound2", 0x10, ["wNumberOfWarps", "wCurMap"]), ("WarpFound1", 0x16, ["wDestinationWarpID"]), ("ArePlayerCoordsInArray", 0x10, ["wYCoord", "wXCoord"]), ("GetQuantityOfItemInBag", 0x0C, ["wNumBagItems"]), ("_AddPartyMon", 0x0C, ["wPartyCount"]), ("TryPushingBoulder", 0x10, ["wd728"]), ("ReadTrainer", 0x20, ["wTrainerNo", "wEnemyPartyCount", "wLinkState"])):
        o, m = one(rom, name, n)
        H[name] = o
        for s in syms:
            H[s] = m.get(en(s))
    A["h"] = H
    A["free"] = free_space(rom)
    A["rom_sha1"] = hashlib.sha1(rom).hexdigest()
    return A

if __name__ == "__main__":
    A = discover(sys.argv[1])
    if len(sys.argv) > 2:
        json.dump(A, open(sys.argv[2], "w"), indent=1)
    for k, v in A.items():
        if isinstance(v, int):
            print("%-28s %6x" % (k, v))
    for k, v in A["free"].items():
        print("free %-6s bank %02x address %04x offset %05x size %d" % (k, v["bank"], v["address"], v["offset"], v["size"]))
