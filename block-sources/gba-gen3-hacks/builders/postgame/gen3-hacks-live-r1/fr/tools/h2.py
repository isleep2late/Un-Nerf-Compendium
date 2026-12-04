#!/usr/bin/env python3
"""H2 (v1.0.4 Quantization): Gen 3 FireRed-family hacks, Un-Nerf blocks as switchable, stackable add-ons.
  PIECES            battled legendaries come back after the Champion (flag list read from the hack's own map
                    scripts) + the retail FireRed choice events (all starters, both fossils, both Hitmons) where
                    the hack keeps those scripts byte for byte on a reachable map
  REMATCH           post-Champion Gym Leader / Elite Four / Champion rematches with generated teams
  FACILITY255       solo facility opponents at level 255 (with LEVEL255)
  FACILITYHACKMONS  solo facility opponents drawn from the generated hackmons pool
Every site is found in the hack (signature / bytes / map scripts), new code only in space checked free.
usage: h2.py --blocks "PIECES REMATCH FACILITY255 FACILITYHACKMONS" --out DIR hack-key...
"""
import argparse, hashlib, json, os, re, struct, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import h2lib as L  # noqa: E402
from sigs import caps  # noqa: E402

romio = caps.romio
GBA = L.GBA
H2 = L.H2
ALL = ["PIECES", "REMATCH", "FACILITY255", "FACILITYHACKMONS", "CHOICES"]
import choices_x1 as CX  # noqa: E402
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-live-r1/tools")
import livecommon as LC  # noqa: E402
# lane K3: LIVE / POOL sub-switch of REMATCH and FACILITYHACKMONS (build.sh REMATCH_MODE / FACILITYHACKMONS_MODE)
MODES = LC.modes_from_env()
CAVE_LIMIT = {"REMATCH": 0x1800, "REMATCH_TEAMS": 0x3800, "FACILITYHACKMONS": 0x3000, "FACILITY255": 0x800,
              "PIECES": 0x800, "CHOICES": 0x800}
GAME_CLEAR = 0x82C
# ---------------------------------------------------------------- REMATCH settings (edit here)
REMATCH_LADDER = [100, 100, 150, 200, 250, 255]
REMATCH_AFTER = 255
REMATCH_TEAMS = 8
REMATCH_AI_FLAGS = 0x1 | 0x2 | 0x4 | 0x8 | 0x20 | 0x100
REMATCH_TEXT = "Up for a rematch against\nmy hacked team?"
REMATCH_TEXT_COORD = "%s wants a rematch\nwith a hacked team. Accept?"
MAXLVL = 255          # none of these hacks sets its own maximum above 100; LEVEL255 decides 100 or 255 at run time
FH_TEAMS = 64
POOL = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/out/firered.facility.json"
MARKER = {"PIECES": b"IS2L-H2-PIECES\0\0", "REMATCH": b"IS2L-H2-REMATCH\0", "FACILITY255": b"IS2L-H2-FAC255\0\0",
          "FACILITYHACKMONS": b"IS2L-H2-FACHACK\0", "CHOICES": CX.MARKER}
LEGEND_NAMES = set("""Articuno Zapdos Moltres Mewtwo Mew Raikou Entei Suicune Lugia Ho-Oh Celebi Regirock Regice Registeel
Latias Latios Kyogre Groudon Rayquaza Jirachi Deoxys Uxie Mesprit Azelf Dialga Palkia Heatran Regigigas Giratina Cresselia
Phione Manaphy Darkrai Shaymin Arceus Victini Cobalion Terrakion Virizion Tornadus Thundurus Reshiram Zekrom Landorus Kyurem
Keldeo Meloetta Genesect Xerneas Yveltal Zygarde Diancie Hoopa Volcanion Type:Null Silvally Tapu Koko Tapu Lele Tapu Bulu
Tapu Fini Cosmog Cosmoem Solgaleo Lunala Nihilego Buzzwole Pheromosa Xurkitree Celesteela Kartana Guzzlord Necrozma
Magearna Marshadow Poipole Naganadel Stakataka Blacephalon Zeraora Meltan Melmetal Zacian Zamazenta Eternatus Kubfu Urshifu
Zarude Regieleki Regidrago Glastrier Spectrier Calyrex""".replace("Tapu ", "Tapu_").split())


class H2Error(Exception):
    pass


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        raise H2Error("%s\n%s" % (" ".join(cmd), r.stderr[-3000:]))
    return r.stdout


def asm_bytes(label, data, align=2):
    out = ["\t.align %d" % align, "\t.global %s" % label, "%s:" % label]
    for i in range(0, len(data), 16):
        out.append("\t.byte " + ", ".join("0x%02X" % b for b in data[i:i + 16]))
    return out


REC = struct.Struct("<HH4H6BBBBB")
EV_KEYS = ("hp", "atk", "def", "spe", "spa", "spd")


def rec_of(m):
    moves = [x["id"] for x in m["moves"]] + [0] * (4 - len(m["moves"]))
    evs = [m.get("evs", {}).get(k, 0) for k in EV_KEYS]
    ivs = set(m.get("ivs", {}).values()) or {31}
    fr = 0 if 218 in moves else 255
    return REC.pack(m["species"]["id"], (m.get("item") or {}).get("id", 0) or 0, *moves, *evs,
                    m["nature"]["id"], m["ability_natural"]["slot"], min(ivs), fr)


SPECIES_REMAP = ("ghost-grey", "vega", "odyssey")
REMAP_LOG = {}
_REMAP = {}


def _norm(x):
    return "".join(c for c in x.lower() if c.isalnum())


def species_map(hk):
    """lane Q2: the baked POOL sets name FireRed species; these hacks rename and reorder their species, so each set's
    species goes through the hack's own species-name table (tools/romdata.py, the table LIVE reads). A species the hack
    does not have becomes one of the strongest quarter of the hack's own species (base-stat total), chosen by a hash of
    the FireRed name, with ability slot 0."""
    if hk in _REMAP:
        return _REMAP[hk]
    import hashlib as _h
    sys.path.insert(0, os.path.join(os.path.dirname(H2), "tools"))
    import romdata
    prof = json.load(open(os.path.join(H2, "build", "profiles.json")))[hk]
    r = romdata.fr_rom(hk, prof["plain"])
    names = r.names["species"]
    byn = {}
    for i, n in sorted(names.items()):
        if i > 0 and n and any(r.stats(i)):
            byn.setdefault(_norm(n), i)
    ranked = sorted(set(byn.values()), key=lambda i: (-sum(r.stats(i)), i))
    strong = ranked[:max(8, len(ranked) // 4)]

    def pick(name, taken):
        h = int(_h.sha1(("%s/%s" % (hk, name)).encode()).hexdigest(), 16)
        for k in range(len(strong)):
            c = strong[(h + k) % len(strong)]
            if c not in taken:
                return c
        return strong[h % len(strong)]
    _REMAP[hk] = (byn, pick, names)
    return _REMAP[hk]


MOVE_LOG = {}
ITEM_LOG = {}
_IDMAP = {}


def id_maps(hk):
    """lane R1 (quant14): the baked POOL sets carry FireRed move and item ids; each id is checked against the hack's own
    tables (tools/romdata.py: gMoveNames, gBattleMoves, gItems through the retail literals). A move keeps its id when the
    hack names it the same; else the hack's id of that name; else the hack's damaging move of the same type, closest in
    power, of the mon's better attacking side when the hack has a physical/special split, not already in the set (lowest
    id on a tie). An item keeps its id when the name or the hold effect at that id is the same (a renamed item);
    else the hack's id of that name; else the hack's first item with the same hold effect; else no item."""
    if hk in _IDMAP:
        return _IDMAP[hk]
    sys.path.insert(0, os.path.join(os.path.dirname(H2), "tools"))
    import romdata
    from collections import Counter
    prof = json.load(open(os.path.join(H2, "build", "profiles.json")))[hk]
    r = romdata.fr_rom(hk, prof["plain"])
    r.move_table()
    rom = r.rom
    clean, funcs, syms = L.retail()

    def lit(sym):
        c = Counter()
        for n in [n for n in funcs if syms[sym] in L.retail_lits(n)]:
            v = L.hack_lit(rom, n, syms[sym])
            if v:
                c[v] += 1
        return c.most_common(1)[0][0] - GBA
    fr_mv = syms["gBattleMoves"] - GBA
    fr_it = syms["gItems"] - GBA
    hk_it = lit("gItems")
    mv_names, it_names = r.names["moves"], r.names["items"]
    mv_by = {}
    for i, n in sorted(mv_names.items()):
        mv_by.setdefault(_norm(n), i)
    it_by = {}
    for i, n in sorted(it_names.items()):
        it_by.setdefault(_norm(n), i)

    def fr_move(i):
        return {"power": clean[fr_mv + 12 * i + 1], "type": clean[fr_mv + 12 * i + 2]}

    def hold(buf, base, i):
        return buf[base + 44 * i + 18]
    _IDMAP[hk] = (r, mv_names, it_names, mv_by, it_by, fr_move, lambda i: hold(clean, fr_it, i), lambda i: hold(rom, hk_it, i))
    return _IDMAP[hk]


def remap_ids(hk, m):
    r, mv_names, it_names, mv_by, it_by, fr_move, fr_hold, hk_hold = id_maps(hk)
    m = dict(m)
    sp = m["species"]["id"]
    st = r.stats(sp) or [0] * 6
    want_cat = "Physical" if st[1] >= st[3] else "Special"
    moves, used = [], {x["id"] for x in m["moves"]}
    for x in m["moves"]:
        i, nm = x["id"], x["name"]
        if _norm(mv_names.get(i)) == _norm(nm):
            moves.append(x)
            continue
        j = mv_by.get(_norm(nm))
        how = "same name"
        if j is None:
            f = fr_move(i)
            best = None
            for k in sorted(mv_names):
                d = r.move(k)
                if not d or k in used or k == 0 or not d["power"] or d["type"] != f["type"]:
                    continue
                if d.get("cat") and d["cat"] != want_cat:
                    continue
                key = (abs(d["power"] - f["power"]), k)
                if best is None or key < best:
                    best = key
            j = best[1] if best else i
            how = "replacement: same type, closest power, %s" % want_cat if best else "kept: no replacement found"
        used.add(j)
        MOVE_LOG.setdefault(hk, []).append((i, nm, j, mv_names.get(j), how))
        moves.append({"id": j, "name": mv_names.get(j, nm), "from": nm})
    m["moves"] = moves
    it = m.get("item") or {}
    i = it.get("id") or 0
    if i:
        nm = it.get("name", "")
        if _norm(it_names.get(i)) == _norm(nm) or hk_hold(i) == fr_hold(i):
            j, how = i, "same name" if _norm(it_names.get(i)) == _norm(nm) else "renamed, same hold effect %d" % fr_hold(i)
        elif _norm(nm) in it_by:
            j, how = it_by[_norm(nm)], "same name"
        else:
            same = [k for k in sorted(it_names) if k and hk_hold(k) == fr_hold(i)] if fr_hold(i) else []
            j, how = (same[0], "same hold effect %d" % fr_hold(i)) if same else (0, "no item: the hack has none like it")
        if j != i or _norm(it_names.get(i)) != _norm(nm):
            ITEM_LOG.setdefault(hk, []).append((i, nm, j, it_names.get(j), how))
        m["item"] = {"id": j, "name": it_names.get(j, ""), "from": nm} if j else None
    return m


def remap_party(hk, party):
    if hk not in SPECIES_REMAP:
        return party
    byn, pick, names = species_map(hk)
    out, taken = [], set()
    for m in party:
        i = byn.get(_norm(m["species"]["name"]))
        m = dict(m)
        if i is None:
            i = pick(m["species"]["name"], taken)
            m["ability_natural"] = dict(m["ability_natural"], slot=0)
        m["species"] = {"id": i, "name": names[i], "from": m["species"]["name"]}
        REMAP_LOG.setdefault(hk, []).append((m["species"]["from"], i, names[i]))
        taken.add(i)
        out.append(remap_ids(hk, m))
    return out


class Block:
    def __init__(self, name):
        self.name = name
        self.defs = {}
        self.asm = []           # .rodata.blockdata lines
        self.teams_asm = []     # REMATCH team table (own region)
        self.live = False       # K3: LIVE variant (the generator blob + the hack's table in its own region, '.lg')
        self.hooks = []         # entry wraps
        self.mids = []          # mid-function stubs
        self.script_sites = []  # {"off","len","label","pre","what"}
        self.ptr_sites = []     # X1: {"off","pre","label","what"}: a 4-byte script pointer swapped
        self.info = {}


# ---------------------------------------------------------------- hooks
def entry_wrap(rom, name, target):
    """D3-style entry hook: 8/10-byte jump at the function entry, trampoline orig_<name> replays the displaced
    prologue (its bytes and pc-relative literals read from the hack)."""
    clean, funcs, syms = L.retail()
    f = funcs[name]
    A = f["addr"] & ~1
    o = A - GBA
    need = 8 if A % 4 == 0 else 10
    n, tramp = 0, []
    for ins in f["ins"]:
        if n >= need:
            break
        size = 4 if ins["m"] in ("bl", "blx") else 2
        m, ops = ins["m"], ins["o"]
        if m in ("bl", "blx", "bx") or re.match(r"^b(eq|ne|cs|cc|mi|pl|vs|vc|hi|ls|ge|lt|gt|le|al)?(\.n|\.w)?$", m):
            raise H2Error("%s: branch in the displaced prologue" % name)
        hw = struct.unpack_from("<H", rom, ins["a"] - GBA)[0]
        if hw != struct.unpack_from("<H", clean, ins["a"] - GBA)[0]:
            raise H2Error("%s: prologue differs from retail in this hack" % name)
        mm = re.match(r"(r\d), \[pc, #(\d+)\]", ops)
        if mm:
            lit = ((ins["a"] + 4) & ~3) + int(mm.group(2))
            tramp.append("\tldr %s, =0x%08X" % (mm.group(1), struct.unpack_from("<I", rom, lit - GBA)[0]))
        elif "pc" in ops:
            raise H2Error("%s: pc-relative %s %s" % (name, m, ops))
        else:
            tramp.append("\t.hword 0x%04X  @ %s %s" % (hw, m, ops))
        n += size
    return {"name": name, "addr": A, "len": n, "tramp": tramp, "target": target}


def hook_bytes(addr, target):
    if addr % 4 == 0:
        return struct.pack("<HHI", 0x4B00, 0x4718, target | 1)
    return struct.pack("<HHHI", 0x4B01, 0x4718, 0x46C0, target | 1)


# mid-function sites in CB2_InitBattleInternal right after the enemy party is built (retail and CFRU builders
# both return there). Each: address, retail bytes, displaced code (literals read from the hack), saved registers.
MID = {
    "POSTPARTY": (0x0800FF98, "10481149401801780", ["L:r0:0x0800FFDC", "L:r1:0x0800FFE0", "H:0x1840", "H:0x7801"], ""),
    "POSTPARTY2": (0x0800FFA0, "0222114301700f4c", ["H:0x2202", "H:0x4311", "H:0x7001", "L:r4:0x0800FFE4"], "r0, r1"),
    "POSTPARTY3": (0x0800FFBC, "00210a48017001b0", ["H:0x2100", "L:r0:0x0800FFE8", "H:0x7001", "H:0xB001"], ""),
}


def mid_stub(rom, site, cfunc):
    a, pre, disp, save = MID[site]
    o = a - GBA
    cur = rom[o:o + 8]
    if cur.hex() != pre[:16]:
        raise H2Error("%s: bytes %s, retail %s" % (site, cur.hex(), pre[:16]))
    body = ["\t.align 2", "\t.global stub_%s" % site, "\t.thumb_func", "stub_%s:" % site]
    if save:
        body.append("\tpush {%s}" % save)
    body.append("\tbl %s" % cfunc)
    if save:
        body.append("\tpop {%s}" % save)
    for d in disp:
        p = d.split(":")
        if p[0] == "H":
            body.append("\t.hword %s" % p[1])
        else:
            body.append("\tldr %s, =0x%08X" % (p[1], struct.unpack_from("<I", rom, int(p[2], 16) - GBA)[0]))
    body += ["\tldr r3, =0x%08X" % ((a + 8) | 1), "\tbx r3", "\t.pool"]
    return {"site": site, "addr": a, "len": 8, "pre": cur, "asm": body}


# ---------------------------------------------------------------- compile one block
def compile_block(hk, blk, regions, defs, bdir):
    d = os.path.join(bdir, hk, blk.name)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "game.h"), "w").write(
        "/* generated by h2.py */\n" + "".join("#define %s %s\n" % (k, v) for k, v in sorted({**defs, **blk.defs}.items())))
    mk = LC.MARKER_LIVE[blk.name] if blk.live else MARKER[blk.name]
    s = ["\t.syntax unified", "\t.thumb", "\t.section .marker,\"a\"",
         "\t.ascii \"%s\"" % mk.decode().replace("\0", "\\0"), "\t.section .text.hooks,\"ax\"", "\t.align 2"]
    for r in range(8):
        s += ["\t.global _call_via_r%d" % r, "\t.thumb_func", "_call_via_r%d:" % r, "\tbx r%d" % r, "\tnop"]
    for h in blk.hooks:
        s += ["\t.align 2", "\t.global orig_%s" % h["name"], "\t.thumb_func", "orig_%s:" % h["name"]] + h["tramp"] + [
            "\tpush {r0, r1}", "\tldr r0, =0x%08X" % ((h["addr"] + h["len"]) | 1), "\tstr r0, [sp, #4]", "\tpop {r0, pc}",
            "\t.pool"]
    for m in blk.mids:
        s += m["asm"]
    s += ["\t.section .rodata.blockdata,\"a\""] + blk.asm
    if blk.teams_asm:
        s += ["\t.section .teams,\"a\""] + blk.teams_asm
    if blk.live:
        s += LC.lg_asm(hk)
    open(os.path.join(d, "hooks.s"), "w").write("\n".join(s) + "\n")
    base = GBA + regions[blk.name]
    ld = "SECTIONS {\n . = 0x%08X;\n .text : { KEEP(*(.marker)) *(.text*) *(.rodata*) }\n" % base
    if blk.teams_asm:
        ld += " . = 0x%08X;\n .teams : { KEEP(*(.teams)) }\n" % (GBA + regions["REMATCH_TEAMS"])
    if blk.live:
        ld += " . = 0x%08X;\n .lg : { KEEP(*(.lg)) }\n" % (GBA + regions[blk.name + "_LG"])
    ld += " .bad : { *(.data*) *(.bss*) *(COMMON) }\n /DISCARD/ : { *(.comment) *(.ARM.attributes) *(.note*) }\n}\n"
    open(os.path.join(d, "link.ld"), "w").write(ld)
    bdef = {"PIECES": "BLOCK_PIECES", "REMATCH": "BLOCK_REMATCH", "FACILITY255": "BLOCK_F255", "FACILITYHACKMONS": "BLOCK_FH"}[blk.name]
    extra = ["-D" + x for x in blk.info.get("cdefs", [])] + (["-DLIVE", "-fno-tree-loop-distribute-patterns"] if blk.live else [])
    run(["arm-none-eabi-gcc", "-c", "-mthumb", "-mcpu=arm7tdmi", "-Os", "-ffreestanding", "-fno-builtin", "-nostdlib",
         "-fno-common", "-fno-pic", "-Wall", "-Werror", "-Wno-unused-function", "-D" + bdef] + extra +
        ["-I", d, os.path.join(H2, "src", "blocks_h2.c"), "-o", os.path.join(d, "blocks.o")])
    run(["arm-none-eabi-as", "-mthumb", "-mcpu=arm7tdmi", os.path.join(d, "hooks.s"), "-o", os.path.join(d, "hooks.o")])
    run(["arm-none-eabi-ld", "-T", os.path.join(d, "link.ld"), "-o", os.path.join(d, "block.elf"),
         os.path.join(d, "blocks.o"), os.path.join(d, "hooks.o")])
    for line in run(["arm-none-eabi-objdump", "-h", os.path.join(d, "block.elf")]).splitlines():
        p = line.split()
        if len(p) > 3 and p[1] == ".bad" and int(p[2], 16):
            raise H2Error("%s %s: writable data in the block" % (hk, blk.name))
    out = {}
    for sec in (".text", ".teams") if blk.teams_asm else (".text", ".lg") if blk.live else (".text",):
        fn = os.path.join(d, "block%s.bin" % sec)
        run(["arm-none-eabi-objcopy", "-O", "binary", "-j", sec, os.path.join(d, "block.elf"), fn])
        out[sec] = open(fn, "rb").read()
    syms = {}
    for line in run(["arm-none-eabi-nm", os.path.join(d, "block.elf")]).splitlines():
        p = line.split()
        if len(p) == 3:
            syms[p[2]] = int(p[0], 16)
    open(os.path.join(d, "block.dis"), "w").write(run(["arm-none-eabi-objdump", "-d", "-j", ".text", os.path.join(d, "block.elf")]))
    return base, out, syms


def common_defs(p, rom):
    c = {}
    for n in ("CreateMonWithNature", "SetMonData", "CalculateMonStats", "SetMonMoveSlot", "ZeroEnemyPartyMons",
              "Random", "VarGet", "VarSet", "FlagGet", "FlagClear"):
        a = p["funcs"][n]["addr"]
        if a is None:
            raise H2Error("%s: %s not callable" % (p["key"], n))
        c["A_" + n] = a + "u"
    c["A_GetMonData"] = p["funcs"]["GetMonData2"]["addr"] + "u"
    for k, v in p["ram"].items():
        c["A_" + k] = v + "u"
    c["L255_SITE"] = "0x%08Xu" % (GBA + int(p["l255_detect"]["rom"], 16))
    c["L255_POST"] = "0x%02X" % bytes.fromhex(p["l255_detect"]["post"])[0]
    c["GAME_CLEAR"] = "0x%X" % GAME_CLEAR
    c["AI_FLAGS_PTR"] = "(*(volatile u32 *)(*(volatile u32 *)(*(volatile u32 *)A_gBattleResources + 0x14) + 0x0C))"
    return c


# ---------------------------------------------------------------- script helpers
def jump_targets(rom, maps):
    """every script address some script or map event points at (to keep displaced entry bytes un-entered)."""
    t = set()
    for g, n, k, e, s in L.every_script(rom, maps):
        t.add(s)
        for o, op, b in L.disasm_script(rom, s, limit=1500):
            if b and op in L.JUMPS:
                p = struct.unpack_from("<I", b, L.JUMPS[op])[0]
                if L.isptr(p, rom):
                    t.add(p - GBA)
            if b and op == 0x5C and b[1] in L.TB_CONT:
                p = struct.unpack_from("<I", b, L.TB_CONT[b[1]])[0]
                if L.isptr(p, rom):
                    t.add(p - GBA)
    return t


def displace(rom, entry, targets, need=5):
    o, n = entry, 0
    while n < need:
        ln = L.cmd_len(rom, o)
        if ln is None:
            raise H2Error("unknown command 0x%02X at 0x%X" % (rom[o], o))
        if rom[o] in (0x02, 0x03, 0x05, 0x08, 0x0C, 0x0D) and n + ln < need:
            raise H2Error("script at 0x%X ends inside the displaced bytes" % entry)
        o += ln
        n += ln
    for t in targets:
        if entry < t < entry + n:
            raise H2Error("a script enters 0x%X inside the displaced bytes at 0x%X" % (t, entry))
    return n


DEFEAT_AT = {0: 10, 1: 10, 2: 10, 3: 6, 4: 10, 5: 10, 6: 10, 7: 10, 8: 10, 9: 10, 13: 10, 14: 10, 15: 6}


def first_tb(rom, entry):
    for o, op, b in sorted(L.disasm_script(rom, entry, limit=800)):
        if b and op == 0x5C and b[1] in DEFEAT_AT:
            return o, b
    return None, None


# ---------------------------------------------------------------- PIECES
def legend_flags(rom, maps, R):
    nm = L.species_names(rom)
    flags, rows = set(), []
    for g, n, h in maps:
        if (g, n) not in R:
            continue
        try:
            ev = L.map_events(rom, h)
        except struct.error:
            continue
        for obj in ev["objects"]:
            if not obj["script"] or obj["flag"] < 0x20 or obj["flag"] >= 0x800:   # temp flags reset by themselves
                continue
            why = None
            for o, op, b in L.disasm_script(rom, obj["script"], limit=600):
                if not b:
                    continue
                if op == 0x25 and struct.unpack_from("<H", b, 1)[0] == 312:
                    why = why or "special StartLegendaryBattle"
                if op == 0xB6:
                    sp = struct.unpack_from("<H", b, 1)[0]
                    name = nm(sp).replace(" ", "")
                    if name in LEGEND_NAMES or name.replace("_", "") in LEGEND_NAMES:
                        why = "setwildbattle %s" % nm(sp)
            if why:
                flags.add(obj["flag"])
                rows.append({"map": [g, n], "object": obj["i"], "flag": "0x%03X" % obj["flag"], "why": why})
    return sorted(flags), rows


def choices_groups(rom, maps, R, p, base):
    """retail FireRed F19 choice events (gen3-choices) where the hack runs those scripts unchanged."""
    sys.path.insert(0, os.path.join(L.PG, "gen3-choices"))
    import choices as C
    cfg = dict(C.GAMES["fr"])
    S = C.nm(cfg["elf"])
    K = C.consts(cfg, C.HEADERS["frlg"], C.NAMES["frlg"])
    clean = L.rd(cfg["clean"])
    labs = {"starters": ["PalletTown_ProfessorOaksLab_EventScript_LastPokeBall", "PalletTown_ProfessorOaksLab_EventScript_RivalTakesStarter"],
            "mtmoon": ["MtMoon_B2F_EventScript_DomeFossil", "MtMoon_B2F_EventScript_HelixFossil"],
            "cinnabar": ["CinnabarIsland_PokemonLab_ExperimentRoom_EventScript_CheckRevivedHelix"],
            "dojo": ["SaffronCity_Dojo_EventScript_HitmonleeBall", "SaffronCity_Dojo_EventScript_HitmonchanBall"]}
    used = {}
    for g, n, k, e, s in L.every_script(rom, maps):
        if (g, n) not in R:
            continue
        offs = {o for o, op, b in L.disasm_script(rom, s, limit=1500)}
        for grp, ls in labs.items():
            if S[ls[0]] - GBA in offs:
                used.setdefault(grp, set()).add((g, n))
    cfg["cave"] = base
    D = C.defs_frlg(cfg, clean, S)
    D["PG_FOSSIL_RESUME"] = 29
    cave, CS = C.assemble(cfg, D, os.path.join(H2, "build", p["key"], "choices"))
    # every retail symbol the cave code uses must hold the retail bytes in the hack
    und = run(["arm-none-eabi-nm", "-u", os.path.join(H2, "build", p["key"], "choices", "fr", "choices.o")]
              if os.path.exists(os.path.join(H2, "build", p["key"], "choices", "fr", "choices.o")) else
              ["arm-none-eabi-nm", "-u", os.path.join(H2, "build", p["key"], "choices", "choices.o")])
    ext = [l.split()[-1] for l in und.splitlines() if l.strip()]
    def group_of(x):
        if x.startswith("PalletTown") or x in ("EventScript_RestorePrevTextColor", "Text_GiveNicknameToThisMon",
                                               "EventScript_GetGiftMonPartySlot", "EventScript_ChangePokemonNickname",
                                               "EventScript_NameReceivedBoxMon", "EventScript_TransferredToPC",
                                               "EventScript_NoMoreRoomForPokemon"):
            return "starters"
        if x.startswith("MtMoon") or x == "EventScript_BagIsFull":
            return "mtmoon"
        if x.startswith("Cinnabar"):
            return "cinnabar"
        return "other"

    bad_ext, text_notes = {}, []
    for x in ext:
        if x not in S or S[x] < GBA:
            continue
        o = S[x] - GBA
        if rom[o:o + 24] == clean[o:o + 24]:
            continue
        if "_Text_" in x or x.startswith("Text_"):
            if 0xFF in rom[o:o + 255]:
                text_notes.append(x)
                continue
        bad_ext.setdefault(group_of(x), []).append(x)
    groups, sites, notes = [], [], []
    for grp in ("starters", "mtmoon", "cinnabar", "dojo"):
        if grp not in used:
            notes.append("%s: the hack does not run the retail script on any reachable map" % grp)
            continue
        P = C.Sites(rom)
        try:
            if grp == "starters":
                s = S["PalletTown_ProfessorOaksLab_EventScript_LastPokeBall"] - GBA
                C.expect(rom, s, b"\x0f\x00", "LastPokeBall")
                P.put(s, C.goto(CS["PgCh_ExtraStarter"]), "Oak's lab: LastPokeBall -> PgCh_ExtraStarter (retail F19)")
                s = S["PalletTown_ProfessorOaksLab_EventScript_RivalTakesStarter"] - GBA
                at = C.find_one(rom, s, 0x30, b"\x53" + C.u16(K["VAR_TEMP_4"]), "RivalTakesStarter removeobject")
                P.put(at, b"\x00\x00\x00", "Oak's lab: the rival's ball stays (retail F19)")
            elif grp == "mtmoon":
                ids = {nmx: struct.unpack_from("<H", rom, S[lab] - GBA + 22)[0] for nmx, lab in
                       (("DOME", "MtMoon_B2F_EventScript_DomeFossil"), ("HELIX", "MtMoon_B2F_EventScript_HelixFossil"))}
                for nmx, other, lab, cv in (("DOME", "HELIX", "MtMoon_B2F_EventScript_DomeFossil", "PgCh_DomeFossil"),
                                            ("HELIX", "DOME", "MtMoon_B2F_EventScript_HelixFossil", "PgCh_HelixFossil")):
                    s = S[lab] - GBA
                    C.expect(rom, s, clean[s:s + 29], lab)
                    P.put(s + 21, C.goto(CS[cv]) + b"\x00" * 3, "Mt. Moon B2F %s -> %s (retail F19)" % (nmx, cv))
                    at = C.find_one(rom, s + 29, 0x50, b"\x53" + C.u16(ids[other]), lab + " removeobject other")
                    P.put(at, b"\x00\x00\x00", "Mt. Moon B2F %s: Miguel's fossil stays (retail F19)" % nmx)
            elif grp == "cinnabar":
                s = S["CinnabarIsland_PokemonLab_ExperimentRoom_EventScript_CheckRevivedHelix"] - GBA
                C.expect(rom, s, clean[s:s + 15], "CheckRevivedHelix")
                P.put(s + 9, C.goto(CS["PgCh_RevivedHelix"]) + b"\x00", "Cinnabar Lab: both fossils revived (retail F19)")
            else:
                for lab in ("SaffronCity_Dojo_EventScript_HitmonleeBall", "SaffronCity_Dojo_EventScript_HitmonchanBall"):
                    s = S[lab] - GBA
                    C.expect(rom, s, clean[s:s + 11], lab)
                    P.put(s + 2, b"\x00" * 9, "Saffron Dojo: the other ball stays takeable (retail F19)")
        except SystemExit as e:
            notes.append("%s: the hack changed this event (%s)" % (grp, str(e)[:120]))
            continue
        if bad_ext.get(grp) or bad_ext.get("other"):
            notes.append("%s: scripts the retail choice code calls differ in this hack (%s); left out" %
                         (grp, ", ".join((bad_ext.get(grp, []) + bad_ext.get("other", []))[:4])))
            continue
        groups.append(grp)
        sites += P.list
    if text_notes and groups:
        notes.append("texts reworded by the hack at the retail addresses, shown as the hack has them: %s" % ", ".join(text_notes[:6]))
    return groups, sites, cave if groups else b"", notes


def build_pieces(hk, p, rom, maps, R, regions):
    blk = Block("PIECES")
    flags, rows = legend_flags(rom, maps, R)
    blk.hooks = [entry_wrap(rom, "ClearTempFieldEventData", "pc_ClearTempFieldEventData")]
    blk.asm += asm_bytes("pc_flags", struct.pack("<%dH" % (len(flags) + 1), *(flags + [0xFFFF])), 1)
    base = GBA + regions["PIECES"] + 0x400
    groups, csites, cave, notes = choices_groups(rom, maps, R, p, base)
    blk.info = {"legend_flags": rows, "choice_groups": groups, "choice_notes": notes, "choice_sites": csites,
                "choice_cave": (base, cave)}
    return blk


# ---------------------------------------------------------------- REMATCH
def build_rematch(hk, p, rom, maps, teams_json):
    blk = Block("REMATCH")
    blk.live = MODES["REMATCH"] == "LIVE"
    leaders = teams_json["leaders"]
    if len(leaders) > 31:
        raise H2Error("too many leaders")
    vars_ = [int(v, 16) for v in p["free_vars"]]
    ncnt = (len(leaders) + 4) // 5
    if len(vars_) < 2 + ncnt:
        raise H2Error("not enough free vars")
    vctl, vtid, cvars = vars_[0], vars_[1], vars_[2:2 + ncnt]
    blk.defs.update({"RM_LEADERS": len(leaders), "RM_TEAMS": REMATCH_TEAMS, "RM_VCTL": "0x%04X" % vctl,
                     "RM_VTID": "0x%04X" % vtid, "RM_AI_FLAGS": "0x%Xu" % REMATCH_AI_FLAGS, "RM_MAXLVL": MAXLVL})
    blk.hooks = [entry_wrap(rom, "BattleAI_SetupAIData", "rm_BattleAI_SetupAIData")]
    blk.mids = [mid_stub(rom, "POSTPARTY", "rm_post_party")]
    targets = jump_targets(rom, maps)
    teams, slots, scripts, rows, themes = b"", [], [], [], []
    for i, ld in enumerate(leaders):
        for t in ld["teams"][:REMATCH_TEAMS]:
            if len(t["party"]) != 6:
                raise H2Error("%s team size" % ld["key"])
            teams += b"".join(rec_of(m) for m in (t["party"] if blk.live else remap_party(hk, t["party"])))
        th = ld["theme_types"][0]["name"] if isinstance(ld["theme_types"], list) and ld["theme_types"] else None
        themes.append(LC.theme_id(hk, th) if th else 0xFF)
        slots += [i // 5, (i % 5) * 3]
        hk_ = ld["hack"]
        tm = hk_.get("tm")
        give = ["\t.byte 0x1A; .2byte 0x8000, %d" % tm, "\t.byte 0x1A; .2byte 0x8001, 1", "\t.byte 0x09, 0x00"] if tm else []
        sites_done = []
        if ld["role"].startswith("gym"):
            for k, entry in enumerate(hk_["entries"]):
                n = displace(rom, entry, targets)
                tbo, tb = first_tb(rom, entry)
                if tb is None:
                    raise H2Error("%s: no trainerbattle in its talk script" % ld["name"])
                tids = hk_["tids"]
                tid = tids[1] if len(tids) == 3 and hk.startswith("unbound") else tids[0]
                defeat = struct.unpack_from("<I", tb, DEFEAT_AT[tb[1]])[0]
                lab = "rm_s%d_%d" % (i, k)
                orig = rom[entry:entry + n]
                scripts += ["\t.align 2", "%s:" % lab,
                            "\t.byte 0x2B; .2byte 0x%04X" % GAME_CLEAR, "\t.byte 0x06, 0x00; .4byte %s_d" % lab,
                            "\t.byte 0x6A, 0x5A",
                            "\t.byte 0x0F, 0x00; .4byte rm_text_q; .byte 0x09, 0x05",
                            "\t.byte 0x21; .2byte 0x800D, 0x0000", "\t.byte 0x06, 0x01; .4byte %s_n" % lab,
                            "\t.byte 0x68", "\t.byte 0x16; .2byte 0x8004, %d" % i, "\t.byte 0x23; .4byte rm_begin",
                            "\t.byte 0x5C, 0x03; .2byte %d, 0; .4byte 0x%08X" % (tid, defeat),
                            "\t.byte 0x23; .4byte rm_won"] + give + [
                            "\t.byte 0x6C, 0x02",
                            "%s_n:" % lab, "\t.byte 0x23; .4byte rm_clear", "\t.byte 0x68",
                            "%s_d:" % lab, "\t.byte " + ", ".join("0x%02X" % b for b in orig),
                            "\t.byte 0x05; .4byte 0x%08X" % (GBA + entry + n)]
                blk.script_sites.append({"off": entry, "len": n, "label": lab, "pre": orig,
                                         "what": "%s talk script 0x%X -> rematch wrapper (tid %d)" % (ld["name"], GBA + entry, tid)})
                sites_done.append("0x%07X" % entry)
        else:
            for k, so in enumerate(hk_["sites"]):
                t = rom[so + 1]
                if rom[so] != 0x5C or t not in (0, 3, 9, 13, 15):
                    raise H2Error("%s: league site 0x%X type %d" % (ld["name"], so, t))
                ln = L.TB_LEN[t]
                orig = rom[so:so + ln]
                lab = "rm_s%d_%d" % (i, k)
                scripts += ["\t.align 2", "%s:" % lab,
                            "\t.byte 0x2B; .2byte 0x%04X" % GAME_CLEAR, "\t.byte 0x06, 0x00; .4byte %s_d" % lab,
                            "\t.byte 0x0F, 0x00; .4byte rm_text_q; .byte 0x09, 0x05",
                            "\t.byte 0x21; .2byte 0x800D, 0x0000", "\t.byte 0x06, 0x01; .4byte %s_n" % lab,
                            "\t.byte 0x68", "\t.byte 0x16; .2byte 0x8004, %d" % i, "\t.byte 0x23; .4byte rm_begin",
                            "\t.byte " + ", ".join("0x%02X" % b for b in orig),
                            "\t.byte 0x23; .4byte rm_won",
                            "\t.byte 0x05; .4byte 0x%08X" % (GBA + so + ln),
                            "%s_n:" % lab, "\t.byte 0x23; .4byte rm_clear", "\t.byte 0x68",
                            "%s_d:" % lab, "\t.byte " + ", ".join("0x%02X" % b for b in orig),
                            "\t.byte 0x05; .4byte 0x%08X" % (GBA + so + ln)]
                blk.script_sites.append({"off": so, "len": ln, "label": lab, "pre": orig,
                                         "what": "%s trainerbattle 0x%X -> rematch wrapper (league goes on as won)" % (ld["name"], GBA + so)})
                sites_done.append("0x%07X" % so)
        if hk_.get("coord"):
            # X1: a leader met through a step trigger (Odyssey Kozuki, Kitt). The trigger script's entry is wrapped:
            # after game clear and with the leader's badge, stepping there asks for the hacked-team rematch (the
            # leader's own no-intro trainerbattle, the hacked team built by REMATCH); No or before that: the hack's
            # own trigger script, unchanged.
            cs = hk_["coord"]
            entry = cs["entry"]
            tb = bytes.fromhex(cs["tb_hex"])
            if rom[cs["tb_off"]:cs["tb_off"] + len(tb)] != tb or tb[0] != 0x5C or tb[1] != 3:
                raise H2Error("%s: trainerbattle at 0x%X moved" % (ld["name"], cs["tb_off"]))
            n = displace(rom, entry, targets)
            orig = rom[entry:entry + n]
            lab = "rm_c%d" % i
            scripts += ["\t.align 2", "%s:" % lab,
                        "\t.byte 0x2B; .2byte 0x%04X" % GAME_CLEAR, "\t.byte 0x06, 0x00; .4byte %s_d" % lab,
                        "\t.byte 0x2B; .2byte 0x%04X" % cs["badge_flag"], "\t.byte 0x06, 0x00; .4byte %s_d" % lab,
                        "\t.byte 0x69",
                        "\t.byte 0x0F, 0x00; .4byte %s_t; .byte 0x09, 0x05" % lab,
                        "\t.byte 0x21; .2byte 0x800D, 0x0000", "\t.byte 0x06, 0x01; .4byte %s_n" % lab,
                        "\t.byte 0x68", "\t.byte 0x16; .2byte 0x8004, %d" % i, "\t.byte 0x23; .4byte rm_begin",
                        "\t.byte " + ", ".join("0x%02X" % b for b in tb),
                        "\t.byte 0x23; .4byte rm_won"] + give + [
                        "\t.byte 0x6B, 0x02",
                        "%s_n:" % lab, "\t.byte 0x23; .4byte rm_clear", "\t.byte 0x68, 0x6B",
                        "%s_d:" % lab, "\t.byte " + ", ".join("0x%02X" % b for b in orig),
                        "\t.byte 0x05; .4byte 0x%08X" % (GBA + entry + n)]
            scripts += asm_bytes(lab + "_t", L.gencode(REMATCH_TEXT_COORD % ld["name"]), 0)
            blk.script_sites.append({"off": entry, "len": n, "label": lab, "pre": orig,
                                     "what": "%s step trigger 0x%X -> rematch wrapper (tid %d)" % (ld["name"], GBA + entry, cs["tid"])})
            sites_done.append("0x%07X" % entry)
        rows.append({"key": ld["key"], "name": ld["name"], "role": ld["role"], "tm_item": tm, "sites": sites_done,
                     "theme": [t["name"] for t in ld["theme_types"]] if isinstance(ld["theme_types"], list) else "mixed",
                     "counter": {"var": "0x%04X" % cvars[i // 5], "shift": (i % 5) * 3}})
    ladder = REMATCH_LADDER + [REMATCH_AFTER]
    if blk.live:
        blk.asm += asm_bytes("rm_theme", bytes(themes), 0)
    else:
        blk.teams_asm = asm_bytes("rm_teams", teams, 2)
    blk.asm += asm_bytes("rm_ladder", struct.pack("<%dH" % len(ladder), *ladder), 1)
    blk.asm += asm_bytes("rm_slot", bytes(slots), 0)
    blk.asm += asm_bytes("rm_cvars", struct.pack("<%dH" % len(cvars), *cvars), 1)
    blk.asm += asm_bytes("rm_text_q", L.gencode(REMATCH_TEXT), 0)
    blk.asm += scripts
    blk.info = {"leaders": rows, "vars": {"control": "0x%04X" % vctl, "trainer": "0x%04X" % vtid,
                                          "counters": ["0x%04X" % v for v in cvars]},
                "ladder": REMATCH_LADDER, "after": REMATCH_AFTER, "teams_per_leader": REMATCH_TEAMS,
                "ai_flags": "0x%X" % REMATCH_AI_FLAGS, "team_table_bytes": len(teams)}
    if blk.live:
        for r_, t_ in zip(rows, themes):
            r_["theme_type_id"] = t_
        blk.info.pop("teams_per_leader")
        blk.info.pop("team_table_bytes")
        blk.info["mode"] = "LIVE"
        blk.info["live_model"] = ("LIVE: the team is generated in the game when the rematch battle starts (after the "
                                  "hack's own party builder returns): the livegen blob over the hack's own table "
                                  "(gen3-hacks-live/tables/%s.lgt), team mode, theme = the leader's type (0xFF mixed for "
                                  "the Champion), size 6, seed Random() << 16 | Random(); built through the hack's own "
                                  "CreateMonWithNature / SetMonData / SetMonMoveSlot at the ladder level" % hk)
    return blk


# ---------------------------------------------------------------- facilities
FACILITY = {"unbound": "cfru", "unbound-za": "cfru", "radical-red": "tt", "ghost-grey": "tt"}
NO_FACILITY = {
    "gaia": "Gaia has no battle facility: no script calls the Trainer Tower, and no Battle Tower or Frontier exists",
    "odyssey": "Odyssey has no reachable battle facility: the retail Trainer Tower scripts are still in the ROM but no "
               "warp, connection or fly point leads to them (static map graph)",
    "vega": "Vega has no reachable battle facility: the retail Trainer Tower scripts are still in the ROM but no warp, "
            "connection or fly point leads to them (static map graph)",
}


def build_f255(hk, p, rom):
    blk = Block("FACILITY255")
    if FACILITY[hk] == "tt":
        blk.hooks = [entry_wrap(rom, "GetPartyMaxLevel", "f255_GetPartyMaxLevel")]
        blk.info = {"cdefs": ["FAC_TT"], "facility": "Trainer Tower"}
    else:
        blk.mids = [mid_stub(rom, "POSTPARTY2", "f255_post_party")]
        blk.info = {"cdefs": ["FAC_CFRU"], "facility": "CFRU Battle Frontier (Battle Tower, Battle Sands, Battle Circus, solo)"}
    return blk


def build_fh(hk, p, rom, pool_json):
    blk = Block("FACILITYHACKMONS")
    if MODES["FACILITYHACKMONS"] == "LIVE":
        blk.live = True
        if FACILITY[hk] == "tt":
            blk.hooks = [entry_wrap(rom, "BuildEnemyParty", "fh_BuildEnemyParty")]
            blk.info = {"cdefs": ["FAC_TT"], "facility": "Trainer Tower", "mode": "LIVE",
                        "live_model": "LIVE: after the hack's BuildEnemyParty, the floor's opponents are generated at "
                                      "battle start (team mode, mixed; double floors one call of two, so two species)"}
        else:
            blk.mids = [mid_stub(rom, "POSTPARTY3", "fh_post_party")]
            blk.info = {"cdefs": ["FAC_CFRU"], "facility": "CFRU Battle Frontier (solo)", "mode": "LIVE",
                        "live_model": "LIVE: after the hack's frontier party build, every opponent is a set generated "
                                      "at battle start (facility mode, item clause, one call for the team) at the "
                                      "level the hack gave it"}
        return blk
    pool = [remap_party(hk, [m])[0] for m in pool_json["pool"]]
    blk.defs["FH_POOL"] = len(pool)
    blk.asm += asm_bytes("fh_pool", b"".join(rec_of(m) for m in pool), 2)
    if FACILITY[hk] == "tt":
        fac = [f for f in pool_json["facilities"] if f["key"] == "trainer_tower"][0]
        teams = [t["pool_indices"][:3] for t in fac["teams"]][:FH_TEAMS]
        blk.defs["FH_TEAMS"] = len(teams)
        blk.asm += asm_bytes("fh_teams", b"".join(struct.pack("<3H", *t) for t in teams), 1)
        blk.hooks = [entry_wrap(rom, "BuildEnemyParty", "fh_BuildEnemyParty")]
        blk.info = {"cdefs": ["FAC_TT"], "facility": "Trainer Tower", "pool": len(pool), "teams": len(teams)}
    else:
        blk.mids = [mid_stub(rom, "POSTPARTY3", "fh_post_party")]
        blk.info = {"cdefs": ["FAC_CFRU"], "facility": "CFRU Battle Frontier (solo)", "pool": len(pool)}
    return blk


# ---------------------------------------------------------------- finish: sites of one block
def finish(hk, p, rom, blk, regions, defs, bdir):
    base, out, syms = compile_block(hk, blk, regions, defs, bdir)
    text = out[".text"]
    sites = [{"off": base - GBA, "pre": b"\xff" * len(text), "post": text, "what": "%s region (code, data, scripts)" % blk.name,
              "func": "region"}]
    lim = {"REMATCH": 0x1800, "FACILITYHACKMONS": 0x3000, "FACILITY255": 0x800, "PIECES": 0x400}[blk.name]
    if len(text) > lim:
        raise H2Error("%s %s: %d bytes, region holds %d" % (hk, blk.name, len(text), lim))
    if ".lg" in out:
        if not LC.lg_check(hk, out[".lg"]):
            raise H2Error("%s %s: .lg is not the blob + table" % (hk, blk.name))
        sites.append({"off": regions[blk.name + "_LG"], "pre": b"\xff" * len(out[".lg"]), "post": out[".lg"],
                      "what": "%s LIVE: livegen blob + the hack's table" % blk.name, "func": "region"})
    if ".teams" in out:
        if len(out[".teams"]) > 0x3800:
            raise H2Error("team table too big")
        sites.append({"off": regions["REMATCH_TEAMS"], "pre": b"\xff" * len(out[".teams"]), "post": out[".teams"],
                      "what": "REMATCH team table", "func": "region"})
    for h in blk.hooks:
        tgt = syms[h["target"]]
        o = h["addr"] - GBA
        post = hook_bytes(h["addr"], tgt)
        sites.append({"off": o, "pre": bytes(rom[o:o + len(post)]), "post": post, "what": "%s entry -> %s" % (h["name"], h["target"]),
                      "func": "hook"})
    for m in blk.mids:
        o = m["addr"] - GBA
        post = hook_bytes(m["addr"], syms["stub_" + m["site"]])
        sites.append({"off": o, "pre": m["pre"], "post": post, "what": "CB2_InitBattleInternal %s (after the enemy party is "
                      "built) -> stub_%s" % (m["site"], m["site"]), "func": "hook"})
    for s in blk.script_sites:
        post = b"\x05" + struct.pack("<I", syms[s["label"]])
        sites.append({"off": s["off"], "pre": s["pre"][:5], "post": post, "what": s["what"], "func": "script"})
    for s in blk.ptr_sites:
        sites.append({"off": s["off"], "pre": s["pre"], "post": struct.pack("<I", syms[s["label"]]), "what": s["what"],
                      "func": "script"})
    if blk.name == "PIECES" and blk.info["choice_groups"]:
        cb, cave = blk.info["choice_cave"]
        if cb - GBA + len(cave) > regions["PIECES"] + 0x800:
            raise H2Error("choices cave too big")
        sites.append({"off": cb - GBA, "pre": b"\xff" * len(cave), "post": cave, "what": "retail F19 choices code", "func": "region"})
        for s in blk.info["choice_sites"]:
            sites.append({"off": int(s["rom"], 16), "pre": bytes.fromhex(s["pre"]), "post": bytes.fromhex(s["post"]),
                          "what": s["what"], "func": "script"})
    for s in sites:
        cur = bytes(rom[s["off"]:s["off"] + len(s["pre"])])
        if cur != s["pre"]:
            raise H2Error("%s %s: pre-image at 0x%X (%s)" % (hk, blk.name, s["off"], s["what"]))
    sites.sort(key=lambda s: s["off"])
    for a, b in zip(sites, sites[1:]):
        if a["off"] + len(a["post"]) > b["off"]:
            raise H2Error("%s %s: sites overlap at 0x%X" % (hk, blk.name, b["off"]))
    blk.syms = syms
    return sites


def apply(rom, sites):
    r = bytearray(rom)
    for s in sites:
        r[s["off"]:s["off"] + len(s["post"])] = s["post"]
    return bytes(r)


def build_hack(hk, blocks_on, bdir):
    prof = json.load(open(os.path.join(H2, "build", "profiles.json")))[hk]
    rom = L.rd(prof["plain"])
    if sha1(rom) != prof["plainSha1"]:
        raise H2Error("%s: plain SHA-1 mismatch" % hk)
    regions = {k: int(v, 16) for k, v in prof["caves"].items()}
    if any(MODES[b] == "LIVE" for b in LC.LIVE_BLOCKS if b in blocks_on):
        un = L.rd(prof["unnerf"])
        avoid = [(o, o + CAVE_LIMIT.get(k, 0x4000)) for k, o in regions.items()]
        r8 = os.path.join(L.PG, "gen3-hacks-r8b", "out", "hacks", hk, "addons")
        for f in sorted(os.listdir(r8)):
            if f.endswith(".ips"):
                avoid += LC.ips_ranges(os.path.join(r8, f))
        for b in LC.LIVE_BLOCKS:
            o = LC.find_region([rom, un], LC.lg_size(hk), avoid, hk)
            regions[b + "_LG"] = o
            avoid.append((o - 0x1000, o + LC.lg_size(hk) + 0x1000))
    maps = L.all_maps(rom, L.map_groups(rom))
    R = L.reachable(rom, maps, (4, 1))
    defs = common_defs(prof, rom)
    res, notes, skipped = {}, [], {}
    for b in ALL:
        if b not in blocks_on:
            continue
        if b in ("FACILITY255", "FACILITYHACKMONS") and hk not in FACILITY:
            skipped[b] = NO_FACILITY[hk]
            continue
        if b == "CHOICES":
            sites, info = CX.build(hk, rom, maps, jump_targets(rom, maps), int(prof["free_vars"][-1], 16),
                                   GBA + regions["CHOICES"], 0x800)
            for s in sites:
                if bytes(rom[s["off"]:s["off"] + len(s["pre"])]) != s["pre"]:
                    raise H2Error("%s CHOICES: pre-image at 0x%X (%s)" % (hk, s["off"], s["what"]))
            ss = sorted(sites, key=lambda s: s["off"])
            for x, y in zip(ss, ss[1:]):
                if x["off"] + len(x["post"]) > y["off"]:
                    raise H2Error("%s CHOICES: sites overlap at 0x%X" % (hk, y["off"]))
            info["marker"] = {"rom": "0x%07X" % regions[b], "hex": MARKER[b].hex()}
            res[b] = {"sites": ss, "info": info}
            continue
        if b == "PIECES":
            blk = build_pieces(hk, prof, rom, maps, R, regions)
        elif b == "REMATCH":
            blk = build_rematch(hk, prof, rom, maps, json.load(open(os.path.join(H2, "out", "teams", hk + ".json"))))
        elif b == "FACILITY255":
            blk = build_f255(hk, prof, rom)
        else:
            blk = build_fh(hk, prof, rom, json.load(open(POOL)))
        sites = finish(hk, prof, rom, blk, regions, defs, bdir)
        info = {k: v for k, v in blk.info.items() if k not in ("choice_sites", "choice_cave", "cdefs")}
        info["marker"] = {"rom": "0x%07X" % regions[b], "hex": (LC.MARKER_LIVE[b] if blk.live else MARKER[b]).hex()}
        if blk.live:
            info["lg_region"] = "0x%07X (+0x%X: livegen.bin + tables/%s.lgt)" % (regions[b + "_LG"], LC.lg_size(hk), hk)
        info["hooks"] = ["%s 0x%08X -> 0x%08X" % (h["name"], h["addr"], blk.syms[h["target"]]) for h in blk.hooks] + \
                        ["%s 0x%08X -> 0x%08X" % (m["site"], m["addr"], blk.syms["stub_" + m["site"]]) for m in blk.mids]
        res[b] = {"sites": sites, "info": info}
    return prof, rom, res, skipped


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--blocks", default=" ".join(ALL))
    ap.add_argument("--out", required=True)
    ap.add_argument("--rematch-mode", default=MODES["REMATCH"], choices=["LIVE", "POOL"])
    ap.add_argument("--fh-mode", default=MODES["FACILITYHACKMONS"], choices=["LIVE", "POOL"])
    ap.add_argument("hacks", nargs="+")
    a = ap.parse_args(argv)
    MODES["REMATCH"], MODES["FACILITYHACKMONS"] = a.rematch_mode, a.fh_mode
    on = a.blocks.split()
    for hk in a.hacks:
        prof, rom, res, skipped = build_hack(hk, on, os.path.join(H2, "build"))
        full = apply(rom, [s for b in res for s in res[b]["sites"]])
        od = os.path.join(a.out, hk)
        os.makedirs(od, exist_ok=True)
        caps.wr(os.path.join(od, "%s.gba" % hk), full)
        rep = {"hack": hk, "blocks": list(res), "skipped": skipped, "sha1": sha1(full),
               "info": {b: res[b]["info"] for b in res}}
        caps.wr(os.path.join(od, "build.json"), (json.dumps(rep, indent=1, default=str) + "\n").encode())
        print("%-12s blocks %-45s sha1 %s skipped %s" % (hk, "+".join(res) or "none", sha1(full)[:12], list(skipped)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
