import hashlib, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "w1live-q15b", "gen1", "c7tools"))
import formA_rematch as F

BANK = 0x24
HOME = ["DisplayPartyMenu", "LoadHpBarAndStatusTilePatterns", "PlayDefaultMusic", "ClearScreen",
        "GBPalWhiteOutWithDelay3", "RestoreScreenTilesAndReloadTilePatterns", "ReloadTilesetTilePatterns",
        "LoadScreenTilesFromBuffer2", "Delay3", "LoadGBPal"]
FAR = ["TryEvolvingMon", "LoadWildData"]
RAMS = ["wMenuJoypadPollCount", "wCurrentMenuItem", "wPartyMenuTypeOrMessageID", "wMenuItemToSwap", "wUpdateSpritesEnabled",
        "wcf91", "wTradedPlayerMonSpecies", "wTradedEnemyMonSpecies", "wPartyMonOT", "wWhichPokemon", "wTradedPlayerMonOT",
        "wTradedEnemyMonOT", "wPlayerName", "wLinkEnemyTrainerName", "wPartyMon1OTID", "wTradedPlayerMonOTID",
        "wTradedEnemyMonOTID", "wForceEvolution", "wLinkState", "wTileMapBackup2"]
Y = F.W + "/oak/yellow-jp/c1caps/mod/"


def find(en, jp, so, minn=16):
    for n in (16, 24, 32, 48, 64, 96, 128):
        if n < minn:
            continue
        rx, ops, ln = F.pattern(en, so, n)
        ms = list(rx.finditer(jp))
        if len(ms) == 1:
            return ms[0].start()
        assert ms, ("no match", hex(so), n)
    raise SystemExit("not unique %x" % so)


def textbytes(rom, o):
    i = o
    while rom[i] not in (0x57, 0x58):
        i += 1
    return bytes(rom[o:i + 1])


def build(key, inp, outp, wd):
    os.makedirs(wd, exist_ok=True)
    rom = bytearray(open(inp, "rb").read())
    en = open(F.EN[key] + ".gbc", "rb").read()
    S = F.load_sym(F.EN[key] + ".sym")
    out, sites, A = F.discover_all(key, bytearray(rom))
    R = F.ram(key)
    assert set(rom[BANK * 0x4000:(BANK + 1) * 0x4000]) == {0xFF}, "bank $24 not free"
    d = ["DEF UNC_ST_BANK EQU $%02x" % BANK]
    for n in RAMS:
        d.append("DEF %s EQU $%04x" % (n, R[n]))
    for n in ("PrintText", "Bankswitch", "YesNoChoice", "AddNTimes", "CopyData", "DelayFrames", "Predef"):
        d.append("DEF %s EQU $%04x" % (n, out[n]))
    pat = bytes([0x21, 0xA0, 0xC3, 0x11, R["wTileMapBackup2"] & 0xFF, R["wTileMapBackup2"] >> 8, 0x01, 0x68, 0x01, 0xC3,
                 out["CopyData"] & 0xFF, out["CopyData"] >> 8])
    assert rom[:0x4000].count(pat) == 1
    d.append("DEF SaveScreenTilesToBuffer2 EQU $%04x" % rom.index(pat))
    for n in HOME:
        o = find(en, rom, F.off(*S[n]), 8)
        assert o < 0x4000, n
        d.append("DEF %s EQU $%04x" % (n, o))
    for n in FAR:
        o = find(en, rom, F.off(*S[n]))
        b, a = F.split(o)
        d.append("DEF %s EQU $%04x" % (n, a))
        d.append("DEF BANK_%s EQU $%02x" % (n, b))
    d.append("DEF RedrawMapView EQU $%04x" % A["RedrawMapView"])
    d.append("DEF BANK_RedrawMapView EQU $%02x" % A["RedrawMapView_bank"])
    gp = find(en, rom, F.off(*S["GetPredefPointer"]), 24)
    gpb, gpa = F.split(gp)
    pp = gpa + (S["PredefPointers"][1] - S["GetPredefPointer"][1])
    epp = F.off(*S["PredefPointers"])
    ta = S["InternalClockTradeAnim"]
    idx = next(i for i in range(128) if en[epp + 3 * i] == ta[0] and en[epp + 3 * i + 1] | en[epp + 3 * i + 2] << 8 == ta[1])
    jta = find(en, rom, F.off(*ta))
    e = F.off(gpb, pp + 3 * idx)
    assert (rom[e], rom[e + 1] | rom[e + 2] << 8) == F.split(jta), "predef table"
    d.append("DEF PREDEF_TRADEANIM EQU $%02x" % idx)
    d += ["DEF NAME_LENGTH EQU 6", "DEF PARTYMON_STRUCT_LENGTH EQU 44", "DEF LINK_STATE_TRADING EQU $32"]
    f = F.off(*S["CableClubNPC.failedToEstablishConnection"])
    o, mp, ln = F.carry(en, rom, f - 0x16, 0x16 + 8, bank=1)
    fj = o + 0x16
    assert rom[fj] == 0x21 and rom[fj + 3] == 0xCD and rom[fj + 6:fj + 8] == bytes([0x18, 0x09]), rom[fj:fj + 8].hex()
    assert rom[fj + 8] == 0xCD and rom[fj + 11] == 0x21 and rom[fj + 14] == 0xCD
    res = F.off(1, rom[fj + 1] | rom[fj + 2] << 8)
    come = F.off(1, rom[fj + 12] | rom[fj + 13] << 8)
    assert rom[0x4000:0x8000].count(bytes([0x21]) + bytes(rom[fj + 1:fj + 3])) == 1
    rt, ct = textbytes(rom, res), textbytes(rom, come)
    assert rt[0] == 0 and ct[0] == 0 and len(rt) >= 13
    tx = ["UncSTReservedText:", "\tdb " + ", ".join("$%02x" % x for x in rt),
          "UncSTComeAgainText:", "\tdb " + ", ".join("$%02x" % x for x in ct)]
    open(wd + "/defs.inc", "w").write("\n".join(d) + "\n")
    eng = open(os.path.join(HERE, "unc_self_trade_jp.asm")).read()
    open(wd + "/main.asm", "w").write("\n".join([
        'INCLUDE "%smacros/const.asm"' % Y, 'INCLUDE "%smacros/scripts/text.asm"' % Y,
        'INCLUDE "%sconstants/charmap.asm"' % Y, 'INCLUDE "defs.inc"', eng] + tx + [""]))
    r = subprocess.run("%srgbasm -o main.o main.asm && %srgblink -O '%s' -m out.map -n out.sym -o out.gb main.o"
                       % (F.RGBDS, F.RGBDS, os.path.abspath(inp)), shell=True, cwd=wd, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("assemble failed:\n" + r.stdout + r.stderr)
    new = bytearray(open(wd + "/out.gb", "rb").read())
    Sy = F.load_sym(wd + "/out.sym")
    b, a = Sy["UncSelfTrade"]
    assert b == BANK
    hook = bytes([0x08, 0x06, BANK, 0x21, a & 0xFF, a >> 8, 0xCD, out["Bankswitch"] & 0xFF, out["Bankswitch"] >> 8,
                  0xC3, A["TextScriptEnd"] & 0xFF, A["TextScriptEnd"] >> 8])
    new[res:res + len(hook)] = hook
    g = F.gsum(new)
    new[0x14E] = g >> 8
    new[0x14F] = g & 0xFF
    for i in range(len(new)):
        if new[i] != rom[i]:
            assert i // 0x4000 == BANK or i in (0x14E, 0x14F) or res <= i < res + len(hook), hex(i)
    open(outp, "wb").write(new)
    print(key, "self-trade bank $%02x" % BANK, "hook text at 01:%04X" % F.split(res)[1], "predef $%02x" % idx,
          hashlib.sha1(new).hexdigest())


if __name__ == "__main__":
    build(*sys.argv[1:5])
