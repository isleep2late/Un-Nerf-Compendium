import hashlib, json, os, shutil, subprocess, sys, zlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import discover as D
import postgame_data as PG
import regen_data as RG
import glitchlib as GL
import gcity
import missingno as MN

SRC = os.path.join(HERE, "..", "source")
NAMES = {"aka": "Pocket Monsters - Aka (Japan) (SGB Enhanced) [Un-Nerf].gb", "midori": "Pocket Monsters - Midori (Japan) (SGB Enhanced) [Un-Nerf].gb", "ao": "Pocket Monsters - Ao (Japan) (SGB Enhanced) [Un-Nerf].gb"}
KNOWN = {"midori": "82c0eef40a5e2423699d9fd8ba15dfaa8b51d196", "ao": "0da501e3e5c51ab8fef55b092dcdd7e6b050e424"}

def split(o):
    return (o // 0x4000, o if o < 0x4000 else 0x4000 + o % 0x4000)

def site_list(A, clean):
    return [(A["pikachu_tmhm"] + 6, 1), (A["raichu_tmhm"] + 6, 1), (A["city_jr"], 2), (A["sailor_jr"], 2), (A["sailor_ticket"], A["sailor_end"] - A["sailor_ticket"]), (A["dock_script"], 3), (A["dock_textptrs"], 2), (A["add_site"], 5), (A["bat_site"], 5), (0x14E, 2), (A["oak_stub"] + 6, 2), (A["lab_faint_site"] + 1, 2), (0x147, 2), (0x14D, 1), (A["repel_site"], 18), (A["party_statexp_site"], 8), (A["box_statexp_site"], 8), (A["ltbm_calls"][0] + 1, 2), (A["ltbm_calls"][1] + 1, 2), (A["oaks_lab_noop_entry"], 2), (A["rate_site"], 21), (A["ldwp_call"] + 1, 2), (A["city_jr"] - 5, 5), (A["sailor_text"] + 1, 5), (A["gambler_check"], 5), (A["hidden_map_6f"], 1), (A["hidden_obj_6f"], 2), (A["hidden_coord_6f"], 3), (A["mtv_site"] + 1, 1), (A["mtv_site"] + 3, 2), (A["loadwild_site"] + 1, 2), (A["loadwild_site"] + 4, 1), (A["roof_bagfull"], 6), (A["ibc_site"], 3), (A["flag_action"], 3), (A["mon_header_done"], 6), (A["bills_hidden_ptr"], 2)]

def build(key, rompath, outdir):
    clean = open(rompath, "rb").read()
    if key in KNOWN:
        assert hashlib.sha1(clean).hexdigest() == KNOWN[key], "not the supported dump"
    A = D.discover(rompath)
    os.makedirs(outdir, exist_ok=True)
    L = []
    for k in ("Predef", "PrintText", "TextScriptEnd", "Bankswitch", "EnableAutoTextBoxDrawing", "RedrawMapView", "FlashedText", "NotHereText", "YesNoChoice", "SaveEndBattleTextPointers", "wNumHoFTeams", "wCurrentMenuItem", "wPlayerStarter", "wTrainerNo"):
        L.append("DEF %s EQU $%04x" % (k, A[k]))
    for k in A:
        if k.startswith("w") and k not in ("wNumHoFTeams", "wCurrentMenuItem", "wPlayerStarter", "wTrainerNo"):
            L.append("DEF %s EQU $%04x" % (k, A[k]))
    L.append("DEF wUnNerfEventByte EQU $%04x" % A["ev_byte"])
    L.append("DEF OW_5_2 EQU $%04x" % A["ow_5_2"])
    L.append("DEF DOCK_WIDTH EQU %d" % A["dock_width"])
    L.append("DEF REDRAW_BANK EQU %d" % A["RedrawMapView_bank"])
    L.append("DEF PREDEF_WRITE_MON_MOVES EQU $%02x" % A["predef_id"])
    for nm, k in (("PIKACHU_TMHM", "pikachu_tmhm"), ("RAICHU_TMHM", "raichu_tmhm"), ("ADD_SITE", "add_site"), ("BAT_SITE", "bat_site")):
        b, a = split(A[k])
        L.append("DEF %s_BANK EQU %d" % (nm, b))
        L.append("DEF %s_ADDR EQU $%04x" % (nm, a))
    L.append("DEF PIKACHU_TMHM6 EQU $%02x" % clean[A["pikachu_tmhm"] + 6])
    L.append("DEF RAICHU_TMHM6 EQU $%02x" % clean[A["raichu_tmhm"] + 6])
    b, a = split(A["city_jr"])
    L.append("DEF CITY_BANK EQU %d" % b)
    L.append("DEF CITY_JR_ADDR EQU $%04x" % a)
    for nm, k in (("SAILOR_JR", "sailor_jr"), ("SAILOR_TICKET", "sailor_ticket"), ("SAILOR_END", "sailor_end")):
        b2, a = split(A[k])
        assert b2 == b
        L.append("DEF %s_ADDR EQU $%04x" % (nm, a))
    b, a = split(A["dock_script"])
    L.append("DEF DOCK_BANK EQU %d" % b)
    L.append("DEF DOCK_SCRIPT_ADDR EQU $%04x" % a)
    L.append("DEF DOCK_TEXTPTRS_ADDR EQU $%04x" % split(A["dock_textptrs"])[1])
    b, a = split(A["oak_stub"])
    L.append("DEF OAK_STUB_BANK EQU %d" % b)
    L.append("DEF OAK_STUB_ADDR EQU $%04x" % a)
    L.append("DEF wd72d EQU $%04x" % A["h"]["wd72d"])
    for k in ("LoadTileBlockMap", "Random", "CalcStats", "DisplayTextID"):
        L.append("DEF %s EQU $%04x" % (k, A[k]))
    L.append("DEF CHAMPION_OAK_TEXT EQU $%04x" % A["champion_oak_text"])
    L.append("DEF CHAMPION_OAK_TEXT_BANK EQU $%02x" % A["champion_oak_text_bank"])
    L.append("DEF RATING_140_149 EQU $%04x" % A["rating_140_149"])
    L.append("DEF RATING_BANK EQU $%02x" % A["rating_bank"])
    for nm, k in (("REPEL_SITE", "repel_site"), ("PARTY_STATEXP", "party_statexp_site"), ("BOX_STATEXP", "box_statexp_site"), ("OAKS_LAB_NOOP_ENTRY", "oaks_lab_noop_entry")):
        b2, a2 = split(A[k])
        L.append("DEF %s_BANK EQU %d" % (nm, b2))
        L.append("DEF %s_ADDR EQU $%04x" % (nm, a2))
    L.append("DEF WILD_CANT EQU $%04x" % A["wild_cant"])
    L.append("DEF WILD_WILL EQU $%04x" % A["wild_will"])
    L.append("DEF LTBM_CALL1 EQU $%04x" % A["ltbm_calls"][0])
    L.append("DEF LTBM_CALL2 EQU $%04x" % A["ltbm_calls"][1])
    for k in ("lab_faint_site", "lab_no_faint", "lab_faint_check"):
        L.append("DEF %s EQU $%04x" % (k.upper(), A[k]))
    F = A["free"]
    assert F["dock"]["bank"] == b
    L.append("DEF FREE_HOME EQU $%04x" % F["home"]["address"])
    L.append("DEF FREE_HOME_END EQU $%04x" % (F["home"]["address"] + F["home"]["size"]))
    L.append("DEF FREE_HOME2 EQU $%04x" % F["home2"]["address"])
    for nm in ("dock", "truck", "ship", "catch", "hint", "texts", "oakmain", "oakstart", "oakwin"):
        L.append("DEF FREE_%s EQU $%04x" % (nm.upper(), F[nm]["address"]))
        L.append("DEF FREE_%s_BANK EQU %d" % (nm.upper(), F[nm]["bank"]))
    for nm, k in (("RATE_SITE", "rate_site"), ("LDWP_CALL", "ldwp_call"), ("SSANNE_CHECK_CITY", "city_jr"), ("SSANNE_CHECK_SAILOR", "sailor_text"), ("SSANNE_CHECK_GAMBLER", "gambler_check"), ("HIDDEN_MAP_6F", "hidden_map_6f"), ("HIDDEN_OBJ_6F", "hidden_obj_6f"), ("HIDDEN_COORD_6F", "hidden_coord_6f")):
        o = A[k] - 5 if k == "city_jr" else A[k] + 1 if k == "sailor_text" else A[k]
        b2, a2 = split(o)
        L.append("DEF %s_BANK EQU %d" % (nm, b2))
        L.append("DEF %s_ADDR EQU $%04x" % (nm, a2))
    L.append("DEF RATE_INDOOR EQU $%04x" % A["rate_indoor"])
    L.append("DEF RATE_CAN EQU $%04x" % A["rate_can"])
    L.append("DEF RATE_TILE EQU $%04x" % A["rate_tile"])
    L.append("DEF LoadDestinationWarpPosition EQU $%04x" % A["LoadDestinationWarpPosition"])
    for nm, k in (("SS_ANNE_B1F", "62"), ("SS_ANNE_B1F_ROOMS", "68")):
        L.append("DEF %s_NATIVE_WARPS EQU %d" % (nm, PG.CABIN_WARPS[nm][0]))
    L.append("DEF wd72e EQU $%04x" % A["h"]["wd72e"])
    L.append("DEF wMapTextPtr EQU $%04x" % A["wCurMapTextPtr"])
    L.append("DEF wSpriteStateData1 EQU $c100")
    L.append("DEF wSpriteStateData2 EQU $c200")
    L.append("DEF ROUTE_22 EQU $%02x" % RG.ROUTE_22)
    L.append("DEF HS_ROUTE_22_RIVAL_2 EQU $%02x" % RG.HS_ROUTE_22_RIVAL_2)
    for k in ("GiveItem", "PickUpItemText", "hItemToRemoveID"):
        L.append("DEF %s EQU $%04x" % (k, A[k]))
    L.append("DEF LANCE_TEXT1 EQU $%04x" % A["lance_text1"])
    L.append("DEF MTV_SITE EQU $%04x" % A["mtv_site"])
    L.append("DEF MTV_ADDR EQU $%04x" % A["mtv_addr"])
    L.append("DEF MTV_BANK EQU %d" % A["mtv_bank"])
    L.append("DEF LOADWILD_SITE EQU $%04x" % A["loadwild_site"])
    L.append("DEF LOADWILD_ADDR EQU $%04x" % A["LoadWildData"])
    L.append("DEF LOADWILD_BANK EQU %d" % A["loadwild_bank"])
    b2, a2 = split(A["roof_bagfull"])
    L.append("DEF ROOF_BAGFULL_BANK EQU %d" % b2)
    L.append("DEF ROOF_BAGFULL_ADDR EQU $%04x" % a2)
    L.append("DEF ROOF_NOROOM_TEXT EQU $%04x" % A["roof_noroom_text"])
    for k in ("ball_picture", "ball_move1", "ball_move2"):
        L.append("DEF %s EQU $%02x" % (k.upper(), A[k]))
    for k in ("SetMapTextPointer", "RestoreMapTextPointer"):
        L.append("DEF %s EQU $%04x" % (k, A[k]))
    assert A["YesNoChoice"] < 0x4000 and A["EnableAutoTextBoxDrawing"] < 0x4000 and A["DisplayTextID"] < 0x4000
    L.append("DEF wDestinationWarpID EQU $%04x" % A["h"]["wDestinationWarpID"])
    L.append("DEF BILLS_PC_BANK EQU %d" % A["bills_pc_bank"])
    L.append("DEF BILLS_PC_ADDR EQU $%04x" % A["bills_pc"])
    L.append("DEF BILLS_CELL_SEPARATOR EQU $%04x" % A["bills_cell_separator"])
    L.append("DEF BILLS_EVENT_ADDR EQU $%04x" % A["bills_event_addr"])
    L.append("DEF BILLS_EVENT_BIT EQU %d" % A["bills_event_bit"])
    L.append("DEF BILLS_MONITOR_TEXT EQU $%04x" % A["bills_monitor_text"])
    L.append("DEF BILLS_MONITOR_TEXT_BANK EQU %d" % A["bills_monitor_text_bank"])
    for nm, k in (("IBC_SITE", "ibc_site"), ("BILLS_DBA", "bills_dba")):
        b2, a2 = split(A[k])
        L.append("DEF %s_BANK EQU %d" % (nm, b2))
        L.append("DEF %s_ADDR EQU $%04x" % (nm, a2))
    for nm, k in (("FLAG_ACTION", "flag_action"), ("BILLS_HIDDEN_PTR", "bills_hidden_ptr")):
        b2, a2 = split(A[k])
        L.append("DEF %s_BANK EQU %d" % (nm, b2))
        L.append("DEF %s_ADDR EQU $%04x" % (nm, a2))
    assert A["mon_header_done"] < 0x4000
    L.append("DEF MON_HEADER_DONE EQU $%04x" % A["mon_header_done"])
    assert F["texts"]["bank"] == A["hidden_bank"]
    open(os.path.join(outdir, "addrs.inc"), "w").write("\n".join(L) + "\n")
    assert RG.check_rom(clean, A)
    RG.write_tables(os.path.join(outdir, "regen_tables.inc"))
    for nm, (mid, w, h) in PG.MAPS.items():
        mi = A["maps"]["%02x" % mid]
        assert (mi["width"], mi["height"]) == (w, h), nm
    PG.check_old_blocks(lambda m: clean[A["maps"]["%02x" % PG.MAPS[m][0]]["blocks"]:A["maps"]["%02x" % PG.MAPS[m][0]]["blocks"] + PG.MAPS[m][1] * PG.MAPS[m][2]])
    for nm, (native, ws) in PG.CABIN_WARPS.items():
        mi = A["maps"]["%02x" % PG.MAPS[nm][0]]
        assert mi["bank"] == 0x18
    PG.write_inc(os.path.join(outdir, "postgame_tables.inc"), True)
    gc = GL.analyse(clean, "jp")
    grows = []
    for idx in GL.SAFE_LISTS[key]:
        r = gc["glitch"][idx]
        assert r["safe"], (key, hex(idx), r["reasons"])
        grows.append((idx, r["real_species"], r["dex"]))
    mp = MN.pick(clean, "jp")
    grows.append((mp["index"], mp["index"], 0))
    GL.write_inc(os.path.join(outdir, "glitch_tables.inc"), os.path.join(outdir, "glitch_consts.inc"), grows)
    open(os.path.join(outdir, "missingno_consts.inc"), "w").write("\n".join(MN.inc_lines(mp)) + "\n")
    open(os.path.join(outdir, "missingno_tables.inc"), "w").write("\n".join(MN.table_lines(mp)) + "\n")
    obj = os.path.join(outdir, "unnerf.o")
    out_gb = os.path.join(outdir, "out.gb")
    subprocess.check_call(["rgbasm", "-I", outdir + os.sep, "-I", SRC + os.sep, "-o", obj, os.path.join(SRC, "unnerf_jp.asm")])
    big = os.path.join(outdir, "expanded-input.gb")
    open(big, "wb").write(clean + b"\xff" * 0x80000)
    subprocess.check_call(["rgblink", "-p", "0xff", "-O", big, "-o", out_gb, "-n", os.path.join(outdir, "unnerf.sym"), "-m", os.path.join(outdir, "unnerf.map"), obj])
    out = bytearray(open(out_gb, "rb").read())
    os.remove(big)
    os.remove(out_gb)
    assert len(clean) == 0x80000 and len(out) == 0x100000
    assert out[0x134:0x14E] == clean[0x134:0x14E] and clean[0x147] == 0x03 and clean[0x148] == 0x04
    out[0x147] = 0x13
    out[0x148] = 0x05
    x = 0
    for i in range(0x134, 0x14D):
        x = (x - out[i] - 1) & 0xFF
    out[0x14D] = x
    out[0x14E] = out[0x14F] = 0
    g = sum(out) & 0xFFFF
    out[0x14E] = g >> 8
    out[0x14F] = g & 0xFF
    runs = []
    i = 0
    while i < len(out):
        if i >= len(clean) or out[i] != clean[i]:
            j = i
            while j < len(out) and (j >= len(clean) or out[j] != clean[j]):
                j += 1
            runs.append((i, j - i))
            i = j
        else:
            i += 1
    sites = site_list(A, clean)
    allowed = set(range(0x80000, 0x100000))
    for o, n in sites:
        allowed.update(range(o, o + n))
    used = {}
    for nm, f in F.items():
        rng = range(f["offset"], f["offset"] + f["size"])
        allowed.update(rng)
        hit = [o + k for o, n in runs for k in range(n) if o + k in rng]
        used[nm] = (max(hit) + 1 - f["offset"]) if hit else 0
    for o, n in runs:
        for k in range(n):
            assert o + k in allowed, hex(o + k)
    assert clean[A["dock_text1"]:A["dock_text1"] + 2] == bytes([0x00, 0x57])
    assert clean[0x61:0x68] == bytes(7)
    assert out[0x84000:] == b"\xff" * 0x7C000
    b20 = out[0x80000:0x84000]
    used["bank20"] = len(b20.rstrip(b"\xff"))
    blk = A["route1_blocks"]
    assert [clean[blk + 6 * 10 + 1], clean[blk + 7 * 10], clean[blk + 7 * 10 + 1], clean[blk + 8 * 10], clean[blk + 8 * 10 + 1], clean[blk + 9 * 10 + 1]] == [0x6E, 0x0A, 0x4D, 0x0A, 0x4D, 0x4D]
    rows, _, _ = GL.check_game(key, clean, bytes(out))
    assert rows == grows[:-1], (rows, grows)
    sym = {}
    for line in open(os.path.join(outdir, "unnerf.sym")):
        t = line.split()
        if len(t) == 2 and ":" in t[0]:
            bk, ad = t[0].split(":")
            sym[t[1]] = int(bk, 16) * 0x4000 + int(ad, 16) - (0x4000 if int(bk, 16) else 0)
    mninfo = MN.check_out(bytes(out), "jp", mp, sym["UnNerfMissingNoHeader"])
    gcinfo = gcity.check(clean, bytes(out), A)
    name = NAMES[key]
    open(os.path.join(outdir, name), "wb").write(out)
    info = {"in_sha1": hashlib.sha1(clean).hexdigest(), "in_crc": "%08x" % zlib.crc32(clean), "out_sha1": hashlib.sha1(out).hexdigest(), "out_crc": "%08x" % zlib.crc32(out), "runs": [[o, n] for o, n in runs], "changed_bytes": sum(n for o, n in runs), "in_size": len(clean), "out_size": len(out), "free": dict(F, bank20={"bank": 0x20, "offset": 0x80000, "address": 0x4000, "size": 0x4000}), "free_used": used, "glitch_mons": [["%02x" % i, "%02x" % r, d] for i, r, d in grows], "missingno": mninfo, "glitch_city": gcinfo, "addrs": {k: v for k, v in A.items() if k not in ("h", "free")}}
    json.dump(info, open(os.path.join(outdir, "info.json"), "w"), indent=1)
    json.dump(A, open(os.path.join(outdir, "addresses.json"), "w"), indent=1)
    print(key, info["out_sha1"], info["out_crc"], [(hex(o), n) for o, n in runs])
    print(key, "free space used", {k: "%d of %d" % (used[k], F[k]["size"] if k in F else 0x4000) for k in used})
    return info

if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("usage: build_jp.py aka|midori|ao CLEAN_ROM OUTDIR")
        sys.exit(2)
    build(sys.argv[1], sys.argv[2], sys.argv[3])
