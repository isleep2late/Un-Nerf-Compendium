import json, os, re, sys

L3 = {0x01, 0x11, 0x21, 0x31, 0x08, 0xC2, 0xC3, 0xC4, 0xCA, 0xCC, 0xCD, 0xD2, 0xD4, 0xDA, 0xDC, 0xEA, 0xFA}
L2 = {0x06, 0x0E, 0x16, 0x1E, 0x26, 0x2E, 0x36, 0x3E, 0x18, 0x20, 0x28, 0x30, 0x38, 0xC6, 0xCE, 0xD6, 0xDE, 0xE6, 0xEE, 0xF6, 0xFE, 0xE0, 0xF0, 0xE8, 0xF8, 0xCB, 0x10}

SITES = [
    ("VermilionCityScript0", 40, 0), ("VermilionCityText3", 0x4B, 1), ("VermilionDock_Script", 30, 0),
    ("VermilionDock_EraseSSAnne", 0x14, 0x14), ("_AddPartyMon.copyMonTypesAndMoves", 0x40, 0),
    ("LoadEnemyMonData.copyStandardMoves", 0x30, 0), ("LoadEnemyMonData.storeDVs", 0x30, 0), ("LoadEnemyMonData", 0x18, 0),
    ("RedrawMapView", 0x14, 0), ("Bankswitch", 0x1B, 0), ("VermilionCity_Script", 0x1E, 0), ("TryPushingBoulder", 0x10, 0),
    ("Route12Script0", 0x30, 0), ("Route12Script3", 0x18, 0), ("_AddPartyMon", 0x0C, 0), ("SendNewMonToBox", 0x30, 0),
    ("LoadMapHeader.loadSignData", 0x2E, 0), ("LoadMapHeader.loadWarpData", 0x16, 0), ("EnterMap", 0x30, 0),
    ("OverworldLoop", 0x30, 0), ("WarpFound2", 0x10, 0), ("WarpFound1", 0x16, 0), ("ArePlayerCoordsInArray", 0x10, 0),
    ("GetQuantityOfItemInBag", 0x0C, 0), ("ReadTrainer", 0x20, 0),
]
SYMS = ["Predef", "PrintText", "TextScriptEnd", "wVermilionCityCurScript", "EnableAutoTextBoxDrawing", "wEventFlags", "wOverworldMap", "wLearningMovesFromDayCare", "wEnemyMonMoves", "wEnemyMonDVs", "wIsInBattle", "wCurEnemyLVL", "wEnemyMonSpecies2", "wCurrentMapScriptFlags", "wd728", "wCurOpponent", "wBattleResult", "wPartyCount", "wNumInBox", "wcf91", "wNumSigns", "wSignCoords", "wSignTextIDs", "wNumberOfWarps", "wJoyIgnore", "wd72e", "wd732", "wd72c", "wWalkCounter", "wd72d", "wd730", "wCurMap", "wDestinationWarpID", "wYCoord", "wXCoord", "wNumBagItems", "wTrainerNo", "wEnemyPartyCount", "wLinkState"]

def main(tree, out):
    rom = open(os.path.join(tree, "pocketred.gbc"), "rb").read()
    sym = {}
    for line in open(os.path.join(tree, "pocketred.sym")):
        m = re.match(r"([0-9a-f]{2}):([0-9a-f]{4}) (\S+)", line)
        if m:
            sym[m.group(3)] = (int(m.group(1), 16), int(m.group(2), 16))
    def off(name):
        b, a = sym[name]
        return a if a < 0x4000 else b * 0x4000 + a - 0x4000
    P = {"sites": {}, "sym": {}, "rel": {}}
    for name, n, skip in SITES:
        o = off(name) + skip
        end = o + n
        rx = b""
        ops = []
        pos = 0
        while o < end:
            op = rom[o]
            l = 3 if op in L3 else 2 if op in L2 else 1
            bs = rom[o:o + l]
            if l == 3:
                rx += re.escape(bs[:1]) + b"(..)"
                ops.append([pos + 1, bs[1] | bs[2] << 8])
            else:
                rx += re.escape(bs)
            pos += l
            o += l
        P["sites"]["%s|%d|%d" % (name, n, skip)] = {"regex": rx.hex(), "operands": ops}
    for s in SYMS:
        if s in sym:
            P["sym"][s] = sym[s][1]
    eo = off("VermilionCityScript0")
    P["rel"]["city_jr"] = rom.index(bytes([0xCB, 0x57, 0x20]), eo) - eo + 2
    eo = off("VermilionCityText3")
    assert rom[eo + 6] == 0x20
    P["rel"]["sailor_ticket"] = off("VermilionCityText3.playerHasTicket") - eo
    P["rel"]["sailor_end"] = off("VermilionCityText3.end") - eo
    eo = off("VermilionDock_AnimSmokePuffDriftRight")
    assert rom[eo - 5:eo] == bytes([0x21, 0xAE, 0xD3, 0x35, 0xC9])
    eo = off("_AddPartyMon.copyMonTypesAndMoves")
    P["rel"]["add_site"] = rom.index(bytes([0xCD, 0x9C, 0x3E]), eo) - eo - 2
    eo = off("LoadEnemyMonData.copyStandardMoves")
    P["rel"]["bat_site"] = rom.index(bytes([0xCD, 0x9C, 0x3E]), eo) - eo - 2
    json.dump(P, open(out, "w"), indent=1)
    print(len(P["sites"]), "sites", len(P["sym"]), "symbols")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "patterns.json"))
