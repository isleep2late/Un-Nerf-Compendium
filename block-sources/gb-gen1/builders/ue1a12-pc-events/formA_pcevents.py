import hashlib, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "w1live-q15b", "gen1", "c7tools"))
import formA_rematch as F

BANK = 0x23
SPRITE_SCIENTIST = 0x20
SPOT = (12, 4)
CENTERS = [("Viridian", 0x29), ("Pewter", 0x3A), ("Cerulean", 0x40), ("MtMoon", 0x44), ("RockTunnel", 0x51),
           ("Vermilion", 0x59), ("Celadon", 0x85), ("Lavender", 0x8D), ("Fuchsia", 0x9A), ("Cinnabar", 0xAB),
           ("Saffron", 0xB6)]
RAMS = ["wPartyCount", "wPartyMon1HP", "wPartyMon1CatchRate", "wPartyMon1Moves", "wPartyMon1OTID", "wPartyMon1HPExp",
        "wPartyMon1DVs", "wPartyMon1PP", "wPartyMon1MaxHP", "wPartyMonOT", "wGameProgressFlagsEnd", "wd0b5",
        "wCurEnemyLVL"]
Y = F.W + "/oak/yellow-jp/c1caps/mod/"


def w16(v):
    return "$%04x" % v


def center(rom, out, name, mid):
    bank = rom[out["MapHeaderBanks"] + mid]
    hp = out["MapHeaderPointers"] + 2 * mid
    ho = F.off(bank, rom[hp] | rom[hp + 1] << 8)
    h = rom[ho:ho + 12]
    assert h[0] == 6 and h[1] == 4 and h[2] == 7 and h[9] == 0, (name, h.hex())
    bl, tp, sp, op = h[3] | h[4] << 8, h[5] | h[6] << 8, h[7] | h[8] << 8, h[10] | h[11] << 8
    L = ["UncC%s_Header:" % name, "\tdb 6, 4, 7", "\tdw UncC%s_Blocks, UncC%s_Texts, UncC%s_Script" % (name, name, name),
         "\tdb 0", "\tdw UncC%s_Objects" % name]
    L += ["UncC%s_Blocks:" % name, "\tdb " + ", ".join("$%02x" % x for x in rom[F.off(bank, bl):F.off(bank, bl) + 28])]
    scr = rom[F.off(bank, sp):F.off(bank, sp) + 6]
    assert tp - sp == 6 and scr[0] == 0xCD and scr[3] == 0xC3 and scr[2] < 0x40 and scr[5] < 0x40, (name, scr.hex())
    L += ["UncC%s_Script:" % name, "\tdb " + ", ".join("$%02x" % x for x in scr)]
    to = F.off(bank, tp)
    oo = F.off(bank, op)
    nw = rom[oo + 1]
    p = 2 + 4 * nw
    ns = rom[oo + p]
    p += 1 + 3 * ns
    no = rom[oo + p]
    objs = [rom[oo + p + 1 + 6 * i:oo + p + 7 + 6 * i] for i in range(no)]
    assert all(o[5] == i + 1 for i, o in enumerate(objs)), (name, [o.hex() for o in objs])
    for o in objs:
        assert (o[2] - 4, o[1] - 4) != SPOT
    tail = rom[oo + p + 1 + 6 * no:oo + p + 1 + 6 * no + 4 * nw]
    ptrs = [rom[to + 2 * i] | rom[to + 2 * i + 1] << 8 for i in range(no)]
    L.append("UncC%s_Texts:" % name)
    L.append("\tdw " + ", ".join("UncC%s_T%d" % (name, i + 1) for i in range(no + 1)))
    for i, a in enumerate(ptrs):
        b0 = rom[F.off(bank, a)]
        L.append("UncC%s_T%d:" % (name, i + 1))
        if b0 in (0xFF, 0xF6):
            L.append("\tdb $%02x" % b0)
        elif b0 == 0x00:
            L += ["\tdb $08", "\tld b, $%02x" % bank, "\tld hl, %s" % w16(a), "\tjp Bankswitch + 15"]
        elif b0 == 0x08:
            L += ["\tdb $08", "\tld b, $%02x" % bank, "\tld hl, %s" % w16(a + 1), "\tcall Bankswitch", "\tret"]
        else:
            raise SystemExit("unknown text start %s %d %02x" % (name, i + 1, b0))
    L += ["UncC%s_T%d:" % (name, no + 1), "\tdb $08", "\tcall UncPCDelivery", "\tjp TextScriptEnd"]
    L.append("UncC%s_Objects:" % name)
    L.append("\tdb " + ", ".join("$%02x" % x for x in rom[oo:oo + p]))
    L.append("\tdb %d" % (no + 1))
    for o in objs:
        L.append("\tdb " + ", ".join("$%02x" % x for x in o))
    L.append("\tdb $%02x, %d, %d, $ff, $d0, %d" % (SPRITE_SCIENTIST, SPOT[1] + 4, SPOT[0] + 4, no + 1))
    L.append("\tdb " + ", ".join("$%02x" % x for x in tail))
    return L, hp, out["MapHeaderBanks"] + mid


def build(key, inp, outp, wd):
    os.makedirs(wd, exist_ok=True)
    inp = os.path.abspath(inp)
    rom = bytearray(open(inp, "rb").read())
    out, sites, A = F.discover_all(key, rom)
    R = F.ram(key)
    assert bytes(rom[out["Bankswitch"] + 14:out["Bankswitch"] + 22]) == bytes([0xC1, 0x78, 0xE0, 0xB8, 0xEA, 0x00, 0x20, 0xC9])
    assert set(rom[BANK * 0x4000:(BANK + 1) * 0x4000]) == {0xFF}, "bank $23 not free"
    d = ["DEF %s EQU $%04x" % (n, R[n]) for n in RAMS]
    for n in ("PrintText", "Bankswitch", "Random", "CalcStats", "AddNTimes", "CopyData", "GetMonHeader"):
        d.append("DEF %s EQU $%04x" % (n, out[n]))
    for n in ("GivePokemon", "TextScriptEnd"):
        d.append("DEF %s EQU $%04x" % (n, A[n]))
    d += ["DEF wCurSpecies EQU wd0b5", "DEF wCurEnemyLevel EQU wCurEnemyLVL", "DEF PARTY_LENGTH EQU 6",
          "DEF NAME_LENGTH EQU 6", "DEF NUM_MOVES EQU 4", "DEF PARTYMON_STRUCT_LENGTH EQU 44"]
    open(wd + "/defs.inc", "w").write("\n".join(d) + "\n")
    tab = subprocess.run([sys.executable, os.path.join(HERE, "gen_table_jp.py")], capture_output=True, text=True, check=True).stdout
    os.makedirs(wd + "/data/events", exist_ok=True)
    open(wd + "/data/events/unc_pc_events.asm", "w").write(tab)
    eng = open(os.path.join(HERE, "unc_pc_events_jp.asm")).read()
    a = eng.index("IF DEF(_REV3)")
    b = eng.index("ENDC", a) + 5
    eng = eng[:a] + 'SECTION "UnNerf PC Events", ROMX[$4000], BANK[$%02x]\n' % BANK + eng[b:]
    maps, edits = [], []
    for name, mid in CENTERS:
        L, hp, bp = center(rom, out, name, mid)
        maps += L + [""]
        edits.append((name, hp, bp))
    open(wd + "/main.asm", "w").write("\n".join([
        'INCLUDE "%smacros/const.asm"' % Y, 'INCLUDE "%smacros/scripts/text.asm"' % Y,
        'INCLUDE "%sconstants/charmap.asm"' % Y, 'INCLUDE "%sconstants/pokemon_constants.asm"' % Y,
        'INCLUDE "%sconstants/move_constants.asm"' % Y, 'INCLUDE "defs.inc"', eng, ""] + maps))
    r = subprocess.run("%srgbasm -Wno-unmapped-char -o main.o main.asm && %srgblink -O '%s' -m out.map -n out.sym -o out.gb main.o"
                       % (F.RGBDS, F.RGBDS, inp), shell=True, cwd=wd, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("assemble failed:\n" + r.stdout + r.stderr)
    new = bytearray(open(wd + "/out.gb", "rb").read())
    S = F.load_sym(wd + "/out.sym")
    for name, hp, bp in edits:
        b, a = S["UncC%s_Header" % name]
        assert b == BANK
        new[hp] = a & 0xFF
        new[hp + 1] = a >> 8
        new[bp] = BANK
    g = F.gsum(new)
    new[0x14E] = g >> 8
    new[0x14F] = g & 0xFF
    changed = [i for i in range(len(new)) if new[i] != rom[i]]
    for i in changed:
        assert i // 0x4000 == BANK or i in (0x14E, 0x14F) or any(i in (hp, hp + 1, bp) for _, hp, bp in edits), hex(i)
    open(outp, "wb").write(new)
    print(key, "PCEVENTS bank $%02x" % BANK, "delivery at %02X:%04X" % S["UncPCDelivery"], hashlib.sha1(new).hexdigest())


if __name__ == "__main__":
    build(*sys.argv[1:5])
