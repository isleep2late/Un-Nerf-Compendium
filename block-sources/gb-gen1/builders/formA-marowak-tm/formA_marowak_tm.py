import hashlib, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "w1live-q15b", "gen1", "c7tools"))
import formA_rematch as F

BANK = 0x25
RX = {
    "ghost": rb"\x21(..)\x06(.)\xCD(..)\x06\x10\xCA..\xFA..\x3D",
    "tower": rb"\xFA(..)\xFE\x93\x20.\xFA(..)\xFE\x91\x06\x10(\xCA..)",
    "done": rb"\xFA(..)\xA7\xC0\x21(..)\x3C\xEA(..)\xC3(..)",
    "tm": rb"\x78\xA7\xC8\xFA..\xCD..\xD8(\xC3..)",
    "key": rb"(\xFA)..\xCD..\xD8\xAF\xEA..\xC9",
    "script": rb"\xFA(..)\xA7\x20.\x21(..)\xCB(.)\x3E(.)\xE0(.)\xCD(..)\xAF\xEA..\x3E\x00\xEA(..)\xEA..\xC9",
    "status": rb"\x21(..)\x3E(.)\xCD(..)",
    "printmon": rb"\xCD..\xE5\xCD..\xE1\xE5\xFA..\xCD..\xFA..\x47\xFA..\xB8\xE1\x28(.)\x01(..)\x09",
}


def one(rx, rom, lo=0, hi=None, name=""):
    ms = list(re.compile(rx, re.S).finditer(bytes(rom), lo, hi if hi is not None else len(rom)))
    assert len(ms) == 1, (name, len(ms))
    return ms[0]


def w16(b):
    return b[0] | b[1] << 8


def build(key, inp, outp, wd):
    os.makedirs(wd, exist_ok=True)
    rom = bytearray(open(inp, "rb").read())
    en = open(F.EN[key] + ".gbc", "rb").read()
    S = F.load_sym(F.EN[key] + ".sym")
    R = F.ram(key)
    assert set(rom[BANK * 0x4000:(BANK + 1) * 0x4000]) == {0xFF}, "bank $25 not free"
    b3 = (0xC000, 0x10000)
    m = {}
    for n in ("ghost", "tower", "done", "tm", "key"):
        m[n] = one(RX[n], rom, b3[0], b3[1], n)
    bankswitch = w16(m["ghost"].group(3))
    sc = one(RX["script"], rom, name="script")
    sb = sc.start() // 0x4000
    pre = bytes(rom[sc.start() - 40:sc.start()])
    j = pre.rindex(b"\xFE\xFF\xCA")
    dflt = w16(pre[j + 3:j + 5])
    pm = one(RX["printmon"], rom, name="printmon")
    pmb, pma = F.split(pm.start())
    gp = None
    for n in (24, 32, 48):
        rx, ops, ln = F.pattern(en, F.off(*S["GetPredefPointer"]), n)
        ms = list(rx.finditer(bytes(rom)))
        if len(ms) == 1:
            gp = ms[0].start()
            break
    assert gp is not None
    gpb, gpa = F.split(gp)
    pp = F.off(gpb, gpa + (S["PredefPointers"][1] - S["GetPredefPointer"][1]))
    epp = F.off(*S["PredefPointers"])

    def predef_id(name):
        t = S[name]
        return next(i for i in range(128) if en[epp + 3 * i] == t[0] and en[epp + 3 * i + 1] | en[epp + 3 * i + 2] << 8 == t[1])
    idm = predef_id("PrintMonType")
    idv = predef_id("PrintMoveType")
    assert (rom[pp + 3 * idm], rom[pp + 3 * idm + 1] | rom[pp + 3 * idm + 2] << 8) == (pmb, pma), "predef table"
    predef = None
    st = None
    for x in re.compile(RX["status"], re.S).finditer(bytes(rom)):
        if x.group(2)[0] == idm and 0xC3A0 <= w16(x.group(1)) < 0xC508:
            cand = w16(x.group(3))
            if cand < 0x4000:
                assert st is None or w16(st.group(1)) != w16(x.group(1)), "status site"
                if st is None or (w16(x.group(1)) - 0xC3A0) // 20 == 10:
                    st = x
                    predef = cand
    assert st is not None and (w16(st.group(1)) - 0xC3A0) // 20 == 10, "status site"
    er = pm.start() + 25 + 1 + pm.group(1)[0]
    assert rom[er] == 0x3E and rom[er + 2] == 0x01 and bytes(rom[er + 5:er + 10]) == bytes([0x09, 0x77, 0x03, 0x09, 0x01]) and rom[er + 12] == 0xC3, rom[er:er + 15].hex()
    d = [
        "DEF UNC_MT_BANK EQU $%02x" % BANK,
        "DEF Bankswitch EQU $%04x" % bankswitch,
        "DEF Predef EQU $%04x" % predef,
        "DEF AddNTimes EQU $%04x" % F.discover_all(key, bytearray(rom))[0]["AddNTimes"],
        "DEF IsGhostBattle EQU $%04x" % w16(m["ghost"].group(1)),
        "DEF BANK_IsGhostBattle EQU $%02x" % m["ghost"].group(2)[0],
        "DEF wCurMap EQU $%04x" % w16(m["tower"].group(1)),
        "DEF wEnemyMonSpecies2 EQU $%04x" % w16(m["tower"].group(2)),
        "DEF wBattleType EQU $%04x" % w16(m["done"].group(1)),
        "DEF wNumBagItems EQU $%04x" % w16(m["done"].group(2)),
        "DEF wItemQuantity EQU $%04x" % w16(m["done"].group(3)),
        "DEF RemoveItemFromInventory EQU $%04x" % w16(m["done"].group(4)),
        "DEF wPokemonTower6FCurScript EQU $%04x" % w16(sc.group(7)),
        "DEF wMarowakEvent EQU $%04x" % w16(sc.group(2)),
        "DEF MAROWAK_EVENT_BIT EQU %d" % ((sc.group(3)[0] - 0xC6) // 8),
        "DEF STATUS_TYPE_COORD EQU $%04x" % w16(st.group(1)),
        "DEF PREDEF_PrintMoveType EQU $%02x" % idv,
        "DEF ERASE_FILL EQU $%02x" % rom[er + 1],
        "DEF ERASE_SKIP EQU $%04x" % w16(rom[er + 3:er + 5]),
        "DEF ERASE_LEN EQU $%04x" % w16(rom[er + 10:er + 12]),
        "DEF FillMemory EQU $%04x" % w16(rom[er + 13:er + 15]),
        "DEF TYPE2_SKIP EQU $%04x" % w16(pm.group(2)),
    ]
    for n in ("wPartyCount", "wPartyMon1", "wBoxMon1", "wEnemyMonDVs", "wEnemyMonLevel", "wCapturedMonSpecies", "wLoadedMonType1", "wLoadedMonType2", "wPlayerMoveType"):
        d.append("DEF %s EQU $%04x" % (n, R[n]))
    open(wd + "/defs.inc", "w").write("\n".join(d) + "\n")
    open(wd + "/main.asm", "w").write('INCLUDE "defs.inc"\n' + open(os.path.join(HERE, "unc_marowak_tm_jp.asm")).read())
    r = subprocess.run("%srgbasm -o main.o main.asm && %srgblink -O '%s' -m out.map -n out.sym -o out.gb main.o"
                       % (F.RGBDS, F.RGBDS, os.path.abspath(inp)), shell=True, cwd=wd, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("assemble failed:\n" + r.stdout + r.stderr)
    new = bytearray(open(wd + "/out.gb", "rb").read())
    Sy = F.load_sym(wd + "/out.sym")

    def far(name):
        b, a = Sy[name]
        assert b == BANK
        return bytes([0x21, a & 0xFF, a >> 8, 0x06, BANK, 0xCD, bankswitch & 0xFF, bankswitch >> 8])
    edits = []
    edits.append((m["ghost"].start(), far("UncGhostHook")))
    edits.append((m["tower"].start(3), bytes(3)))
    edits.append((m["done"].start(), far("UncDoneHook") + bytes([0xC9])))
    edits.append((m["tm"].start(1), bytes([0xC9, 0, 0])))
    edits.append((m["key"].start(1), bytes([0xC9])))
    ev, bit = w16(sc.group(2)), (sc.group(3)[0] - 0xC6) // 8
    br = sc.group(1)
    body = bytes([0xFA, ev & 0xFF, ev >> 8, 0xCB, 0x47 + 8 * bit, 0xC2, dflt & 0xFF, dflt >> 8, 0xFA]) + br + bytes([0xA7, 0x20, 17,
                 0x21, ev & 0xFF, ev >> 8, 0xCB, 0xC6 + 8 * bit, 0x3E, sc.group(4)[0], 0xE0, sc.group(5)[0], 0xCD]) + sc.group(6) + bytes([0xC3, dflt & 0xFF, dflt >> 8, 0, 0])
    assert len(body) == sc.end() - sc.start() == 31
    assert rom[sc.start() + 5] == 25, "jr target"
    edits.append((sc.start(), body))
    edits.append((st.start(), far("UncPrintTypes")))
    allowed = set(range(BANK * 0x4000, (BANK + 1) * 0x4000)) | {0x14E, 0x14F}
    for o, bs in edits:
        new[o:o + len(bs)] = bs
        allowed.update(range(o, o + len(bs)))
    g = F.gsum(new)
    new[0x14E] = g >> 8
    new[0x14F] = g & 0xFF
    for i in range(len(new)):
        if new[i] != rom[i]:
            assert i in allowed, hex(i)
    open(outp, "wb").write(new)
    print(key, "marowak/tm bank $%02x" % BANK, " ".join("%s=%02X:%04X" % ((n,) + F.split(x.start())) for n, x in list(m.items()) + [("script", sc), ("status", st)]),
          hashlib.sha1(new).hexdigest())


if __name__ == "__main__":
    build(*sys.argv[1:5])
