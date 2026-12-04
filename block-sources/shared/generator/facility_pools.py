#!/usr/bin/env python3
"""facility-pools: offline, deterministic hackmons pools for the UNC FACILITYHACKMONS / FACILITY255 blocks,
the Scarlet/Violet Academy Ace Tournament teams, and Tera types for the SV rematch tables.

It never changes rematch_teams.py or the out/<game>.json files it wrote; it imports rematch_teams and reuses its
PsyMew/MultiBot code paths (load_context, Hack, make_set, shape_mon, mixed_team). New outputs:
  out/<game>.facility.json     every game with a solo battle facility (Gens 2-8 and Legends: Arceus)
  out/<game>.tournament.json   scarlet, violet: Academy Ace Tournament entrants, N teams of six with tera_type
  out/<game>.tera.json         scarlet, violet: a tera_type for every member of out/<game>.json (rematch teams)

Usage:
  python3 facility_pools.py --all [--pool 300] [--teams 64] [--tournament-teams 8] [--seed is2l-unc-facility-v1]
  python3 facility_pools.py --game emerald --pool 500 --seed my-seed
No network, no hosted model, no Showdown process.
"""
import argparse
import hashlib
import json
import os
import random
import re
import struct
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rematch_teams as RT  # noqa: E402
import romhack_data  # noqa: E402
import romhack_team  # noqa: E402
import idtables  # noqa: E402
import rosters  # noqa: E402

TOOL_VERSION = "1.0"
DEFAULT_SEED = "is2l-unc-facility-v1"
PKHEX = os.path.join(HERE, "src", "pkhex")
STAT_KEYS = RT.STAT_KEYS


def F(key, name, modes, data="pool", note="", verify=False, team_size=None):
    return {"key": key, "name": name, "modes": modes, "data_model": data,
            "team_size": team_size or modes.get("single") or max(modes.values()), "verify": verify, "note": note}


# Solo battle facilities per game (multi/link modes are left out on purpose: the owner's ruling covers solo play).
# modes: Pokemon per side in each solo mode. data_model "pool": the game draws sets from a pool (the trainer has a
# list of allowed set indexes); "per_trainer": each trainer has a fixed party in the game data.
_TOWER34 = {"single": 3, "double": 4}
FAC_CRYSTAL = [F("battle_tower", "Battle Tower", {"single": 3},
                 note="pokecrystal data/battle_tower: BattleTowerMons grouped by level band; a trainer draws 3")]
FAC_RS = [F("battle_tower", "Battle Tower", {"single": 3, "double": 4},
            note="pokeruby battle tower: trainer + set pool by level 50 / open level")]
FAC_E = [
    F("battle_tower", "Battle Tower", dict(_TOWER34), note="gFrontierMons pool, per-trainer monSet index lists"),
    F("battle_dome", "Battle Dome", {"single": 3}, note="tourney trainers draw from gFrontierMons"),
    F("battle_palace", "Battle Palace", dict(_TOWER34), note="gFrontierMons"),
    F("battle_arena", "Battle Arena", {"single": 3}, note="gFrontierMons"),
    F("battle_factory", "Battle Factory", dict(_TOWER34),
      note="rental and opponent sets come from gFrontierMons (the player's rentals stay retail unless the lane "
           "also swaps them; the owner's words name the opponents)"),
    F("battle_pike", "Battle Pike", {"single": 3}, note="trainer rooms draw gFrontierMons; wild rooms use "
                                                        "gBattlePikeWildMons (single sets: use the pool)"),
    F("battle_pyramid", "Battle Pyramid", {"single": 3}, note="trainers draw gFrontierMons; wild floors use "
                                                              "gBattlePyramidWildMons (single sets: use the pool)"),
]
FAC_FRLG = [F("trainer_tower", "Trainer Tower", {"single": 3, "double": 2, "knockout": 1}, data="per_trainer",
              verify=True, note="sTrainerTowerTrainers: fixed parties per floor; slot counts per mode are the "
                                "lead's knowledge, the lane takes the first k members the floor's trainer has")]
FAC_DP = [F("battle_tower", "Battle Tower", dict(_TOWER34), note="bttower pokemon pool, per-trainer set lists")]
FAC_PTHGSS = [
    F("battle_tower", "Battle Tower", dict(_TOWER34), note="frontier set pool, per-trainer set lists"),
    F("battle_factory", "Battle Factory", dict(_TOWER34), note="rental/opponent sets from the factory pool"),
    F("battle_arcade", "Battle Arcade", dict(_TOWER34), note="frontier set pool"),
    F("battle_castle", "Battle Castle", dict(_TOWER34), note="frontier set pool"),
    F("battle_hall", "Battle Hall", {"single": 1, "double": 2},
      note="one opponent set per battle; retail draws by type and rank, hackmons mode draws any pool set"),
]
FAC_BW = [F("battle_subway", "Battle Subway", {"single": 3, "double": 4, "super_single": 3, "super_double": 4},
            note="subway set pool, per-trainer set lists")]
FAC_B2W2 = FAC_BW + [F("pwt", "Pokemon World Tournament", {"single": 6, "double": 6, "triple": 6, "rotation": 6},
                       data="per_trainer", verify=True, team_size=6,
                       note="PWT is solo (the player against one trainer per round); trainers have fixed parties of "
                            "up to 6 by tournament; slot counts are the lead's knowledge")]
FAC_XYORAS = [F("battle_maison", "Battle Maison", {"single": 3, "double": 4, "triple": 6, "rotation": 4},
                note="maison set pool, per-trainer set lists")]
FAC_SM = [F("battle_tree", "Battle Tree", dict(_TOWER34), note="tree set pool, per-trainer set lists")]
FAC_SWSH = [
    F("battle_tower", "Battle Tower", dict(_TOWER34), note="tower set pool, per-trainer set lists"),
    F("restricted_sparring", "Restricted Sparring (Isle of Armor)", {"single": 3}, verify=True,
      note="Master Dojo type-restricted solo battles; retail opponents share the player's chosen type, hackmons "
           "mode draws any pool set (the lane may filter the pool by the chosen type)"),
]
FAC_BDSP = [F("battle_tower", "Battle Tower", dict(_TOWER34), note="tower set pool, per-trainer set lists")]
FAC_LA = [F("eternal_battle_reverie", "Eternal Battle Reverie", {"single": 6}, data="per_trainer", verify=True,
            team_size=6, note="Reverie opponents (Wardens, nobles' trainers, Volo and the like) have fixed parties; "
                              "the lane takes the first k members the opponent has. Restrictions on the player's "
                              "party are read by the Reverie lane, not here")]

FACILITIES = {
    "crystal": FAC_CRYSTAL, "ruby": FAC_RS, "sapphire": FAC_RS, "emerald": FAC_E,
    "firered": FAC_FRLG, "leafgreen": FAC_FRLG, "diamond": FAC_DP, "pearl": FAC_DP,
    "platinum": FAC_PTHGSS, "heartgold": FAC_PTHGSS, "soulsilver": FAC_PTHGSS,
    "black": FAC_BW, "white": FAC_BW, "black2": FAC_B2W2, "white2": FAC_B2W2,
    "x": FAC_XYORAS, "y": FAC_XYORAS, "omegaruby": FAC_XYORAS, "alphasapphire": FAC_XYORAS,
    "sun": FAC_SM, "moon": FAC_SM, "ultrasun": FAC_SM, "ultramoon": FAC_SM,
    "sword": FAC_SWSH, "shield": FAC_SWSH, "brilliantdiamond": FAC_BDSP, "shiningpearl": FAC_BDSP,
    "legendsarceus": FAC_LA,
}
NO_FACILITY = {
    "red/blue/yellow": "Gen 1 has no battle facility; its Champion rematch plays that role (REMATCH block)",
    "gold/silver": "the Battle Tower is new in Crystal",
    "letsgopikachu/letsgoeevee": "no battle facility (Master Trainers are one-off, not a facility)",
    "scarlet/violet": "no battle tower; the Academy Ace Tournament is the Gen 9 facility (out/<game>.tournament.json)",
    "legendsza": "no solo battle facility covered here",
}

# Academy Ace Tournament entrants (Serebii's Academy Ace Tournament page, read 2026-12-02; Bulbapedia refused the
# fetch). The roster is the same in Scarlet and Violet. Nemona and Clavell have one table per starter variant in
# the game data, and the post-Terapagos (Indigo Disk) versions are separate trainer entries; every variant of an
# entrant uses the same generated table. Trainer ids are not public in that source: trainer_ref is null, the lane
# resolves them from the game's trainer data.
TOURNAMENT = [
    ("nemona", "Nemona", "champion/rival"), ("arven", "Arven", "rival"), ("penny", "Penny", "rival"),
    ("geeta", "Geeta", "top_champion"), ("clavell", "Clavell", "director"), ("hassel", "Hassel", "elite4"),
    ("jacq", "Jacq", "instructor"), ("dendra", "Dendra", "instructor"), ("raifort", "Raifort", "instructor"),
    ("saguaro", "Saguaro", "instructor"), ("salvatore", "Salvatore", "instructor"), ("tyme", "Tyme", "instructor"),
    ("miriam", "Miriam", "nurse"),
]


def rng_for(*parts):
    return random.Random("|".join(str(p) for p in parts))


# ── pool ──────────────────────────────────────────────────────────────────
def species_order(hack, rng):
    """PsyMew species_pool ranking over every fully evolved species (no top-60 cut), same filters."""
    saved = romhack_team.TOP_POOL
    try:
        romhack_team.TOP_POOL = 10 ** 6
        return romhack_team.species_pool(hack, "hackmons", rng)
    finally:
        romhack_team.TOP_POOL = saved


def build_pool(ctx, ids, game, n, seed, shape):
    fe = [e for e in ctx["species"].values() if e["fully_evolved"]]
    hack = RT.Hack(ctx["dex_id"], ctx["gen"], fe, ctx)
    order = species_order(hack, rng_for(seed, game, "pool-order"))
    pool = []
    i = 0
    tries = 0
    while len(pool) < n and tries < n * 4:
        e = order[i % len(order)]
        variant = i // len(order)
        rng = rng_for(seed, game, "pool", i)
        move_types = None
        if variant:
            # second and later sets of one species: a coverage type first, so the sets differ
            others = [t for t in ctx["types"] if t not in e["types"]]
            move_types = [rng.choice(others)] + list(e["types"])
        s = RT.make_set(hack, e, {}, rng, move_types=move_types)
        i += 1
        tries += 1
        if not s:
            continue
        mon = shape(ctx, ids, hack, s, e)
        mon = {"pool_index": len(pool), "variant": variant} | mon
        pool.append(mon)
    return pool


def build_teams(pool, game, fac, size, n, seed):
    teams = []
    for t in range(n):
        rng = rng_for(seed, game, fac["key"], "team", t)
        idx = list(range(len(pool)))
        rng.shuffle(idx)
        picked, species, per_type = [], set(), {}
        for j in idx:
            m = pool[j]
            sp = m["species"]["national"], m["species"].get("form", 0)
            main = m["types"][0]["name"]
            if sp in species or per_type.get(main, 0) >= 2:
                continue
            picked.append(j)
            species.add(sp)
            per_type[main] = per_type.get(main, 0) + 1
            if len(picked) == size:
                break
        teams.append({"index": t, "pool_indices": picked, "party": [pool[j] for j in picked]})
    return teams


def gaps(mons, where):
    out = []
    for m in mons:
        for path, obj in [("species", m["species"])] + [("move", x) for x in m["moves"]] + \
                [("item", m.get("item")), ("ability", m.get("ability")), ("ability_natural", m.get("ability_natural"))] + \
                [("type", t) for t in m["types"]] + [("tera_type", m.get("tera_type"))]:
            if obj and obj.get("id") is None:
                out.append("%s: %s %s" % (where, path, obj.get("name")))
    return out


BLOCKS = {
    "FACILITYHACKMONS": "facility opponents' sets are drawn from this pool (pool-model facilities: replace each "
                        "set index the trainer would draw with rand() % len(pool); per_trainer facilities: replace "
                        "the trainer's party with teams[rand() % len(teams)], first k members). Switchable, on by "
                        "default, commented out to drop.",
    "FACILITY255": "with LEVEL255 present, every opponent in these solo facilities is levelled to 255; without "
                   "LEVEL255 the facility's own level rule (50 / 100 / open) stays. Switchable, on by default.",
}


def facility_game(game, n_pool, n_teams, seed):
    if game == "legendsarceus":
        return la_facility(n_pool, n_teams, seed)
    gen, dex_id, _ = rosters.roster_for(game)
    ctx = RT.load_context(dex_id, gen)
    ids = idtables.for_game(gen, game)
    pool = build_pool(ctx, ids, game, n_pool, seed, RT.shape_mon)
    facs = []
    for fac in FACILITIES[game]:
        f = {k: fac[k] for k in ("key", "name", "modes", "data_model", "team_size", "verify", "note")}
        if fac["data_model"] == "per_trainer":
            f["teams"] = build_teams(pool, game, fac, fac["team_size"], n_teams, seed)
        facs.append(f)
    out = {
        "schema": "is2l-unc-facility-pools/1",
        "tool": "facility_pools.py %s" % TOOL_VERSION,
        "game": game, "gen": gen, "showdown_dex": dex_id, "seed": seed, "pool_size": len(pool),
        "blocks": BLOCKS,
        "levels": {"FACILITY255": 255, "retail": "facility's own rule when FACILITY255 or LEVEL255 is absent",
                   "rule": "sets are level-free; the ROM sets the level"},
        "stats": ("DVs 15 / Stat Exp 65535 in every stat" if gen <= 2 else
                  "IVs 31, EVs %d in every stat (UNC lifts the 510 total)" % (255 if gen <= 5 else 252)),
        "id_sources": ids.source,
        "notes": ["Pool: PsyMew species ranking over every fully evolved species (any type), one set per species "
                  "in rank order, then further variants (variant > 0) whose first move is a coverage type.",
                  "Hackmons freedom as in the REMATCH tables: any move, free ability from Gen 4 (Gen 3 natural), "
                  "PsyMew item choice."],
        "facilities": facs,
        "pool": pool,
    }
    out["id_gaps"] = sorted(set(gaps(pool, "pool")))
    return out


# ── Legends: Arceus (PKHeX personal_la / lvlmove_la, own species and move set) ───────────────────
def la_tables():
    raw = open(os.path.join(PKHEX, "personal_la"), "rb").read()
    ents = []
    for i in range(len(raw) // 0xB0):
        d = raw[i * 0xB0:(i + 1) * 0xB0]
        ents.append({"index": i, "stats": dict(zip(("hp", "atk", "def", "spe", "spa", "spd"), d[0:6])),
                     "types": (d[6], d[7]), "present": bool((d[0x21] >> 6) & 1),
                     "species": struct.unpack_from("<H", d, 0x5C)[0], "form": d[0x5E]})
    pkl = open(os.path.join(PKHEX, "lvlmove_la.pkl"), "rb").read()
    assert pkl[:2] == b"la"
    count = struct.unpack_from("<H", pkl, 2)[0]
    offs = struct.unpack_from("<%dH" % (count + 1), pkl, 4)
    learn = []
    for i in range(count):
        blob = pkl[offs[i]:offs[i + 1]]
        c = len(blob) // 3
        learn.append(list(struct.unpack_from("<%dH" % c, blob, 0)) if c else [])
    cs = open(os.path.join(PKHEX, "PersonalInfo8LA.cs"), encoding="utf-8").read()
    shop_names = re.findall(r"\(int\)Move\.(\w+)", cs.split("MoveShopMoves")[-1])
    move_names = open(os.path.join(PKHEX, "text_Moves_en.txt"), encoding="utf-8-sig").read().splitlines()
    by_norm = {romhack_data.to_id(n): i for i, n in enumerate(move_names)}
    shop = [by_norm[romhack_data.to_id(n)] for n in shop_names]
    return ents, learn, shop, move_names


def la_context():
    ctx9 = RT.load_context("gen9", 9)
    snap = ctx9["snap"]
    ents, learn, shop, _ = la_tables()
    present = [e for e in ents if e["present"] and e["species"] > 0]
    types6 = list(idtables.GEN6_TYPES)
    by_num = {}
    for k, s in snap["species"].items():
        by_num.setdefault(s["num"], []).append(k)
    mapped, unmapped = {}, []
    for e in present:
        want_types = [types6[e["types"][0]]] + ([types6[e["types"][1]]] if e["types"][1] != e["types"][0] else [])
        cand = [k for k in by_num.get(e["species"], [])
                if list(snap["species"][k]["types"]) == want_types and not snap["species"][k]["battleOnly"]
                and not (e["form"] and snap["species"][k]["requiredItem"])]
        exact = [k for k in cand if snap["species"][k]["baseStats"] == e["stats"]]
        pick = (exact or cand or [None])[0]
        if pick is None and e["form"] and any(snap["species"][k]["requiredItem"] for k in by_num.get(e["species"], [])):
            continue  # item-bound form (Arceus plates and the like): the base form stands for it
        if pick is None:
            unmapped.append("%d-%d" % (e["species"], e["form"]))
            continue
        key = (e["species"], e["form"])
        if pick in [v["sd"] for v in mapped.values()]:
            continue  # cosmetic duplicate form with identical data
        mapped[key] = {"sd": pick, "la": e, "types": want_types}
    names_present = {snap["species"][v["sd"]]["name"] for v in mapped.values()}
    species = {}
    for (num, form), v in mapped.items():
        s = snap["species"][v["sd"]]
        st = v["la"]["stats"]
        stats = {"hp": st["hp"], "atk": st["atk"], "def": st["def"], "spa": st["spa"], "spd": st["spd"],
                 "spe": st["spe"]}
        species[v["sd"]] = {"id": v["sd"], "name": s["name"], "num": num, "form": form, "types": v["types"],
                            "stats": stats, "bst": sum(stats.values()), "abilities": [], "ability_slots": {},
                            "fully_evolved": not any(x in names_present for x in s["evos"])}
    move_ids = set(shop)
    for e in present:
        if e["index"] < len(learn):
            move_ids.update(learn[e["index"]])
    move_ids.discard(0)
    moves = {}
    num2key = {m["num"]: k for k, m in snap["moves"].items() if not m["isZ"] and not m["isMax"]}
    missing = []
    for mid in sorted(move_ids):
        k = num2key.get(mid)
        if not k:
            missing.append(mid)
            continue
        m = snap["moves"][k]
        moves[k] = {"id": k, "name": m["name"], "num": m["num"], "category": m["category"],
                    "power": m["basePower"] or 0, "accuracy": float(m["accuracy"] or 100), "type": m["type"],
                    "priority": m["priority"]}
        romhack_data.META["moves"][k] = {"flags": m["flags"] or {}, "heal": m["heal"]}
    ctx = dict(ctx9, species=species, hack_moves=moves, hack_items={}, hack_abilities={}, dex_id="legendsarceus",
               gen=8, types=types6)
    ctx["la_info"] = {"present_entries": len(present), "species_forms_used": len(species),
                      "fully_evolved": sum(1 for x in species.values() if x["fully_evolved"]),
                      "moves": len(moves), "unmapped_entries": unmapped, "unmapped_moves": missing}
    return ctx


class LAIds:
    gen = 8
    source = {"species": "National Dex number + form (PKHeX personal_la Species/Form at 0x5C/0x5E)",
              "moves": "move number (PKHeX text_Moves_en index; LA keeps the national move ids)",
              "types": "fixed Gen 6+ order (Fairy = 17), as personal_la Type1/Type2"}

    def type_id(self, name):
        return idtables.GEN6_TYPES.index(name)


def la_shape(ctx, ids, hack, s, entry):
    snap = ctx["snap"]
    sp = snap["species"][entry["id"]]
    out = {"species": {"id": entry["num"], "name": sp["name"], "national": entry["num"], "form": entry["form"]}}
    out["types"] = [{"id": ids.type_id(t), "name": t} for t in entry["types"]]
    out["moves"] = [{"id": snap["moves"][m]["num"], "name": snap["moves"][m]["name"]} for m in s["moves"]]
    nat = s["nature"] or "Serious"
    out["nature"] = {"id": idtables.NATURES.index(nat), "name": nat}
    out["ivs"] = {k: 31 for k in STAT_KEYS}
    out["effort_levels"] = {k: 10 for k in STAT_KEYS}
    out["role"] = s["role"]
    out["filler"] = None
    return out


def la_facility(n_pool, n_teams, seed):
    ctx = la_context()
    ids = LAIds()
    pool = build_pool(ctx, ids, "legendsarceus", n_pool, seed, la_shape)
    facs = []
    for fac in FAC_LA:
        f = {k: fac[k] for k in ("key", "name", "modes", "data_model", "team_size", "verify", "note")}
        f["teams"] = build_teams(pool, "legendsarceus", fac, fac["team_size"], n_teams, seed)
        facs.append(f)
    out = {
        "schema": "is2l-unc-facility-pools/1",
        "tool": "facility_pools.py %s" % TOOL_VERSION,
        "game": "legendsarceus", "gen": 8, "showdown_dex": "legendsarceus (PKHeX personal_la + lvlmove_la; move "
                                                             "data from showdown-gen9)",
        "seed": seed, "pool_size": len(pool), "blocks": BLOCKS,
        "levels": {"FACILITY255": 255, "retail": "the Reverie's own level rule when FACILITY255 or LEVEL255 is absent",
                   "rule": "sets are level-free; the game data sets the level"},
        "stats": "IVs 31, effort levels 10 in every stat (Legends: Arceus has effort levels, not EVs)",
        "id_sources": ids.source,
        "la_data": ctx["la_info"],
        "notes": ["Species are the ones present in Legends: Arceus (personal_la IsPresentInGame), Hisuian and "
                  "other forms included, fully evolved within LA's own dex. Moves are LA's own set: every move in "
                  "an LA level-up list or the move shop (lvlmove_la.pkl, PersonalInfo8LA MoveShopMoves).",
                  "Legends: Arceus has no held items or abilities in battle: none are written. Natures exist.",
                  "Move power and accuracy for ranking come from the mainline (showdown-gen9) data; LA's own "
                  "values differ for some moves (agile/strong styles), which changes ranking only, not the ids."],
        "facilities": facs,
        "pool": pool,
    }
    out["id_gaps"] = sorted(set(gaps(pool, "pool")))
    return out


# ── Tera types ────────────────────────────────────────────────────────────
def tera_for(ctx, mon):
    """Defensive tera (score: current weaknesses it resists + 0.5 x its resistances - 1.5 x its own weaknesses) for walls, glue and mons with 4+
    weaknesses (a type of its own damaging moves wins when within 1 point); otherwise the type of its best damaging move (STAB or a new STAB)."""
    snap = ctx["snap"]
    types = [t["name"] for t in mon["types"]]
    sp = snap["species"][romhack_data.to_id(mon["species"]["name"])]
    bs = sp["baseStats"]
    hack = RT.Hack(ctx["dex_id"], ctx["gen"], [], ctx)
    alltypes = ctx["types"]
    weak = [a for a in alltypes if hack.effectiveness(a, types) >= 2]
    best, best_v = None, -1.0
    for m in mon["moves"]:
        mv = snap["moves"][romhack_data.to_id(m["name"])]
        if mv["category"] == "Status" or not mv["basePower"]:
            continue
        stat = bs["atk"] if mv["category"] == "Physical" else bs["spa"]
        v = mv["basePower"] * float(mv["accuracy"] if mv["accuracy"] is not True else 100) / 100 * stat * \
            (1.5 if mv["type"] in types else 1.0)
        if v > best_v:
            best, best_v = mv, v
    if best is not None and len(weak) < 4 and mon.get("role") not in ("WALL", "GLUE"):
        return best["type"], "boost best move %s (%s)" % (best["name"], "STAB x2" if best["type"] in types else
                                                            "new STAB")
    scored = []
    for t in alltypes:
        weak_t = sum(1 for a in alltypes if hack.effectiveness(a, [t]) >= 2)
        resist_t = sum(1 for a in alltypes if hack.effectiveness(a, [t]) < 1)
        covered = sum(1 for a in weak if hack.effectiveness(a, [t]) < 1)
        bonus = 0.5 if best is not None and best["type"] == t else 0.0
        scored.append((covered + 0.5 * resist_t - 1.5 * weak_t + bonus, -alltypes.index(t), t))
    scored.sort(reverse=True)
    t = scored[0][2]
    # prefer one of its own damaging move types when that is within 1 point of the best defensive type
    mtypes = {snap["moves"][romhack_data.to_id(m["name"])]["type"] for m in mon["moves"]
              if snap["moves"][romhack_data.to_id(m["name"])]["category"] != "Status"}
    near = [x for x in scored if x[2] in mtypes and x[0] >= scored[0][0] - 1.0]
    if near:
        t = near[0][2]
    return t, "cover weaknesses %s" % ",".join(weak) if weak else "cover weaknesses (none) -> best defensive type"


def add_tera(ctx, ids, mon):
    t, why = tera_for(ctx, mon)
    return {"id": ids.type_id(t), "name": t, "reason": why}


def tera_game(game, out_dir):
    gen, dex_id, _ = rosters.roster_for(game)
    ctx = RT.load_context(dex_id, gen)
    ids = idtables.for_game(gen, game)
    src = os.path.join(out_dir, game + ".json")
    raw = open(src, "rb").read()
    d = json.loads(raw)
    leaders = []
    for ld in d["leaders"]:
        teams = []
        for tm in ld["teams"]:
            teams.append({"index": tm["index"], "tera": [
                {"slot": i, "species": {"id": m["species"]["id"], "name": m["species"]["name"]},
                 "tera_type": add_tera(ctx, ids, m)} for i, m in enumerate(tm["party"])]})
        leaders.append({"key": ld["key"], "teams": teams})
    return {"schema": "is2l-unc-rematch-tera/1", "tool": "facility_pools.py %s" % TOOL_VERSION, "game": game,
            "source_file": game + ".json", "source_sha256": hashlib.sha256(raw).hexdigest(),
            "rule": "defensive tera (score = current weaknesses it resists + 0.5 x its resistances - 1.5 x its own weaknesses, +0.5 if it is the best move type) for WALL/GLUE roles or "
                    "4+ weaknesses, a type of its own damaging moves when within 1 point of the best; otherwise the type of the best damaging move (power x accuracy x attacking stat "
                    "x STAB). Ids in the Gen 6+ type order; SV trainer data takes the tera type per member.",
            "leaders": leaders}


def tournament_game(game, n_teams, seed):
    gen, dex_id, _ = rosters.roster_for(game)
    ctx = RT.load_context(dex_id, gen)
    ids = idtables.for_game(gen, game)
    entrants = []
    for key, name, role in TOURNAMENT:
        teams = []
        for i in range(n_teams):
            rng = rng_for(seed, game, "tournament", key, i)
            party = RT.mixed_team(ctx, ids, {"types": []}, game, rng)
            for m in party:
                m["tera_type"] = add_tera(ctx, ids, m)
            teams.append({"index": i, "party": party})
        entrants.append({"key": key, "name": name, "role": role, "theme_types": "mixed", "trainer_ref": None,
                         "teams": teams})
    out = {
        "schema": "is2l-unc-tournament-teams/1", "tool": "facility_pools.py %s" % TOOL_VERSION, "game": game,
        "gen": gen, "showdown_dex": dex_id, "seed": seed, "teams_per_entrant": n_teams, "blocks": BLOCKS,
        "levels": {"FACILITY255": 255, "retail": "the tournament's own levels (65-72, 80-87 after Terapagos) when "
                                                 "FACILITY255 or LEVEL255 is absent"},
        "stats": "IVs 31, EVs 252 in every stat (UNC lifts the 510 total)",
        "id_sources": ids.source,
        "roster_source": "Serebii Academy Ace Tournament page (read 2026-12-02): 13 entrants; Nemona and Clavell "
                         "have starter variants, and post-Terapagos entries are separate trainers: each variant "
                         "uses its entrant's table. trainer_ref null: resolve from the game's trainer data.",
        "notes": ["Teams: PsyMew pick_team over every fully evolved Gen 9 species (mixed, any type), as the REMATCH "
                  "Champion tables; MON schema as out/<game>.json plus tera_type {id, name, reason}."],
        "entrants": entrants,
    }
    out["id_gaps"] = sorted(set(g for e in entrants for t in e["teams"] for g in gaps(t["party"], e["key"])))
    return out


def dump(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game", action="append")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--pool", type=int, default=300)
    ap.add_argument("--teams", type=int, default=64, help="teams per per_trainer facility")
    ap.add_argument("--tournament-teams", type=int, default=8)
    ap.add_argument("--seed", default=DEFAULT_SEED)
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    ap.add_argument("--rematch-out", default=os.path.join(HERE, "out"), help="where out/<game>.json are read for tera")
    a = ap.parse_args()
    games = (list(FACILITIES) + ["scarlet", "violet"]) if a.all else (a.game or [])
    if not games:
        ap.error("--game or --all")
    os.makedirs(a.out, exist_ok=True)
    for g in games:
        t0 = time.time()
        if g in FACILITIES:
            d = facility_game(g, a.pool, a.teams, a.seed)
            dump(os.path.join(a.out, g + ".facility.json"), d)
            print("%-16s facility pool %d facilities %d gaps %d  %.1fs" % (
                g, d["pool_size"], len(d["facilities"]), len(d["id_gaps"]), time.time() - t0))
        if g in ("scarlet", "violet"):
            d = tournament_game(g, a.tournament_teams, a.seed)
            dump(os.path.join(a.out, g + ".tournament.json"), d)
            dt = tera_game(g, a.rematch_out)
            dump(os.path.join(a.out, g + ".tera.json"), dt)
            print("%-16s tournament entrants %d teams %d gaps %d; tera leaders %d  %.1fs" % (
                g, len(d["entrants"]), sum(len(e["teams"]) for e in d["entrants"]), len(d["id_gaps"]),
                len(dt["leaders"]), time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
