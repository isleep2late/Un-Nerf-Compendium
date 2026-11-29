import hashlib, json, os, shutil, subprocess, sys, zlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import discover as D

SRC = os.path.join(HERE, "..", "source")
NAMES = {"aka": "Pocket Monsters - Aka (Japan) (SGB Enhanced) [Un-Nerf].gb", "midori": "Pocket Monsters - Midori (Japan) (SGB Enhanced) [Un-Nerf].gb", "ao": "Pocket Monsters - Ao (Japan) (SGB Enhanced) [Un-Nerf].gb"}
KNOWN = {"midori": "82c0eef40a5e2423699d9fd8ba15dfaa8b51d196", "ao": "0da501e3e5c51ab8fef55b092dcdd7e6b050e424"}

def split(o):
    return (o // 0x4000, o if o < 0x4000 else 0x4000 + o % 0x4000)

def build(key, rompath, outdir):
    clean = open(rompath, "rb").read()
    if key in KNOWN:
        assert hashlib.sha1(clean).hexdigest() == KNOWN[key], "not the supported dump"
    A = D.discover(rompath)
    os.makedirs(outdir, exist_ok=True)
    L = []
    for k in ("Predef", "PrintText", "TextScriptEnd", "Bankswitch", "EnableAutoTextBoxDrawing", "RedrawMapView", "FlashedText", "NotHereText"):
        L.append("DEF %s EQU $%04x" % (k, A[k]))
    for k in A:
        if k.startswith("w"):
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
    F = A["free"]
    assert F["dock"]["bank"] == b
    L.append("DEF FREE_HOME EQU $%04x" % F["home"]["address"])
    L.append("DEF FREE_HOME_END EQU $%04x" % (F["home"]["address"] + F["home"]["size"]))
    for nm in ("dock", "truck", "ship", "catch", "hint", "texts"):
        L.append("DEF FREE_%s EQU $%04x" % (nm.upper(), F[nm]["address"]))
        L.append("DEF FREE_%s_BANK EQU %d" % (nm.upper(), F[nm]["bank"]))
    open(os.path.join(outdir, "addrs.inc"), "w").write("\n".join(L) + "\n")
    obj = os.path.join(outdir, "unnerf.o")
    out_gb = os.path.join(outdir, "out.gb")
    subprocess.check_call(["rgbasm", "-I", outdir + os.sep, "-I", SRC + os.sep, "-o", obj, os.path.join(SRC, "unnerf_jp.asm")])
    subprocess.check_call(["rgblink", "-O", rompath, "-o", out_gb, "-n", os.path.join(outdir, "unnerf.sym"), "-m", os.path.join(outdir, "unnerf.map"), obj])
    out = bytearray(open(out_gb, "rb").read())
    assert len(out) == len(clean) == 0x80000
    assert out[0x147] == 0x03 and out[0x148] == 0x04 and out[0x134:0x14E] == clean[0x134:0x14E]
    out[0x14E] = out[0x14F] = 0
    g = sum(out) & 0xFFFF
    out[0x14E] = g >> 8
    out[0x14F] = g & 0xFF
    runs = []
    i = 0
    while i < len(out):
        if out[i] != clean[i]:
            j = i
            while j < len(out) and out[j] != clean[j]:
                j += 1
            runs.append((i, j - i))
            i = j
        else:
            i += 1
    sites = [(A["pikachu_tmhm"] + 6, 1), (A["raichu_tmhm"] + 6, 1), (A["city_jr"], 2), (A["sailor_jr"], 2), (A["sailor_ticket"], A["sailor_end"] - A["sailor_ticket"]), (A["dock_script"], 3), (A["dock_textptrs"], 2), (A["add_site"], 5), (A["bat_site"], 5), (0x14E, 2)]
    allowed = set()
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
    name = NAMES[key]
    open(os.path.join(outdir, name), "wb").write(out)
    info = {"in_sha1": hashlib.sha1(clean).hexdigest(), "in_crc": "%08x" % zlib.crc32(clean), "out_sha1": hashlib.sha1(out).hexdigest(), "out_crc": "%08x" % zlib.crc32(out), "runs": [[o, n] for o, n in runs], "changed_bytes": sum(n for o, n in runs), "in_size": len(clean), "out_size": len(out), "free": F, "free_used": used, "addrs": {k: v for k, v in A.items() if k not in ("h", "free")}}
    json.dump(info, open(os.path.join(outdir, "info.json"), "w"), indent=1)
    json.dump(A, open(os.path.join(outdir, "addresses.json"), "w"), indent=1)
    print(key, info["out_sha1"], info["out_crc"], [(hex(o), n) for o, n in runs])
    print(key, "free space used", {k: "%d of %d" % (used[k], F[k]["size"]) for k in F})
    return info

if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("usage: build_jp.py aka|midori|ao CLEAN_ROM OUTDIR")
        sys.exit(2)
    build(sys.argv[1], sys.argv[2], sys.argv[3])
