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
UP = os.path.dirname(HERE)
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", action="append")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--out", default=os.path.join(HERE, "tables"))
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
