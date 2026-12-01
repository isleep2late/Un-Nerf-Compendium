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
    ("oakmain", 0x18, rb"\xfa\x09\xc1\xfe\x04\xc0\xcd..\x3e\x01\xea\x07\xcf\x3e\x1f\xc3..\xf9"),
    ("oakstart", 0x19, rb"\x2c\x2c\x09\x0a\x2c\x2c\x19\x1a"),
    ("oakwin", 0x16, rb"\xe1\x28\xf3\x06\x05\x21..\xc3..\x3c\x3d\x3e\x00"),
]
HOME2_FREE = (0x3FEA, 0x4000)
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
        if name == "oakmain":
            assert rom[0x3FD6 - 20:0x3FD6] == rom[0x3FEA - 20:0x3FEA] or rom[0x3FEA - 20:0x3FEA] == rom[0x3FFE - 20:0x3FFE]
            out["home2"] = {"bank": 0, "offset": HOME2_FREE[0], "address": HOME2_FREE[0], "size": HOME2_FREE[1] - HOME2_FREE[0]}
        ms = list(re.finditer(rx, rom[s:s + 0x4000], re.S))
        assert ms, name
        e = ms[-1].end()
        assert e >= 0x3F00, (name, hex(e))
        out[name] = {"bank": bank, "offset": s + e, "address": 0x4000 + e, "size": 0x4000 - e}
    return out

def rxb(pat):
    return re.compile(b"".join(b"(..)" if t == "W" else b"(.)" if t == "B" else b"." if t == "?" else re.escape(bytes([int(t, 16)])) for t in pat.split()), re.S)

def one_rx(rom, pat, lo=0, hi=None):
    ms = list(rxb(pat).finditer(rom, lo, hi if hi is not None else len(rom)))
    assert len(ms) == 1, (pat, len(ms))
    m = ms[0]
    g = [x[0] | x[1] << 8 if len(x) == 2 else x[0] for x in m.groups()]
    return m.start(), g

def discover_oak(rom, A):
    o, g = one_rx(rom, "06 13 cd W fa W fe 02 38 ? 21 W cd W 3e 01 ea W 3e B cd W c3 W", 0x1C000, 0x20000)
    assert g[3] == A["PrintText"] and g[6] == A["Predef"]
    A["oak_stub"] = o + 23
    A["wNumSetBits"] = g[1]
    A["wDoNotWaitForButtonPressAfterDisplayingText"] = g[4]
    A["predef_dex_rating"] = g[5]
    end = 0x1C000 + g[7] - 0x4000
    assert rom[end] == 0xC3 and (rom[end + 1] | rom[end + 2] << 8) == A["TextScriptEnd"]
    assert rom[A["oak_stub"]:A["oak_stub"] + 8] == bytes([0x3E, g[5], 0xCD, A["Predef"] & 255, A["Predef"] >> 8, 0xC3, g[7] & 255, g[7] >> 8])
    o, g = one_rx(rom, "fa W fe 28 ca W 21 W 06 B cd W 7a a7 28 ?", 0, 0x4000)
    assert g[0] == A["h"]["wCurMap"] and g[4] == A["Bankswitch"]
    A["lab_faint_site"] = o + 5
    A["lab_no_faint"] = g[1]
    A["lab_faint_check"] = o + 8
    assert g[1] == o + 20 and rom[g[1]:g[1] + 3] == bytes([0x0E, 0x0A, 0xCD])
    o, g = one_rx(rom, "af e0 ba cd W fa W a7 20")
    A["wNumHoFTeams"] = g[1]
    o, g = one_rx(rom, "3e 01 ea W cd W fa W a7 20 ? fa W ea W", 0x1C000, 0x20000)
    assert g[0] == A["wDoNotWaitForButtonPressAfterDisplayingText"] and g[3] == A["wcf91"]
    A["YesNoChoice"] = g[1]
    A["wCurrentMenuItem"] = g[2]
    A["wPlayerStarter"] = g[4]
    o, g = one_rx(rom, "21 W 11 W cd W 3e e1 ea W fa W fe b1 20 04 3e 07 18 0a fe 99 20 04 3e 08 18 02 3e 09 ea W")
    assert g[3] == A["wCurOpponent"] and g[5] == A["h"]["wTrainerNo"]
    A["SaveEndBattleTextPointers"] = g[2]
    A["wRivalStarter"] = g[4]
    A["wTrainerNo"] = g[5]
    o, g = one_rx(rom, "fa W d6 c9 87 21 W 4f 06 00 09", 0x38000, 0x3C000)
    assert g[0] == A["wCurOpponent"]
    tbl = 0x38000 + g[1] - 0x4000
    oak = 0x38000 + (rom[tbl + 2 * 25] | rom[tbl + 2 * 25 + 1] << 8) - 0x4000
    parties = bytes([0xFF, 66, 0x3C, 67, 0x0A, 68, 0x14, 69, 0x1C, 70, 0x16, 0, 0xFF, 66, 0x3C, 67, 0x0A, 68, 0x14, 69, 0x9A, 70, 0x16, 0, 0xFF, 66, 0x3C, 67, 0x0A, 68, 0x14, 69, 0xB4, 70, 0x16, 0])
    assert rom[oak:oak + len(parties)] == parties and rom.count(parties) == 1
    A["oak_parties"] = oak

def discover_test_ram(rom, A):
    o, g = one_rx(rom, "fa W cb 77 20 ? 21 W 06 13 cd W fa W", 0x1C000, 0x20000)
    assert g[0] == A["wEventFlags"] and g[3] == A["wNumSetBits"]
    A["wPokedexOwned"] = g[1]
    o, g = one_rx(rom, "21 W 06 13 cd W fa W e0 ? 21 W 06 13")
    assert g[3] == A["wPokedexOwned"]
    A["wPokedexSeen"] = g[0]
    ms = set(m.group(1) for m in re.finditer(rb"\x21(..)\xfa..\x4f\x06[\x00\x01]\xcd", rom, re.S))
    assert len(ms) == 1
    m = ms.pop()
    A["wMissableObjectFlags"] = m[0] | m[1] << 8
    o, g = one_rx(rom, "fa W e0 9f fa W e0 a0 fa W e0 a1")
    assert g[1] == g[0] + 1 and g[2] == g[0] + 2
    A["wPlayerMoney"] = g[0]
    o, g = one_rx(rom, "af ea W 3e 00 ea W 06 ? 21 ? ? cd")
    A["wHallOfFameCurScript"] = g[0]
    A["wLastBlackoutMap"] = g[1]
    o, g = one_rx(rom, "21 W fa W c3 W", 0x1C000 + 0x0500, 0x1C000 + 0x0600)
    A["wOaksLabCurScript"] = g[1]

ROUTE1_BLOCKS_SHA1 = "cfec3fb2f7ff8a7bd0effea99c9928576a705631"
RATING_140_149 = bytes.fromhex("00dcbce07fd3b37fb2b3bac4ca7fc5b2e74fb7d0267f54cab6be7f2ce0e757")

def discover_b4(rom, A):
    H = A["h"]
    o, g = one_rx(rom, "ea W ea W fa W a7 28 1d fa W 47 fa W b8 38 0f 18 11", 0x10000, 0x14000)
    assert g[0] == A["wcf91"] and g[1] == A["wEnemyMonSpecies2"] and g[4] == A["wCurEnemyLVL"]
    site = o + 6
    A["repel_site"] = site
    A["wRepelRemainingSteps"] = g[2]
    A["wPartyMon1Level"] = g[3]
    assert A["wPartyMon1Level"] == H["wPartyCount"] + 8 + 33
    A["wild_cant"] = 0x4000 + (site + 0x1F) % 0x4000
    A["wild_will"] = 0x4000 + (site + 0x23) % 0x4000
    assert rom[site + 0x1F:site + 0x23] == bytes([0x3E, 0x01, 0xA7, 0xC9]) and rom[site + 0x23:site + 0x25] == bytes([0xAF, 0xC9])
    o, g = one_rx(rom, "f0 98 12 af 06 0a 13 12 05 20 fb 13 13 e1", 0xC000, 0x10000)
    A["party_statexp_site"] = o + 3
    o, g = one_rx(rom, "f0 98 12 13 af 06 0a 12 13 05 20 fb 21 W", 0xC000, 0x10000)
    assert g[0] == A["wEnemyMonDVs"]
    A["box_statexp_site"] = o + 4
    o, g = one_rx(rom, "21 W fa W 57 01 14 05 7a 22 0b 79 b0 20 f9", 0, 0x4000)
    assert g[0] == A["wOverworldMap"]
    A["LoadTileBlockMap"] = o
    call = bytes([0xCD, o & 255, o >> 8])
    sites = [m.start() for m in re.finditer(re.escape(call), rom[:0x4000])]
    assert len(sites) == 2, sites
    bs = bytes([0xCD, A["Bankswitch"] & 255, A["Bankswitch"] >> 8])
    for s0 in sites:
        assert rom[s0 - 3:s0] == bs
    A["ltbm_calls"] = sites
    o, g = one_rx(rom, "e5 d5 c5 06 B 21 W cd W f0 d3 c1 d1 e1 c9", 0, 0x4000)
    assert g[2] == A["Bankswitch"]
    A["Random"] = o
    o, g = one_rx(rom, "fa W cb 5f 21 W 2a 46 20 12 fa W fe 02 3e B 06 B 28 07 cd W 47 cd W 21 W 22 70 11 W fa W 12 13 06 00 21 W e5 cd W e1", 0x3C000, 0x40000)
    assert g[2] == A["wIsInBattle"] and g[7] == A["wEnemyMonDVs"] and g[9] == A["wCurEnemyLVL"]
    A["wEnemyBattleStatus3"] = g[0]
    A["wTransformedEnemyMonOriginalDVs"] = g[1]
    A["wEnemyMonLevel"] = g[8]
    A["wEnemyMonHP"] = g[10]
    A["CalcStats"] = g[11]
    assert A["wEnemyMonLevel"] == A["wEnemyMonDVs"] + 2 and A["wEnemyMonMoves"] == A["wEnemyMonDVs"] - 4
    A["wEnemyMonMaxHP"] = A["wEnemyMonLevel"] + 1
    o, g = one_rx(rom, "ea W 3e d2 e0 8c cd W cd W", 0x10000, 0x14000)
    assert g[0] == A["wRepelRemainingSteps"] and g[1] == A["EnableAutoTextBoxDrawing"]
    A["DisplayTextID"] = g[2]
    o, g = one_rx(rom, "21 W 2a 66 6f 16 00 f0 8c", A["DisplayTextID"], A["DisplayTextID"] + 0x40)
    A["wCurMapTextPtr"] = g[0]
    o, g = one_rx(rom, "08 fa W ea W cd W 21 W cd W c3 W", 0x74000, 0x78000)
    assert g[0] == A["wPlayerStarter"] and g[4] == A["PrintText"] and g[5] == A["TextScriptEnd"]
    A["champion_oak_text"] = 0x4000 + o % 0x4000
    A["champion_oak_text_bank"] = o // 0x4000
    o, g = one_rx(rom, "0a W 14 W 1e W 28 W 32 W 3c W 46 W 50 W 5a W 64 W 6e W 78 W 82 W 8c W 96 W 98 W", 0x44000, 0x48000)
    t = 0x44000 + g[14] - 0x4000
    assert rom[t:t + len(RATING_140_149)] == RATING_140_149
    A["rating_140_149"] = g[14]
    A["rating_bank"] = 0x11
    o, g = one_rx(rom, "21 W fa W c3 W", 0x1C000 + 0x0500, 0x1C000 + 0x0600)
    assert g[1] == A["wOaksLabCurScript"]
    noop = 0x1C000 + g[0] - 0x4000 + 2 * 0x12
    tgt = rom[noop] | rom[noop + 1] << 8
    assert rom[0x1C000 + tgt - 0x4000] == 0xC9
    A["oaks_lab_noop_entry"] = noop
    A["oaks_lab_noop"] = tgt
    o, g = one_rx(rom, "fa W d6 c8 da W ea W", 0x3C000, 0x40000)
    assert g[0] == A["wEnemyMonSpecies2"]
    A["wTrainerClass"] = g[2]
    A["wCurMap"] = H["wCurMap"]
    A["wXCoord"] = H["wXCoord"]
    hits = [m.start() for m in re.finditer(re.escape(bytes.fromhex("0a4d52524f315052524e0a4d0a0a0a310a0a744e")), rom)]
    hits = [h for h in hits if hashlib.sha1(rom[h:h + 180]).hexdigest() == ROUTE1_BLOCKS_SHA1]
    assert len(hits) == 1
    A["route1_blocks"] = hits[0]
    o, g = one_rx(rom, "fa W 47 f0 d3 b8 30 ? f0 d4", 0x10000, 0x14000)
    A["wGrassRate"] = g[0]
    o, g = one_rx(rom, "21 W 11 W 06 05 2a 12 13 05 20 fa 21 W 2a 12 13 7e 12 fa", 0x3C000, 0x40000)
    A["wMonHBaseStats"] = g[0]
    A["wEnemyMonBaseStats"] = g[1]
    o, g = one_rx(rom, "21 W 11 W 01 0b 00 cd W 3e 07 06 08 21 W 22 05 20 fc c9", 0x3C000, 0x40000)
    assert g[0] == A["wEnemyMonLevel"]
    A["wEnemyMonStatMods"] = g[3]
    o, g = one_rx(rom, "01 00 28 00 ff 23 02")
    A["moves_table"] = o
    A["wChampionsRoomCurScript"] = A["wHallOfFameCurScript"] + 1
    c = A["wChampionsRoomCurScript"]
    o, g = one_rx(rom, "cd W 21 W fa %02x %02x c3 W" % (c & 255, c >> 8), 0x74000, 0x78000)
    assert g[0] == A["EnableAutoTextBoxDrawing"] and A["champion_oak_text"] > 0x4000 + o % 0x4000

HIDDEN_MAPS_HEAD = bytes.fromhex("262728292a2b2d34363a8a40414300")[:9]

def map_tables(rom):
    ms = list(rxb("e5 c5 4f 06 00 3e B cd ? ? 21 W 09 7e").finditer(rom, 0, 0x4000))
    assert len(ms) == 1
    b = ms[0].group(1)[0]
    a = ms[0].group(2)[0] | ms[0].group(2)[1] << 8
    banks = b * 0x4000 + a - 0x4000
    return banks

def map_info(rom, banks, ptrs, mid):
    b = rom[banks + mid]
    ha = rom[ptrs + 2 * mid] | rom[ptrs + 2 * mid + 1] << 8
    h = b * 0x4000 + ha - 0x4000
    w = lambda i: rom[h + i] | rom[h + i + 1] << 8
    return {"bank": b, "header": h, "height": rom[h + 1], "width": rom[h + 2], "blocks": b * 0x4000 + w(3) - 0x4000}

def discover_b5(rom, A):
    H = A["h"]
    o, g = one_rx(rom, "21 5c c4 4e fa W b9 fa W 28 19 3e 14 b9 fa W 28 11 fa W fe 25 38 ? fa W fe 03 28 ? fa W 47 f0 d3", 0x10000, 0x14000)
    assert g[1] == A["wGrassRate"] and g[3] == H["wCurMap"] and g[5] == A["wGrassRate"]
    A["rate_site"] = o
    A["wGrassTile"] = g[0]
    A["wWaterRate"] = g[2]
    A["wCurMapTileset"] = g[4]
    A["rate_tile"] = 0xC45C
    A["rate_indoor"] = 0x4000 + (o + 21) % 0x4000
    A["rate_can"] = 0x4000 + (o + 38) % 0x4000
    o, g = one_rx(rom, "fa W fe ff 28 ? cd W fa W e6 01 ea W fa W e6 01 ea W", 0xC000, 0x10000)
    assert g[0] == H["wDestinationWarpID"] and g[2] == H["wYCoord"] and g[4] == H["wXCoord"]
    A["ldwp_call"] = o + 7
    assert rom[o + 7] == 0xCD
    A["LoadDestinationWarpPosition"] = g[1]
    l = g[1]
    assert rom[l:l + 12] == bytes.fromhex("47f0b8f5fa0dcfe0b8ea0020")
    assert rom[l + 22] == 0x11
    A["wCurrentTileBlockMapViewPointer"] = rom[l + 23] | rom[l + 24] << 8
    assert A["wCurrentTileBlockMapViewPointer"] == H["wYCoord"] - 2
    A["wWarpEntries"] = A["wNumberOfWarps"] + 1
    A["wYCoord"] = H["wYCoord"]
    ev = A["ev_byte"]
    sites = [m.start() for m in re.finditer(re.escape(bytes([0xFA, ev & 255, ev >> 8, 0xCB, 0x57])), rom)]
    assert len(sites) == 3, sites
    assert A["city_jr"] - 5 in sites and A["sailor_text"] + 1 in sites
    gam = [s for s in sites if s not in (A["city_jr"] - 5, A["sailor_text"] + 1)][0]
    assert rom[gam - 1] == 0x08 and rom[gam + 5] == 0x20 and rom[gam + 7] == 0x21 and gam // 0x4000 == A["city_jr"] // 0x4000
    A["ssanne_checks"] = sorted(sites)
    A["gambler_check"] = gam
    hm = rom.find(bytes.fromhex("262728292a2b2d3436383a4041438d595c81"))
    assert hm > 0 and rom.count(bytes.fromhex("262728292a2b2d3436383a4041438d595c81")) == 1
    end = rom.index(b"\xff", hm)
    lst = rom[hm:end]
    assert lst.count(0x6F) == 1 and 0x71 not in lst
    A["hidden_maps"] = hm
    A["hidden_map_6f"] = hm + lst.index(0x6F)
    ms = [m.start() for m in re.finditer(rb"\xff\x0b\x0e\x53\x1d..\xff", rom, re.S)]
    assert len(ms) == 1
    A["hidden_obj_6f"] = ms[0] + 1
    ms = [m.start() for m in re.finditer(rb"\x6f\x0b\x0e", rom)]
    assert len(ms) == 1
    A["hidden_coord_6f"] = ms[0]
    banks = map_tables(rom)
    r1 = bytes.fromhex("0a4d52524f315052524e0a4d0a0a0a310a0a744e")
    ro = A["route1_blocks"]
    ra = 0x4000 + ro % 0x4000
    hs = [m.start() for m in re.finditer(re.escape(bytes([0, 18, 10, ra & 255, ra >> 8])), rom)]
    assert len(hs) == 1
    ha = 0x4000 + hs[0] % 0x4000
    ptrs = [t for t in range(0x4000 - 0x200) if (rom[t + 24] | rom[t + 25] << 8) == ha and all(0x4000 <= (rom[t + 2 * i] | rom[t + 2 * i + 1] << 8) < 0x8000 for i in range(37))]
    assert len(ptrs) == 1
    A["MapHeaderBanks"] = banks
    A["MapHeaderPointers"] = ptrs[0]
    A["maps"] = {}
    for mid in (0x01, 0x02, 0x03, 0x05, 0x07, 0x0A, 0x0C, 0x0D, 0x11, 0x17, 0x18, 0x19, 0x1B, 0x1D, 0x22, 0x23, 0x24, 0x62, 0x68, 0x71):
        A["maps"]["%02x" % mid] = map_info(rom, banks, ptrs[0], mid)
    assert A["maps"]["0c"]["blocks"] == ro

def discover_b6(rom, A):
    H = A["h"]
    o, g = one_rx(rom, "06 03 21 W cd W fa W ea W fa W cd W", 0, 0x4000)
    assert g[1] == A["Bankswitch"] and g[4] == H["wCurMap"]
    A["mtv_site"] = o
    A["mtv_addr"] = g[0]
    A["mtv_bank"] = 3
    lo = 0xC000 + g[0] - 0x4000
    o2, g2 = one_rx(rom, "fa W fe 0c 30 0b 4f 06 01 21 W 3e B cd W 21 W fa W 06 00 4f 09 09 2a 66 6f e5 11 W 7d 93 30", 0xC000, 0x10000)
    assert o2 == lo and g2[0] == H["wCurMap"] and g2[3] == A["Predef"] and g2[5] == H["wCurMap"]
    A["missable_objects"] = 0xC000 + g2[6] - 0x4000
    A["map_hs_pointers"] = 0xC000 + g2[4] - 0x4000
    o, g = one_rx(rom, "3e B cd W 21 W 06 03 cd W e1 fa W 87 ea W", 0, 0x4000)
    assert g[1] == A["Predef"] and g[3] == A["Bankswitch"]
    A["loadwild_site"] = o + 5
    A["LoadWildData"] = g[2]
    A["loadwild_bank"] = 3
    o, g = one_rx(rom, "fa W cb 6f c2 W 2a ea W e5 21 10 c1 11 10 c2 af 06 f0 22 12 1c 05 20 fa", 0, 0x4000)
    assert g[0] == H["wd72e"] and g[1] == A["loadwild_site"] - 5
    A["wNumSprites"] = g[2]
    o, g = one_rx(rom, "c5 e5 06 00 21 W 09 f0 ? 22 f0 ? 77", g[1] - 0x80, g[1])
    A["wMapSpriteData"] = g[0]
    o, g = one_rx(rom, "cd W f0 8c 47 21 W 2a fe ff c8 b8 28 03 23 18 f6 7e e0 ? 21 W f0 8c 3d 87 16 00 5f 19 7e 47 0e 01 cd W", 0, 0x10000)
    assert g[1] == A["wMissableObjectList"] if "wMissableObjectList" in A else True
    A["wMissableObjectList"] = g[1]
    A["wMapSpriteExtraData"] = g[2]
    A["GiveItem"] = g[3]
    assert A["wMapSpriteData"] == A["wNumSprites"] + 3 and A["wMapSpriteExtraData"] == A["wMapSpriteData"] + 0x20
    o, g = one_rx(rom, "f0 ? cb 37 47 21 W 2a fe ff 28 ? b8 2a 20 f7 4f 06 02 21 W cd W", 0xC000, 0x10000)
    assert g[0] == A["wMissableObjectList"] and g[1] == A["wMissableObjectFlags"]
    gi = A["GiveItem"]
    assert rom[gi] == 0x78 and rom[gi + 1] == 0xEA and rom[gi + 7] == 0x79 and rom[gi + 14] == 0xCD and rom[gi + 17] == 0xD0
    banks, ptrs = A["MapHeaderBanks"], A["MapHeaderPointers"]
    def hdr(mid):
        b = rom[banks + mid]
        ha = rom[ptrs + 2 * mid] | rom[ptrs + 2 * mid + 1] << 8
        h = b * 0x4000 + ha - 0x4000
        w = lambda i: rom[h + i] | rom[h + i + 1] << 8
        n = bin(rom[h + 9] & 0x0F).count("1")
        return b, b * 0x4000 + w(5) - 0x4000, b * 0x4000 + w(10 + 11 * n) - 0x4000
    b, tp, ob = hdr(0x68)
    p = ob + 1
    p += 1 + 4 * rom[p]
    p += 1 + 3 * rom[p]
    assert rom[p] == 11
    p += 1
    recs = []
    for _ in range(11):
        t = rom[p + 5]
        k = 8 if t & 0x40 else 7 if t & 0x80 else 6
        recs.append(rom[p:p + k])
        p += k
    eth = recs[8]
    assert len(eth) == 7 and eth[5] == 0x89 and eth[6] == 0x50
    A["ball_picture"] = eth[0]
    A["ball_move1"] = eth[3]
    A["ball_move2"] = eth[4]
    pk = rom[tp + 16] | rom[tp + 17] << 8
    assert pk < 0x4000 and rom[pk] == 0x08 and rom[pk + 1] == 0x3E and (rom[pk + 4] | rom[pk + 5] << 8) == A["Predef"] and rom[pk + 6] == 0xC3 and (rom[pk + 7] | rom[pk + 8] << 8) == A["TextScriptEnd"]
    A["PickUpItemText"] = pk
    b, tp, ob = hdr(0x71)
    A["lance_text1"] = rom[tp] | rom[tp + 1] << 8
    assert 0x4000 <= A["lance_text1"] < 0x8000
    o, g = one_rx(rom, "7e e0 B fe 3c 28 ? fe 3d 28", 0x48000, 0x4C000)
    A["hItemToRemoveID"] = 0xFF00 | g[0]
    s = o
    tail = re.compile(re.escape(bytes([0xC3, A["PrintText"] & 255, A["PrintText"] >> 8])))
    q = s
    bf = None
    for m in re.finditer(rb"\x21(..)\xc3(..)\x21(..)\xc3(..)", rom[s:s + 0xA0], re.S):
        if (m.group(2)[0] | m.group(2)[1] << 8) == A["PrintText"] and (m.group(4)[0] | m.group(4)[1] << 8) == A["PrintText"]:
            bf = s + m.start()
            break
    assert bf is not None
    jumps = [i for i in range(s, bf) if rom[i] == 0x30 and i + 2 + rom[i + 1] == bf]
    assert len(jumps) == 3, jumps
    A["roof_bagfull"] = bf
    A["roof_noroom_text"] = rom[bf + 1] | rom[bf + 2] << 8
    assert bf // 0x4000 == 0x12

def discover_b7(rom, A):
    H = A["h"]
    o, g = one_rx(rom, "cd W fa 09 c1 fe 04 c0 fa W cb 7f 20 ? cb 5f 20 04 cb 77 20 05 3e B c3 W 3e 01 ea W 3e B cd W 0e 20 cd W", 0x1C000, 0x20000)
    assert g[0] == A["EnableAutoTextBoxDrawing"] and g[4] == A["wDoNotWaitForButtonPressAfterDisplayingText"] and g[6] == g[3] and g[2] == 0x2D and g[5] == 0x2E
    A["bills_pc"] = 0x4000 + o % 0x4000
    A["bills_pc_bank"] = o // 0x4000
    A["bills_cell_separator"] = A["bills_pc"] + 0x1D
    assert rom[o + 0x1D:o + 0x1F] == bytes([0x3E, 0x01])
    A["bills_event_addr"] = g[1]
    A["bills_event_bit"] = 7
    A["PrintPredefTextID"] = g[3]
    A["bills_monitor_id"] = g[2]
    entry = bytes([0x04, 0x01, 0x04, A["bills_pc_bank"], A["bills_pc"] & 255, A["bills_pc"] >> 8])
    assert rom.count(entry) == 1
    A["bills_dba"] = rom.index(entry) + 3
    pp = A["PrintPredefTextID"]
    o, g = one_rx(rom, "e0 8c 21 W cd W 21 W cb c6 cd W 21 W f0 B 22 f0 B 77 c9", pp, pp + 32)
    assert o == pp and g[3] == A["DisplayTextID"] and g[4] == A["wCurMapTextPtr"]
    A["TextPredefs"] = g[0]
    A["SetMapTextPointer"] = g[1]
    A["wTextPredefFlag"] = g[2]
    A["RestoreMapTextPointer"] = pp + 16
    assert rom[pp + 16] == 0x21 and rom[pp + 25] == 0xC9
    e = g[0] + 2 * (A["bills_monitor_id"] - 1)
    mt = rom[e] | rom[e + 1] << 8
    mo = A["bills_pc_bank"] * 0x4000 + mt - 0x4000
    assert rom[mo] == 0x00
    end = rom.index(b"\x57", mo)
    assert end - mo < 60
    A["bills_monitor_text"] = mt
    A["bills_monitor_text_bank"] = A["bills_pc_bank"]
    cw = H["wCurMap"]
    o, g = one_rx(rom, "fa W ea %02x %02x cd W af ea W" % (cw & 255, cw >> 8), 0, 0x4000)
    A["wLastMap"] = g[0]
    assert A["wLastMap"] == cw + 7
    o, g = one_rx(rom, "f0 8b fe ff 28 ?", 0, 0x4000)
    o, g = one_rx(rom, "fa W d6 c8 da W ea W", 0x3C000, 0x40000)
    assert g[0] == A["wEnemyMonSpecies2"] and g[2] == A["wTrainerClass"]
    A["ibc_site"] = o
    a = A["add_site"]
    o, g = one_rx(rom, "21 W 2a 12 13 2a 12 13 2a 12 21 W 2a 13 d5 12", a - 48, a)
    A["wMonHMoves"] = g[1]
    assert A["wMonHMoves"] == A["wMonHBaseStats"] + 14
    A["wPartyMon1Moves"] = H["wPartyCount"] + 8 + 8
    lo = 0xC000 + A["mtv_addr"] - 0x4000
    o, g = one_rx(rom, "fa W fe 0c 30 0b 4f 06 01 21 W", lo, lo + 16)
    A["wTownVisitedFlag"] = g[1]
    o, g = one_rx(rom, "e0 b8 ea 00 20 fe 02 20 ? 78 cd W", 0, 0x4000)
    A["playsound_dispatch"] = o

def discover_b9(rom, A):
    o, g = one_rx(rom, "cd W e5 d5 c5 79 57 e6 07 5f 7a cb 3f cb 3f cb 3f 85 6f")
    A["flag_action"] = o + 3
    assert o // 0x4000 == 3
    ms = list(rxb("fa W 3d 01 1c 00 21 W cd W 11 W 01 1c 00 cd W 18 B").finditer(rom, 0, 0x4000))
    assert len(ms) == 1
    m = ms[0]
    e = m.end()
    t = e + ((rom[e - 1] ^ 0x80) - 0x80)
    o, g = one_rx(rom, "fa W ea W f1 ea W e1 d1 c1 f1", t, t + 14)
    assert o == t
    A["mon_header_done"] = t
    A["wd0b5"] = g[0]
    A["wMonHIndex"] = g[1]
    assert A["wMonHIndex"] + 1 == A["wMonHBaseStats"]
    hm = A["hidden_maps"]
    end = rom.index(b"\xff", hm)
    lst = rom[hm:end]
    assert lst.count(0x58) == 1
    p = end + 1 + 2 * lst.index(0x58)
    bl = A["bills_dba"] - 3
    assert p // 0x4000 == bl // 0x4000 == hm // 0x4000
    assert (rom[p] | rom[p + 1] << 8) == 0x4000 + bl % 0x4000
    assert rom[bl + 6] == 0xFF
    A["bills_hidden_ptr"] = p
    A["hidden_bank"] = p // 0x4000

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
    discover_oak(rom, A)
    discover_test_ram(rom, A)
    discover_b4(rom, A)
    discover_b5(rom, A)
    discover_b6(rom, A)
    discover_b7(rom, A)
    discover_b9(rom, A)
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
