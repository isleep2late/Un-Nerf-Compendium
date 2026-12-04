#!/usr/bin/env python3
"""gen_tables.py: per-game tables for the in-game (live) team generator (SPEC.md section 3).

Reads the same data the build-time generator reads (../data/showdown-<dex>.json through
rematch_teams.load_context, ../idtables.py for the game's own ids, facility_pools.la_context for
Legends: Arceus) and the same PsyMew lists (../psymew_copy/romhack_team.py: BAD_MOVES via _move_ok,
WEAKENING_MOVES, HP_SCALED_MOVES, STATUS_FILL, GENERAL_ITEMS, TYPE_ITEMS, PHYSICAL/SPECIAL_ABILITIES,
BAD_ABILITIES, the species score). Writes for each game:
  tables/<game>.lgt   compact little-endian blob (the one format read by livegen.c, livegen.asm, livegen.lua)
  tables/<game>.h     the same blob as a C const array (lg_table_<game>)
  tables/<game>.names.json  index -> name/id lists for the host tests (not shipped)
Nothing here talks to a network or a model API.

Usage: python3 gen_tables.py [--game g ...] [--all] [--out tables]
"""
import argparse
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# lane K4 copy: the shared generator folder is read (never written); tables go where the caller says
LGDIR = os.path.abspath(os.path.join(HERE, "..", "..", "..", "rematch", "livegen"))
UP = os.path.dirname(LGDIR)
ROM_SRC = {}   # set by rom_source(): build the tables from a hack ROM's own data (see the end of this file)
sys.path.insert(0, os.path.join(UP, "psymew_copy"))
sys.path.insert(0, os.path.join(UP, "multibot_copy"))
sys.path.insert(0, UP)

import romhack_data  # noqa: E402
import romhack_team as PT  # noqa: E402
import rematch_teams as RT  # noqa: E402
import idtables  # noqa: E402
import rosters  # noqa: E402

MAGIC = b"LGT1"
SP_REC = 28
MV_REC = 6
TOP_PER_TYPECAT = 6          # damaging moves kept per (type, category), best mr first
ROLE = {"PHYS": 0, "SPEC": 1, "WALL": 2, "GLUE": 3}
# status classes: 1 physical setup, 2 special setup, 3 recovery, 4 status infliction, 5 other
STATUS_CLASS = {
    "swordsdance": 1, "dragondance": 1, "bulkup": 1, "shellsmash": 1, "sharpen": 1, "meditate": 1,
    "nastyplot": 2, "calmmind": 2, "quiverdance": 2, "growth": 2,
    "recover": 3, "softboiled": 3, "roost": 3, "slackoff": 3, "moonlight": 3, "morningsun": 3, "synthesis": 3,
    "milkdrink": 3, "rest": 3,
    "thunderwave": 4, "toxic": 4, "willowisp": 4, "sleeppowder": 4, "spore": 4, "hypnosis": 4, "leechseed": 4,
}
GAMES = list(rosters.GAMES) + ["legendsarceus"]
# flags byte
F_ITEMS, F_ABIL, F_FREEAB, F_NATURE, F_TERA, F_AVS, F_LA, F_GEN1 = 1, 2, 4, 8, 16, 32, 64, 128


# The Showdown gen9 snapshot gives Vessel, Tablets and Beads of Ruin the same num (284). The game's own ids
# (PKHeX Ability enum: GoodasGold 283, VesselofRuin 284, SwordofRuin 285, TabletsofRuin 286, BeadsofRuin 287)
# are used instead, by name (check_livegen.py finding, 2026-12-02).
RUIN_IDS = {"vesselofruin": 284, "swordofruin": 285, "tabletsofruin": 286, "beadsofruin": 287}


def ab_id(ids, ab):
    if ab is not None and ids.gen >= 9 and ab.get("id") in RUIN_IDS:
        return RUIN_IDS[ab["id"]]
    return ids.ability_id(ab)


def to_id(s):
    return romhack_data.to_id(s)


def game_info(game):
    if game == "legendsarceus":
        return 8, "legendsarceus"
    gen, dex, _ = rosters.GAMES[game]
    return gen, dex


def load(game):
    if ROM_SRC:
        return rom_load(game)
    gen, dex = game_info(game)
    if game == "legendsarceus":
        import facility_pools as FP
        ctx = FP.la_context()
        ids = idtables.for_game(9, "scarlet")
    else:
        ctx = RT.load_context(dex, gen)
        ids = idtables.for_game(gen, game)
    return gen, dex, ctx, ids


def species_score10(e):
    return int(round(PT._species_score(e) * 10))


def role_of_stats(st):
    off = max(st["atk"], st["spa"])
    bulk3 = st["hp"] + st["def"] + st["spd"]
    if bulk3 > 3 * (off + 10):
        return "WALL"
    if bulk3 >= 3 * (off - 10):
        return "GLUE"
    return "PHYS" if st["atk"] >= st["spa"] else "SPEC"


def move_mr(m):
    v = m["power"] * min(m["accuracy"], 100.0) / 100.0
    if m["id"] in PT.WEAKENING_MOVES:
        v *= 0.85
    if m["id"] in PT.HP_SCALED_MOVES:
        v *= 0.6
    if m["priority"] > 0:
        v *= 1.1
    if m["priority"] < 0:
        v *= 0.7
    return max(1, min(255, int(round(v))))


def build(game):
    gen, dex, ctx, ids = load(game)
    la = game == "legendsarceus"
    lgpe = dex == "gen7letsgo"
    snap = ctx["snap"]
    types = list(ctx["types"])
    tix = {t: i for i, t in enumerate(types)}
    hack = RT.Hack(ctx["dex_id"], gen, [], ctx)
    flags = 0
    if ctx["hack_items"]:
        flags |= F_ITEMS
    if ctx["hack_abilities"]:
        flags |= F_ABIL
        if gen >= 4:
            flags |= F_FREEAB
    if gen >= 3:
        flags |= F_NATURE
    if gen == 9:
        flags |= F_TERA
    if lgpe:
        flags |= F_AVS
    if la:
        flags |= F_LA
    if gen == 1:
        flags |= F_GEN1
    iv = 15 if gen <= 2 else 31
    ev = 65535 if gen <= 2 else (10 if la else 200 if lgpe else 255 if gen <= 5 else 252)

    # ── species: fully evolved, rating order ──
    sp = []
    for e in ctx["species"].values():
        if not e["fully_evolved"]:
            continue
        if gen == 3 and e["abilities"] and all(to_id(a) in PT.BAD_ABILITIES for a in e["abilities"]):
            continue  # PsyMew's Gen 3 hackmons filter (drops Shedinja)
        if any(e["stats"][k] <= 0 for k in RT.STAT_KEYS):
            continue
        sp.append(e)
    sp.sort(key=lambda e: (-species_score10(e), e["num"], e["id"]))
    sp_names = []
    sp_blob = b""
    for e in sp:
        s = snap["species"][e["id"]]
        st = e["stats"]
        if la:
            gid = e["num"]
        else:
            gid = ids.species_id(s)
        assert gid is not None, (game, e["id"])
        t1 = tix[e["types"][0]]
        t2 = tix[e["types"][1]] if len(e["types"]) > 1 else 0xFF
        rating = species_score10(e)
        assert 0 <= rating < 65536
        role = role_of_stats(st)
        rb = ROLE[role] | (0x80 if max(st["atk"], st["spa"]) >= PT.MIN_OFFENSE else 0)
        nat = []
        for phys in (True, False):
            if flags & F_ABIL:
                slot, name = RT.natural_ability(ctx, e, phys)
                ab = snap["abilities"].get(to_id(name)) if name else None
                nat.append(({"0": 0, "1": 1, "H": 2}[slot], ab_id(ids, ab)) if ab else (0xFF, 0))
            else:
                nat.append((0xFF, 0))
        own = [0, 0, 0]
        if gen == 3 and flags & F_ABIL:
            names = [a for a in e["abilities"] if to_id(a) in ctx["hack_abilities"]]
            good = [a for a in names if to_id(a) not in PT.BAD_ABILITIES] or names
            for j, a in enumerate(good[:3]):
                own[j] = ab_id(ids, snap["abilities"][to_id(a)])
        form = e.get("form", 0) if la else 0
        sp_blob += struct.pack("<HBB6BHBBHBBH3HH", gid, t1, t2, st["hp"], st["atk"], st["def"], st["spa"],
                               st["spd"], st["spe"], rating, rb, form, nat[0][1], nat[0][0], nat[1][0],
                               nat[1][1], own[0], own[1], own[2], e["num"])
        sp_names.append({"key": e["id"], "name": s["name"], "id": gid, "num": e["num"], "form": form,
                         "role": role})
    assert len(sp_blob) == SP_REC * len(sp)

    # ── moves ──
    dmg = []
    for k, m in ctx["hack_moves"].items():
        if PT._move_ok(hack, m):
            cat = hack.category(m)
            dmg.append((m, 0 if cat == "Physical" else 1, move_mr(m)))
    keep = []
    for t in types:
        for c in (0, 1):
            grp = sorted([x for x in dmg if x[0]["type"] == t and x[1] == c], key=lambda x: (-x[2], x[0]["num"]))
            keep += grp[:TOP_PER_TYPECAT]
    status = []
    for k in PT.STATUS_FILL:
        if k in ctx["hack_moves"] and k not in [s[0]["id"] for s in status]:
            cls = STATUS_CLASS.get(k, 5)
            if gen == 1 and k == "amnesia":
                cls = 2  # Gen 1 Amnesia raises Special (both attack and defence)
            status.append((ctx["hack_moves"][k], 2, cls))
    mv_names = []
    mv_blob = b""
    for m, c, r in keep + status:
        if "rom_id" in m:
            gid = m["rom_id"]          # from-ROM source: the hack's own move number
        else:
            mm = snap["moves"][m["id"]]
            gid = mm["num"] if la else ids.move_id(mm)
        assert gid is not None, (game, m["id"])
        mv_blob += struct.pack("<HBBBB", gid, tix[m["type"]], c, r, 0)
        mv_names.append({"key": m["id"], "name": m["name"], "id": gid, "type": m["type"], "cat": c, "mr": r})
    nd = len(keep)

    # ── type chart: chart[atk*n+def] = Showdown damageTaken code (0 1x, 1 2x, 2 0.5x, 3 0x) ──
    n = len(types)
    chart = bytes(ctx["chart"][d].get(a, 0) for a in types for d in types)
    se = b""
    for a in types:
        mask = 0
        for j, d in enumerate(types):
            if ctx["chart"][d].get(a, 0) == 1:
                mask |= 1 << j
        se += struct.pack("<I", mask)
    typeid = bytes(ids.type_id(t) if not la else idtables.GEN6_TYPES.index(t) for t in types)

    # ── items ──
    it_blob = b""
    it_names = {}
    if flags & F_ITEMS:
        avail = [k for k in PT.GENERAL_ITEMS if k in ctx["hack_items"]]
        head = [k for k in avail if k in PT.GENERAL_ITEMS[:3]]
        tail = [k for k in avail if k not in PT.GENERAL_ITEMS[:3]]
        comb = head + tail
        av = comb.index("assaultvest") if "assaultvest" in comb else 0xFF

        def iid(k):
            v = ids.item_id(snap["items"][k])
            assert v, (game, k)
            it_names[v] = snap["items"][k]["name"]
            return v
        it_blob = struct.pack("<BBBB", len(head), len(tail), av, 0)
        it_blob += b"".join(struct.pack("<H", iid(k)) for k in comb)
        for t in types:
            lst = [k for k in PT.TYPE_ITEMS.get(t, []) if k in ctx["hack_items"]][:2]
            lst = [iid(k) for k in lst] + [0, 0]
            it_blob += struct.pack("<HH", lst[0], lst[1])
    ab_blob = b""
    ab_names = {}
    if flags & F_FREEAB:
        ph = [a for a in PT.PHYSICAL_ABILITIES if a in ctx["hack_abilities"]][:3]
        spl = [a for a in PT.SPECIAL_ABILITIES if a in ctx["hack_abilities"]][:3]
        ab_blob = struct.pack("<BB", len(ph), len(spl))
        for a in ph + spl:
            v = ab_id(ids, snap["abilities"][a])
            ab_names[v] = snap["abilities"][a]["name"]
            ab_blob += struct.pack("<H", v)
    if flags & F_ABIL:
        for e in sp:
            for phys in (True, False):
                _s, name = RT.natural_ability(ctx, e, phys)
                if name:
                    ab = snap["abilities"][to_id(name)]
                    ab_names[ab_id(ids, ab)] = ab["name"]
            if gen == 3:
                for a in e["abilities"]:
                    if to_id(a) in ctx["hack_abilities"]:
                        ab = snap["abilities"][to_id(a)]
                        ab_names[ab_id(ids, ab)] = ab["name"]
    ex_blob = b""
    if gen == 1:
        keys = [x["key"] for x in sp_names]
        riv = RT.GEN1_RIVAL_SPRITES["yellow" if game == "yellow" else "red"]
        ex_blob = struct.pack("<HHB", keys.index("mewtwo"), keys.index("mew"), len(riv))
        ex_blob += b"".join(struct.pack("<H", keys.index(r)) for r in riv)

    # ── assemble ──
    HDR = 40
    parts = [sp_blob, mv_blob, chart, se, typeid, it_blob, ab_blob, ex_blob]
    offs = []
    pos = HDR
    for p in parts:
        if pos & 1:
            pos += 1
        offs.append(pos)
        pos += len(p)
    hdr = MAGIC + struct.pack("<BBBBHHHH", gen, flags, n, iv, ev, len(sp), len(keep) + len(status), nd)
    hdr += struct.pack("<8H", *offs)
    hdr += b"\0" * (HDR - len(hdr))
    blob = bytearray(hdr)
    for o, p in zip(offs, parts):
        blob += b"\0" * (o - len(blob))
        blob += p
    assert len(blob) < 65536
    if gen <= 2:
        # livegen.asm keeps species/move indices and Gen 2 item ids in one byte
        assert len(sp) < 255 and len(keep) + len(status) < 255, game
        assert all(int(k) < 256 for k in it_names), game
        assert all(x["id"] < 256 for x in sp_names) and all(x["id"] < 256 for x in mv_names), game
    names ={"game": game, "gen": gen, "dex": dex, "types": types, "typeid": list(typeid), "species": sp_names,
             "moves": mv_names, "n_dmg": nd, "items": {str(k): v for k, v in it_names.items()},
             "abilities": {str(k): v for k, v in ab_names.items()},
             "sizes": {"species": len(sp_blob), "moves": len(mv_blob), "chart": len(chart) + len(se) + len(typeid),
                       "items": len(it_blob), "abilities": len(ab_blob), "extra": len(ex_blob), "header": HDR,
                       "total": len(blob)}}
    return bytes(blob), names


def write(game, out):
    blob, names = build(game)
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, game + ".lgt"), "wb").write(blob)
    with open(os.path.join(out, game + ".h"), "w") as f:
        f.write("/* generated by gen_tables.py: live team generator tables for %s (%d bytes) */\n" % (game, len(blob)))
        f.write("static const unsigned char lg_table_%s[%d] __attribute__((aligned(4))) = {\n" % (game, len(blob)))
        for i in range(0, len(blob), 16):
            f.write("  " + ",".join("0x%02x" % b for b in blob[i:i + 16]) + ",\n")
        f.write("};\n")
    json.dump(names, open(os.path.join(out, game + ".names.json"), "w"), indent=0)
    return blob, names


# ───────────────────────────── lane K4: from-ROM source for Gen 4-5 hacks ─────────────────────────────
# The hacks change base stats, types, abilities, evolutions, move data (and replace moves outright: FRP move 66
# Submission is Play Rough there) and add the Fairy type (FRP: type 9, the old ???; Redux: type 17). So the table is
# built from the hack ROM itself: the Showdown snapshot only supplies names/ids of species, abilities and items, and
# move metadata (flags) looked up by the hack's own move NAME (gen9 snapshot for moves newer than the base game).
PG = os.path.abspath(os.path.join(HERE, "..", ".."))
G4 = dict(personal="poketool/personal/pl_personal.narc", waza="poketool/waza/pl_waza_tbl.narc",
          evo="poketool/personal/evo.narc", msg="msgdata/pl_msg.narc", move_names=647)
G5 = dict(personal="a/0/1/6", waza="a/0/2/1", evo="a/0/1/9", msg="a/0/0/2", move_names=403)
STRUGGLE = 165


class IdsRom:
    """idtables.Gen with the hack's own type numbering (adds Fairy where the hack has it)."""
    def __init__(self, ids, types):
        self._ids, self.types = ids, dict(types)

    def type_id(self, name):
        return self.types.get(name)

    def __getattr__(self, k):
        return getattr(self._ids, k)


def rom_source(rom_bytes, gen):
    """Select the from-ROM source for the next build(): rom_bytes = the hack ROM to be patched (its own data)."""
    ROM_SRC.clear()
    ROM_SRC.update(rom=bytes(rom_bytes), gen=gen)


def _rom_g4(d):
    sys.path.insert(0, os.path.join(PG, "blocks7-gen4", "tools"))
    sys.path.insert(0, os.path.join(PG, "e2-gen45", "gen4"))
    sys.path.insert(0, os.path.join(PG, "caps-gen4"))
    from g4lib import fnt_id, read_file, Narc, msg_decode, charmap
    import blocks_gen4 as B7
    d = bytearray(d)
    f = lambda p: Narc(read_file(d, fnt_id(d, p))).files
    rc = {v: k for k, v in charmap().items()}
    names = ["".join(rc.get(c, "?") for c in cs if c != 0xFFFF) for cs in msg_decode(f(G4["msg"])[G4["move_names"]])[1]]
    P, W, E = f(G4["personal"]), f(G4["waza"]), f(G4["evo"])
    m = B7.C6.load(d, "ov16")
    chart, where = _chart_g4(bytes(m["data"]), m["ram"])
    moves = {}
    for i, w in enumerate(W):
        if len(w) < 11:
            continue
        cat = {0: "Physical", 1: "Special", 2: "Status"}[w[2]]
        acc = w[5] or 100                      # 0 = never misses
        moves[i] = dict(cat=cat, power=w[3], type=w[4], acc=acc, prio=struct.unpack("b", w[10:11])[0])
    pers = {i: dict(stats=(p[0], p[1], p[2], p[4], p[5], p[3]), types=(p[6], p[7]), abil=[p[0x16], p[0x17]])
            for i, p in enumerate(P) if len(p) >= 0x18}
    evo = {i: [struct.unpack_from("<HHH", e, 6 * k) for k in range(7)] for i, e in enumerate(E) if len(e) >= 42}
    return names, moves, pers, evo, chart, where


def _chart_g4(D, ram):
    """Retail Platinum: triplets (atk, def, x10: 0/5/20) to 0xFF, FE FE = Foresight split. FRP: the same pairs as two-byte
    entries to FF FF, then (after an FF FF pad) one nibble per pair, high nibble first (0 = 0x, 1 = 0.5x, 2 = 1x,
    4 = 2x), to an F nibble. Found by the first entries (Normal->Rock, Normal->Steel) and checked: every pair has
    a value, and the type ids are 0-17."""
    out, where = {}, None
    o = D.find(bytes([0, 5, 5, 0, 8, 5]))
    if o >= 0:
        q = o
        while D[q] != 0xFF:
            a, b, x = D[q:q + 3]
            if (a, b) != (0xFE, 0xFE):
                out[(a, b)] = {0: 0.0, 5: 0.5, 20: 2.0, 10: 1.0}[x]
            q += 3
        return out, "ov16 0x%08X triplets (%d)" % (ram + o, len(out))
    o = D.find(bytes([0, 5, 0, 8, 10, 10, 10, 11]))
    assert o >= 0 and D.find(bytes([0, 5, 0, 8, 10, 10, 10, 11]), o + 1) < 0, "type chart not found"
    pairs, q = [], o
    while D[q:q + 2] != b"\xff\xff":
        pairs.append((D[q], D[q + 1]))
        q += 2
    q += 2
    while D[q:q + 2] != b"\xff\xff":
        assert D[q] == 0
        q += 1
    q += 2
    nib = []
    while True:
        hi, lo = D[q] >> 4, D[q] & 15
        if hi == 15:
            break
        nib.append(hi)
        if lo == 15:
            break
        nib.append(lo)
        q += 1
    assert len(nib) == len(pairs), (len(nib), len(pairs))
    for (a, b), n in zip(pairs, nib):
        if (a, b) == (0xFE, 0xFE):
            continue
        assert a <= 17 and b <= 17 and n in (0, 1, 2, 4), (a, b, n)
        out[(a, b)] = {0: 0.0, 1: 0.5, 2: 1.0, 4: 2.0}[n]
    return out, "ov16 0x%08X pairs + nibbles (%d)" % (ram + o, len(out))


def _rom_g5(d):
    sys.path.insert(0, os.path.join(PG, "gen5", "bcaps"))
    sys.path.insert(0, os.path.join(PG, "e2-gen45", "gen5"))
    from gen5_postgame import Rom, narc_parse
    import caps as C6
    import blocks_gen5 as B5
    rom = Rom(bytearray(d))
    f = lambda p: narc_parse(rom.file(p))[0]
    names = ["".join(chr(c) for c in cs if c < 0xFFFF) for cs, _u in B5.text_decode(f(G5["msg"])[G5["move_names"]])]
    P, W, E = f(G5["personal"]), f(G5["waza"]), f(G5["evo"])
    moves = {}
    for i, w in enumerate(W):
        if len(w) < 7:
            continue
        cat = {0: "Status", 1: "Physical", 2: "Special"}[w[2]]
        acc = 100 if w[4] > 100 else w[4]      # 101 = never misses
        moves[i] = dict(cat=cat, power=w[3], type=w[0], acc=acc, prio=struct.unpack("b", w[6:7])[0])
    pers = {i: dict(stats=(p[0], p[1], p[2], p[4], p[5], p[3]), types=(p[6], p[7]), abil=[p[0x18], p[0x19], p[0x1A]])
            for i, p in enumerate(P) if len(p) >= 0x1B}
    evo = {i: [struct.unpack_from("<HHH", e, 6 * k) for k in range(7)] for i, e in enumerate(E) if len(e) >= 42}
    ntypes = 18 if max(m["type"] for m in moves.values()) == 17 else 17
    c = C6.Caps(rom, os.path.join(PG, "gen5", "bcaps", "blz"))
    v = c.ov[167]
    D = bytes(v["data"])
    row0 = bytes([4, 4, 4, 4, 4, 2, 4, 0, 2] + [4] * (ntypes - 9))
    hits = [i for i in range(len(D) - ntypes * ntypes) if D[i:i + ntypes] == row0
            and set(D[i:i + ntypes * ntypes]) <= {0, 2, 4, 8}]
    assert len(hits) == 1, ("ov167 type chart", ntypes, len(hits))
    o = hits[0]
    chart = {}
    for a in range(ntypes):
        for b in range(ntypes):
            x = D[o + a * ntypes + b]
            if x != 4:
                chart[(a, b)] = {0: 0.0, 2: 0.5, 8: 2.0}[x]
    return names, moves, pers, evo, chart, "ov167 0x%08X %dx%d matrix" % (v["ram"] + o, ntypes, ntypes)


def rom_load(game):
    """load() for the from-ROM source: the retail context for the base game, with every species, move and type-chart
    fact replaced by the hack ROM's own data."""
    import copy
    gen, dex = game_info(game)
    assert gen in (4, 5) and ROM_SRC["gen"] == gen
    ctx = copy.deepcopy(RT.load_context(dex, gen))
    ids0 = idtables.for_game(gen, game)
    names, moves, pers, evo, chart, where = (_rom_g4 if gen == 4 else _rom_g5)(ROM_SRC["rom"])
    snap = ctx["snap"]
    g9 = json.load(open(os.path.join(UP, "data", "showdown-gen9.json")))
    # types: the game's numbering; Fairy where the hack uses it (FRP 9 = the old ???, Redux 17)
    tmap = dict(ids0.types)
    fairy = 9 if gen == 4 else 17
    used = {t for p in pers.values() for t in p["types"]} | {m["type"] for m in moves.values()}
    if fairy in used:
        tmap["Fairy"] = fairy
    types = [t for t in idtables.GEN6_TYPES if t in tmap]
    byid = {v: k for k, v in tmap.items()}
    ctx["types"] = types
    mult = {}
    for (a, b), x in chart.items():
        if a in byid and b in byid:
            mult[(byid[a], byid[b])] = x
    code = {1.0: 0, 2.0: 1, 0.5: 2, 0.0: 3}
    ctx["chart"] = {dt: {at: code[mult.get((at, dt), 1.0)] for at in types} for dt in types}
    # species: the hack's stats, types, abilities and evolutions
    abname = {}
    for k in ctx["hack_abilities"]:
        abname[ab_id(ids0, snap["abilities"][k])] = snap["abilities"][k]["name"]
    nums = {e["num"] for e in ctx["species"].values()}
    rep = dict(source="ROM", chart=where, types=types, species_changed=0, moves_renamed=[], moves_unknown=[],
               moves_dup=[])
    for k, e in ctx["species"].items():
        p = pers[e["num"]]
        st = dict(zip(("hp", "atk", "def", "spa", "spd", "spe"), p["stats"]))
        tps = [byid[p["types"][0]]] + ([byid[p["types"][1]]] if p["types"][1] != p["types"][0] else [])
        slots = {}
        for sk, a in zip(("0", "1", "H"), p["abil"]):
            if a and a in abname and abname[a] not in slots.values():
                slots[sk] = abname[a]
        fe = not any(m and t and t in nums for m, _x, t in evo.get(e["num"], []))
        new = dict(stats=st, bst=sum(st.values()), types=tps, abilities=list(slots.values()), ability_slots=slots,
                   fully_evolved=fe)
        if any(e.get(x) != v for x, v in new.items()):
            rep["species_changed"] += 1
        e.update(new)
    # moves: every move the ROM has, under its ROM name (old spellings fall back to the snapshot move of that number)
    bynum = {m["num"]: kk for kk, m in snap["moves"].items()}
    hm = {}
    for i, m in sorted(moves.items()):
        if i == 0 or i == STRUGGLE or i >= len(names) or m["type"] not in byid:
            continue
        key = to_id(names[i])
        src = snap["moves"].get(key) or g9["moves"].get(key)
        if src is None:
            key = bynum.get(i)
            if key is None:
                rep["moves_unknown"].append((i, names[i]))
                continue
            src = snap["moves"][key]
        elif src["num"] != i:
            rep["moves_renamed"].append((i, names[i]))
        if key in hm:
            rep["moves_dup"].append((i, names[i]))
            continue
        if key not in romhack_data.META["moves"]:
            romhack_data.META["moves"][key] = {"flags": src.get("flags") or {}, "heal": src.get("heal")}
        power = m["power"] if m["power"] > 1 else 0      # 0/1 = variable power (Showdown basePower 0)
        hm[key] = {"id": key, "name": names[i], "num": i, "rom_id": i, "category": m["cat"], "power": power,
                   "accuracy": float(m["acc"]), "type": byid[m["type"]], "priority": m["prio"]}
    ctx["hack_moves"] = hm
    rep["moves"] = len(hm)
    ROM_SRC["report"] = rep
    return gen, dex, ctx, IdsRom(ids0, tmap)


def build_rom(game, rom_bytes, gen):
    """Table blob + names for a hack ROM (game = the base game's roster key: platinum, black2, white2)."""
    rom_source(rom_bytes, gen)
    try:
        blob, names = build(game)
        names["rom_report"] = ROM_SRC["report"]
    finally:
        ROM_SRC.clear()
    return blob, names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", action="append")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    games = GAMES if a.all else (a.game or [])
    for g in games:
        blob, names = write(g, a.out)
        s = names["sizes"]
        print("%-16s gen %d  %5d bytes  species %3d  moves %3d (dmg %3d)  items %3d  abil %2d" % (
            g, names["gen"], len(blob), len(names["species"]), len(names["moves"]), names["n_dmg"], s["items"],
            s["abilities"]))


if __name__ == "__main__":
    main()
