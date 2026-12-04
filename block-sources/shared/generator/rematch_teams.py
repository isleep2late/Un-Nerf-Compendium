#!/usr/bin/env python3
"""rematch-teams: offline, deterministic generator of post-Champion rematch teams (UNC REMATCH block).

For one mainline game (or --all) it writes out/<game>.json: for every Gym Leader / Elite Four member /
Champion (and the game's equivalents, see rosters.py) N teams of six, type-themed, fully evolved,
hackmons-style (best moves, not level-up legality), stats maxed, level-free.

Team building is MultiBot/PsyMew code, imported from verbatim COPIES in this folder:
  - psymew_copy/romhack_team.py  (PsyMew's ROM-hack team builder: species_pool ranking, build_set ->
    choose_moves / choose_item / choose_ability / choose_spread, pick_team for mixed teams)
  - multibot_copy/teamgen_local.py (MultiBot's offline generator: the 2 PHYS / 2 SPEC / WALL / GLUE
    role plan and species-unique assemble(), used for type-themed leader teams)
Data: data/showdown-<dex>.json (read-only snapshot of the local Hackmons Cove Showdown build, made by
export_showdown.js), numeric ids from the pret decomp constants (src/pret) and PKHeX (src/pkhex) via
idtables.py. No network, no hosted model, no Showdown process.

Usage:
  python3 rematch_teams.py --game red [--teams 8] [--seed is2l-unc-rematch-v1] [--out out]
  python3 rematch_teams.py --all
"""
import argparse
import json
import os
import random
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "psymew_copy"))
sys.path.insert(0, os.path.join(HERE, "multibot_copy"))
sys.path.insert(0, HERE)

import romhack_data  # noqa: E402  (offline stand-in, see psymew_copy/romhack_data.py)
import romhack_team  # noqa: E402  (verbatim PsyMew copy)
import teamgen_local  # noqa: E402  (verbatim MultiBot copy)
import idtables  # noqa: E402
import rosters  # noqa: E402

TOOL_VERSION = "1.0"
DEFAULT_SEED = "is2l-unc-rematch-v1"
ROUND_LEVELS = [100, 100, 150, 200, 250, 255]  # round 7 onward: 255
PHYS_TYPES_OLD = {"Normal", "Fighting", "Flying", "Poison", "Ground", "Rock", "Bug", "Ghost", "Steel"}
GEN1_TYPES = ["Normal", "Fighting", "Flying", "Poison", "Ground", "Rock", "Bug", "Ghost",
              "Fire", "Water", "Grass", "Electric", "Psychic", "Ice", "Dragon"]
# Rival's retail species, used as disguise sprites for the Gen 1 Champion.
GEN1_RIVAL_SPRITES = {
    "red": ["pidgeot", "alakazam", "rhydon", "gyarados", "arcanine", "exeggutor", "venusaur", "charizard", "blastoise"],
    "yellow": ["sandslash", "alakazam", "exeggutor", "cloyster", "ninetales", "jolteon", "flareon", "vaporeon"],
}
STAT_KEYS = ("hp", "atk", "def", "spa", "spd", "spe")
NO_ITEMS_ABILITIES = {"gen7letsgo"}  # LGPE battles have no held items and no abilities


def to_id(s):
    return romhack_data.to_id(s)


class Hack:
    """The 'hack' object PsyMew's romhack_team functions expect, built from one Showdown dex snapshot."""

    def __init__(self, dex, gen, species_entries, ctx):
        self.dex = dex
        self.gen = gen
        self.species = {e["id"]: e for e in species_entries}
        self.ctx = ctx
        self.moves = ctx["hack_moves"]
        self.types = ctx["types"]
        self.chart = {to_id(t): True for t in ctx["types"]}
        self.items = ctx["hack_items"]
        self.abilities = ctx["hack_abilities"]
        self.regular_available = False

    def learnset(self, _sid):
        return list(self.moves)

    def evolves(self, sid):
        return False  # pools are pre-filtered to fully evolved species

    def is_approximated(self, _kind, _id):
        return False

    def has_abilities(self):
        return bool(self.abilities)

    def has_items(self):
        return bool(self.items)

    def category(self, move):
        if move["category"] == "Status":
            return "Status"
        if self.gen <= 3:
            return "Physical" if move["type"] in PHYS_TYPES_OLD else "Special"
        return move["category"]

    def effectiveness(self, atk_type, def_types):
        mult = 1.0
        for d in def_types:
            code = self.ctx["chart"].get(d, {}).get(atk_type, 0)
            mult *= {0: 1.0, 1: 2.0, 2: 0.5, 3: 0.0}[code]
        return mult


def load_context(dex_id, gen):
    snap = json.load(open(os.path.join(HERE, "data", f"showdown-{dex_id}.json")))
    if gen == 1:
        types = list(GEN1_TYPES)
    elif gen <= 5:
        types = list(idtables.GEN5_TYPES)
    else:
        types = list(idtables.GEN6_TYPES)
    chart = {t: snap["types"][t]["damageTaken"] for t in types}
    sp_all = snap["species"]

    def available(s):
        return s["isNonstandard"] is None and s["num"] > 0 and not s["forme"] and s["gen"] <= gen

    avail = {k: s for k, s in sp_all.items() if available(s)}
    names = {s["name"]: k for k, s in avail.items()}

    def fully_evolved(s):
        return not any(e in names for e in s["evos"])

    entries = {}
    for k, s in avail.items():
        bs = s["baseStats"]
        stats = {"hp": bs["hp"], "atk": bs["atk"], "def": bs["def"], "spa": bs["spa"], "spd": bs["spd"], "spe": bs["spe"]}
        entries[k] = {
            "id": k, "name": s["name"], "num": s["num"], "types": list(s["types"]), "stats": stats,
            "bst": sum(stats.values()), "abilities": [] if gen <= 2 else list(s["abilities"].values()),
            "ability_slots": s["abilities"], "fully_evolved": fully_evolved(s),
        }
    moves = {}
    for k, m in snap["moves"].items():
        if m["isNonstandard"] is not None or m["isZ"] or m["isMax"] or m["gen"] > gen or k == "struggle":
            continue
        moves[k] = {"id": k, "name": m["name"], "num": m["num"], "category": m["category"],
                    "power": m["basePower"] or 0, "accuracy": float(m["accuracy"] or 100), "type": m["type"],
                    "priority": m["priority"]}
        romhack_data.META["moves"][k] = {"flags": m["flags"] or {}, "heal": m["heal"]}
    for k, s in sp_all.items():
        romhack_data.META["dex"][k] = {"battleOnly": s["battleOnly"], "requiredItem": s["requiredItem"],
                                       "requiredMove": s["requiredMove"], "forme": s["forme"]}
    items = {}
    abilities = {}
    if gen >= 2 and dex_id not in NO_ITEMS_ABILITIES:
        for k, it in snap["items"].items():
            if it["isNonstandard"] is None and it["gen"] <= gen and not it["isPokeball"] and not it["megaStone"] \
                    and not it["zMove"]:
                items[k] = it["name"]
    if gen >= 3 and dex_id not in NO_ITEMS_ABILITIES:
        for k, ab in snap["abilities"].items():
            if ab["isNonstandard"] is None and ab["gen"] <= gen:
                abilities[k] = ab["name"]
    return {"snap": snap, "types": types, "chart": chart, "species": entries, "hack_moves": moves,
            "hack_items": items, "hack_abilities": abilities, "dex_id": dex_id, "gen": gen}


# ── set building (PsyMew build_set) and output shaping ────────────────────────
LIMITS = {"evLimit": None, "maxMoveCount": 4, "defaultLevel": 100, "maxLevel": 100}


def make_set(hack, entry, used_items, rng, move_types=None):
    e = dict(entry)
    if move_types:
        e["types"] = list(move_types)
    built = romhack_team.build_set(hack, "hackmons", e, LIMITS, used_items, rng)
    if built is None:
        return None
    built["types"] = list(entry["types"])
    built["role"] = role_of(hack, entry, built["moves"])
    return built


def role_of(hack, entry, moves):
    st = entry["stats"]
    statusy = sum(1 for m in moves if hack.moves[m]["category"] == "Status")
    if statusy >= 2:
        return "GLUE"
    if (st["hp"] + st["def"] + st["spd"]) / 3.0 > max(st["atk"], st["spa"]) + 10:
        return "WALL"
    return "PHYS" if romhack_team._physical(hack, entry, moves) else "SPEC"


def assemble_multibot(sets, rng):
    """MultiBot teamgen_local.assemble() over our built sets (role plan 2 PHYS / 2 SPEC / WALL / GLUE)."""
    saved = teamgen_local._SETS
    try:
        teamgen_local._SETS = [(s["role"], s["species"], "#%d" % i) for i, s in enumerate(sets)]
        text = teamgen_local.assemble(rng)
    finally:
        teamgen_local._SETS = saved
    picks = [int(x[1:]) for x in text.split("\n\n") if x]
    return [sets[i] for i in picks]


def natural_ability(ctx, entry, physical):
    slots = entry.get("ability_slots") or {}
    gen = ctx["gen"]
    order = [k for k in ("0", "1", "H") if k in slots and (k != "H" or gen >= 5)]
    wanted = romhack_team.PHYSICAL_ABILITIES if physical else romhack_team.SPECIAL_ABILITIES
    best = None
    for k in order:
        aid = to_id(slots[k])
        if aid in wanted:
            return k, slots[k]
        if best is None and aid not in romhack_team.BAD_ABILITIES:
            best = (k, slots[k])
    return best or ((order[0], slots[order[0]]) if order else (None, None))


def gen1_stats(base, level):
    """Gen 1 stats as pokered's CalcStat computes them: DV 15, Stat Exp 65535 -> +63, cap 999."""
    def one(b, hp):
        v = ((b + 15) * 2 + 63) * level // 100 + (level + 10 if hp else 5)
        return min(v, 999)
    return {"hp": one(base["hp"], True), "atk": one(base["atk"], False), "def": one(base["def"], False),
            "spe": one(base["spe"], False), "spc": one(base["spa"], False)}


def shape_mon(ctx, ids, hack, s, entry, filler=None, disguise=None):
    gen = ctx["gen"]
    snap = ctx["snap"]
    sp = snap["species"][entry["id"]]
    out = {"species": {"id": ids.species_id(sp), "name": sp["name"], "national": sp["num"]}}
    if disguise:
        spr = snap["species"][disguise["sprite"]]
        out["species"] = {"id": ids.species_id(spr), "name": spr["name"], "national": spr["num"],
                          "note": "species byte = sprite species (disguise)"}
        base = snap["species"][disguise["base"]]
        out["disguise"] = {
            "base": {"id": ids.species_id(base), "name": base["name"]},
            "base_stats": entry["stats"] | {"spc": entry["stats"]["spa"]},
            "sprite_species": {"id": ids.species_id(spr), "name": spr["name"]},
            "stats_by_level": {str(lv): gen1_stats(entry["stats"], lv) for lv in sorted(set(ROUND_LEVELS))},
            "stats_note": "pokered CalcStat with DVs 15 and Stat Exp 65535 (sqrt term 63), capped at 999",
        }
    out["types"] = [{"id": ids.type_id(t), "name": t} for t in s["types"]]
    out["moves"] = []
    for m in s["moves"]:
        mv = snap["moves"][m]
        out["moves"].append({"id": ids.move_id(mv), "name": mv["name"]})
    physical = romhack_team._physical(hack, entry, s["moves"])
    if gen >= 2:
        it = snap["items"].get(to_id(s["item"])) if s["item"] else None
        out["item"] = {"id": ids.item_id(it), "name": it["name"]} if it else None
    if gen >= 3 and hack.has_abilities():
        ab = snap["abilities"].get(to_id(s["ability"])) if s["ability"] else None
        out["ability"] = {"id": ids.ability_id(ab), "name": ab["name"]} if ab else None
        slot, nat = natural_ability(ctx, entry, physical)
        nab = snap["abilities"].get(to_id(nat)) if nat else None
        out["ability_natural"] = {"slot": {"0": 0, "1": 1, "H": 2}.get(slot), "id": ids.ability_id(nab),
                                  "name": nab["name"]} if nab else None
    if gen >= 3:
        nat = s["nature"] or "Serious"
        out["nature"] = {"id": idtables.NATURES.index(nat), "name": nat}
    if gen <= 2:
        out["dvs"] = {"atk": 15, "def": 15, "spe": 15, "spc": 15}
        out["stat_exp"] = {k: 65535 for k in ("hp", "atk", "def", "spe", "spc")}
    elif ctx["dex_id"] in NO_ITEMS_ABILITIES:
        # check_teams fix: Let's Go has no EVs in battle; stats use Awakening Values (0-200 per stat)
        out["ivs"] = {k: 31 for k in STAT_KEYS}
        out["avs"] = {k: 200 for k in STAT_KEYS}
    else:
        out["ivs"] = {k: 31 for k in STAT_KEYS}
        ev = 255 if gen <= 5 else 252
        out["evs"] = {k: ev for k in STAT_KEYS}
    out["role"] = s["role"]
    out["filler"] = filler
    return out


# ── team generation ─────────────────────────────────────────────────────────
def themed_team(ctx, ids, leader, game, rng):
    gen = ctx["gen"]
    theme = leader["types"][0]
    pool = [e for e in ctx["species"].values() if e["fully_evolved"] and theme in e["types"]]
    hack = Hack(ctx["dex_id"], gen, pool, ctx)
    ranked = romhack_team.species_pool(hack, "hackmons", rng)
    used_items = {}
    sets = []
    for e in ranked[:romhack_team.CANDIDATES]:
        s = make_set(hack, e, used_items, rng)
        if s:
            s["_entry"] = e
            sets.append(s)
    team = assemble_multibot(sets, rng)[:6]
    mons = [shape_mon(ctx, ids, hack, s, s["_entry"],
                      filler=("dual_type" if len(s["types"]) > 1 and gen >= 2 and len(pool) < 6 else None))
            for s in team]
    used = {s["species"] for s in team}
    need = 6 - len(mons)
    fill_note = None
    if need > 0 and gen == 1:
        mons += gen1_disguises(ctx, ids, leader, rng, need, used)
        fill_note = "gen1_disguise"
    elif need > 0:
        mons += off_type_fill(ctx, ids, leader, rng, need, used, used_items)
        fill_note = "off_type"
    return mons, len(pool), fill_note


def gen1_disguises(ctx, ids, leader, rng, need, used, sprite_ids=None, custom_types=None):
    theme = leader["types"]
    sp = ctx["species"]
    if sprite_ids is None:
        # check_teams fix: sprites are fully evolved (the owner: "they should be fully-evolved") and never repeat a
        # species already shown in the party. Order: unused theme-type species, then the leader's partner type
        # (types[1:], e.g. Lance Dragon -> Flying, Agatha Ghost -> Poison, as in their retail teams), then any.
        fe = sorted((k for k, e in sp.items() if e["fully_evolved"] and k not in ("mewtwo", "mew") and k not in used),
                    key=lambda k: sp[k]["num"])
        tiers = [[k for k in fe if theme[0] in sp[k]["types"]]]
        tiers.append([k for k in fe if k not in tiers[0] and any(t in sp[k]["types"] for t in theme[1:])])
        tiers.append([k for k in fe if k not in tiers[0] and k not in tiers[1]])
        sprite_ids = []
        for t in tiers:
            rng.shuffle(t)
            sprite_ids += t
    else:
        sprite_ids = [k for k in sprite_ids if k not in used] or list(sprite_ids)
    out = []
    used_items = {}
    for j in range(need):
        base_id = "mewtwo" if j % 2 == 0 else "mew"
        sprite = sprite_ids[j % len(sprite_ids)]
        if custom_types:
            types = custom_types[j]
        else:
            # theme type first, then the sprite's other type, else the leader's partner type
            st = sp[sprite]["types"]
            other = [t for t in theme[1:] if t in st] or [t for t in st if t != theme[0]] or theme[1:2]
            types = [theme[0]] + other[:1]
        entry = dict(sp[base_id], types=types)
        hack = Hack(ctx["dex_id"], 1, [entry], ctx)
        s = make_set(hack, entry, used_items, rng)
        out.append(shape_mon(ctx, ids, hack, s, entry, filler="gen1_disguise",
                             disguise={"base": base_id, "sprite": sprite}))
    return out


def off_type_fill(ctx, ids, leader, rng, need, used, used_items):
    theme = leader["types"][0]
    pool = [e for e in ctx["species"].values() if e["fully_evolved"] and e["id"] not in used
            and theme not in e["types"]]
    hack = Hack(ctx["dex_id"], ctx["gen"], pool, ctx)
    ranked = romhack_team.species_pool(hack, "hackmons", rng)
    out = []
    for e in ranked:
        if len(out) >= need:
            break
        # Off-type pick: its first move is the best theme-type move (PsyMew picks one move per listed type first).
        s = make_set(hack, e, used_items, rng, move_types=[theme] + e["types"])
        if s:
            out.append(shape_mon(ctx, ids, hack, s, e, filler="off_type"))
    return out


def mixed_team(ctx, ids, leader, game, rng):
    gen = ctx["gen"]
    pool = [e for e in ctx["species"].values() if e["fully_evolved"]]
    if gen == 1:
        real_n = 1 + rng.randrange(2)  # 1-2 real picks, the rest disguised Mewtwo/Mew
        pool = [e for e in pool if e["id"] not in ("mewtwo", "mew")]
    hack = Hack(ctx["dex_id"], gen, pool, ctx)
    ranked = romhack_team.species_pool(hack, "hackmons", rng)
    used_items = {}
    sets = []
    for e in ranked[:romhack_team.CANDIDATES]:
        s = make_set(hack, e, used_items, rng)
        if s:
            s["_entry"] = e
            sets.append(s)
    rng.shuffle(sets)
    team = romhack_team.pick_team(sets, real_n if gen == 1 else 6, rng)
    mons = [shape_mon(ctx, ids, hack, s, s["_entry"]) for s in team]
    if gen == 1:
        need = 6 - len(mons)
        sprites = list(GEN1_RIVAL_SPRITES["yellow" if game == "yellow" else "red"])
        rng.shuffle(sprites)
        used_primary = {m["types"][0]["name"] for m in mons}
        customs = []
        for _ in range(need):
            free = [t for t in GEN1_TYPES if t not in used_primary]
            a = rng.choice(free)
            used_primary.add(a)
            b = rng.choice([t for t in GEN1_TYPES if t != a])
            customs.append([a, b])
        mons += gen1_disguises(ctx, ids, {"types": ["Normal"]}, rng, need, {s["species"] for s in team},
                               sprite_ids=sprites, custom_types=customs)
    return mons


def resolve_reward(ids, leader, gen):
    r = leader["reward"]
    if not r:
        return None
    r = dict(r)
    if "tm" in r:
        n = r["tm"]
        r["item_id"] = ids.tm_items.get(n)
        r["item_name"] = "TM%02d" % n if gen < 9 else "TM%03d" % n
        chk = tm_check(gen, n, r["move"])
        if chk is not None:
            r["decomp_check"] = chk
        if r["item_id"] is None:
            r["item_id_note"] = "resolve from the leader's own give-item script"
    elif r.get("kind") == "z_crystal":
        it = ids_snap_item(r["item"])
        r["item_id"] = it
    return r


_SNAP7 = None


def ids_snap_item(name):
    global _SNAP7
    if _SNAP7 is None:
        _SNAP7 = json.load(open(os.path.join(HERE, "data", "showdown-gen7.json")))["items"]
    it = _SNAP7.get(to_id(name))
    return it["num"] if it else None


def tm_check(gen, n, move):
    mv = to_id(move)
    if gen in (1, 2):
        ids = idtables.for_game(gen, "red" if gen == 1 else "crystal")
        got = ids.tm_moves.get(n)
        return {"decomp_move": got, "ok": to_id(got) == mv or to_id(got).replace("m", "") == mv} if got else None
    if gen == 3:
        txt = open(os.path.join(HERE, "src/pret/pokefirered/items.h")).read()
        m = re.search(r"ITEM_TM%02d_(\w+)" % n, txt)
        return {"decomp_move": m.group(1), "ok": to_id(m.group(1)) == mv} if m else None
    if gen == 4:
        txt = open(os.path.join(HERE, "src/pret/pokeheartgold/items.h")).read()
        m = re.search(r"#define\s+TM_(\w+)\s+ITEM_TM%02d\b" % n, txt)
        return {"decomp_move": m.group(1), "ok": to_id(m.group(1)) == mv} if m else None
    return None


def resolve_trainer(ids, leader, game):
    tables = [ids.trainers]
    if ids.gen == 3 and game in ("firered", "leafgreen"):
        tables = [ids.trainers_frlg]
    elif ids.gen == 3 and game in ("ruby", "sapphire"):
        tables = [ids.trainers_rs]
    for ref in leader["trainer_ref"]:
        for t in tables:
            if ref in t:
                return {"constant": ref, "value": t[ref]}
    return None


def id_gaps(game_json):
    gaps = []
    for ld in game_json["leaders"]:
        for ti, team in enumerate(ld["teams"]):
            for mon in team["party"]:
                for path, obj in [("species", mon["species"])] + [("move", m) for m in mon["moves"]] + \
                        [("item", mon.get("item")), ("ability", mon.get("ability")),
                         ("ability_natural", mon.get("ability_natural"))] + [("type", t) for t in mon["types"]]:
                    if obj and obj.get("id") is None:
                        gaps.append("%s team %d: %s %s" % (ld["key"], ti, path, obj.get("name")))
    return sorted(set(gaps))


def generate_game(game, n_teams, seed):
    gen, dex_id, roster = rosters.roster_for(game)
    ctx = load_context(dex_id, gen)
    ids = idtables.for_game(gen, game)
    leaders = []
    for leader in roster:
        teams = []
        pool_n = None
        fill = None
        for i in range(n_teams):
            rng = random.Random("%s|%s|%s|%d" % (seed, game, leader["key"], i))
            if leader["types"]:
                party, pool_n, fill = themed_team(ctx, ids, leader, game, rng)
            else:
                party = mixed_team(ctx, ids, leader, game, rng)
            teams.append({"index": i, "party": party})
        leaders.append({
            "key": leader["key"], "name": leader["name"], "role": leader["role"],
            "theme_types": [{"id": ids.type_id(t), "name": t} for t in leader["types"]] or "mixed",
            "theme_pool_fully_evolved": pool_n,
            "fill": fill,
            "fill_note": {
                "gen1_disguise": "fewer than six fully evolved %s species in Gen 1: the rest are disguised Mewtwo/Mew "
                                 "(base stats Mewtwo or Mew, species byte = a %s-type sprite species, custom types)"
                                 % ((leader["types"] or ["?"])[0], (leader["types"] or ["?"])[0]),
                "off_type": "fewer than six fully evolved %s species in this game: the rest are the strongest "
                            "fully evolved off-type picks (PsyMew species ranking), each carrying its best %s move "
                            "first; no disguises outside Gen 1" % ((leader["types"] or ["?"])[0],
                                                                    (leader["types"] or ["?"])[0]),
            }.get(fill),
            "reward": resolve_reward(ids, leader, gen),
            "trainer_ref": resolve_trainer(ids, leader, game) if leader["trainer_ref"] else None,
            "teams": teams,
        })
    out = {
        "schema": "is2l-unc-rematch-teams/1",
        "tool": "rematch_teams.py %s" % TOOL_VERSION,
        "game": game, "gen": gen, "showdown_dex": dex_id, "seed": seed, "teams_per_leader": n_teams,
        "levels": {"by_round": ROUND_LEVELS, "after": 255,
                   "rule": "teams are level-free; the ROM sets the level from the leader's rematch counter. "
                           "Rounds above 100 need the LEVEL255 block; without it every round is 100."},
        "stats": ("DVs 15 / Stat Exp 65535 in every stat" if gen <= 2 else
                  "IVs 31, AVs 200 in every stat (Let's Go has no EVs)" if dex_id in NO_ITEMS_ABILITIES else
                  "IVs 31, EVs %d in every stat (UNC lifts the 510 total)" % (255 if gen <= 5 else 252)),
        "id_sources": ids.source,
        "notes": [],
        "leaders": leaders,
    }
    if gen == 1:
        out["notes"].append("Gen 1 has no held items, abilities or natures. Disguise entries: write species byte = "
                            "sprite species when the party is built, then overwrite stats/types/moves from "
                            "disguise.base_stats, types and moves (see DESIGN.md).")
    if gen >= 2:
        out["notes"].append("Gens 2-9 have no disguises: short type pools are filled with off-type picks "
                            "(leaders[].fill == 'off_type'); dual types carrying the theme type are in the main pool.")
    if gen >= 4 and dex_id not in NO_ITEMS_ABILITIES:
        out["notes"].append("ability = hackmons pick (PsyMew choose_ability, free choice from Gen 4); "
                            "ability_natural = best of the species' own abilities with its slot (0/1/2) for "
                            "engines whose trainer data only takes a slot.")
    if gen == 3:
        out["notes"].append("Gen 3 abilities are the species' own (PsyMew keeps natural abilities in Gen 3 "
                            "hackmons); ability_natural.slot is the ability bit.")
    if dex_id == "gen7letsgo":
        out["notes"].append("Let's Go has no held items or abilities in battle; moves are any Gen 7 move id "
                            "(the move table has them; animation coverage is the ROM lane's check).")
    if dex_id in ("gen8", "gen8bdsp", "gen9"):
        out["notes"].append("Only species, moves and items present in this game (Showdown isNonstandard == null "
                            "for this dex) are used; alternate formes (regional, Mega, Gmax) are left out.")
    out["id_gaps"] = id_gaps(out)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game", action="append", help="game id (repeatable): " + ", ".join(rosters.GAMES))
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--teams", type=int, default=8)
    ap.add_argument("--seed", default=DEFAULT_SEED)
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    a = ap.parse_args()
    games = list(rosters.GAMES) if a.all else (a.game or [])
    if not games:
        ap.error("--game or --all")
    os.makedirs(a.out, exist_ok=True)
    for g in games:
        t0 = time.time()
        data = generate_game(g, a.teams, a.seed)
        path = os.path.join(a.out, g + ".json")
        with open(path, "w") as f:
            json.dump(data, f, indent=1, ensure_ascii=False)
        fills = sorted({(ld["key"], ld["fill"]) for ld in data["leaders"] if ld["fill"]})
        print("%-16s gen %d leaders %2d teams %3d gaps %d fills %s  %.1fs" % (
            g, data["gen"], len(data["leaders"]), sum(len(ld["teams"]) for ld in data["leaders"]),
            len(data["id_gaps"]), ",".join(k for k, _ in fills) or "-", time.time() - t0))
        for gap in data["id_gaps"][:10]:
            print("   gap:", gap)
    return 0


if __name__ == "__main__":
    sys.exit(main())
