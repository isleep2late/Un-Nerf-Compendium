#!/usr/bin/env python3
"""UNTESTED DRAFT. Lane H3: REMATCH rosters and team tables, and FACILITYHACKMONS pools, for Emerald-based hacks.

Rosters come from the hack's own scripts and trainer data (tools/scripts.py): the Gym Leaders are the trainers whose
won-battle script sets a badge flag; the Elite Four are the trainers whose won-battle script sets a
FLAG_DEFEATED_ELITE_4_* flag (every difficulty variant of a member is kept); the Champion is the CHAMPION-class
no-intro battle after the Elite Four scripts. A leader's theme is the commonest type of its own party (types read from
the hack's species table). Teams are made by the round 7 generator (unc-gbjp/work/rematch, imported read-only:
PsyMew ranking and set builder, MultiBot role plan), over the Showdown gen9 dex restricted to the species, moves,
items and abilities that exist in the hack, with the hack's own types and base stats. Ids are the hack reference
source's constants. Deterministic: seed "is2l-unc-h3|<hack>|...".
"""
import collections
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
RM = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch"
sys.path.insert(0, RM)
sys.path.insert(0, os.path.join(RM, "psymew_copy"))
sys.path.insert(0, os.path.join(RM, "multibot_copy"))
import hackdata as H  # noqa: E402
import scripts as S  # noqa: E402
import rematch_teams as RT  # noqa: E402
import facility_pools as FP  # noqa: E402
import idtables  # noqa: E402

SEED = "is2l-unc-h3"   # kept from H3 so the six hacks keep their teams where the roster is unchanged
TEAMS = 8
POOL = 300


def norm(s):
    return re.sub(r"[^A-Z0-9]", "", str(s).upper())


class Ids:
    """Showdown entry -> the hack's id (reference source constants, by normalised name)."""

    def __init__(self, hd):
        self.hd = hd
        c = hd.c
        self.sp = {norm(k[8:]): v for k, v in c["species"].items()}
        self.mv = {norm(k[5:]): v for k, v in c["moves"].items()}
        self.it = {norm(k[5:]): v for k, v in c["items"].items()}
        self.from_rom = {}
        # legacy hacks keep id-indexed inline name tables: the hack's own names win over the reference constants
        for kind, attr, ck in (("species", "sp", "species"), ("moves", "mv", "moves"), ("items", "it", "items")):
            m, how = hd.rom_names(kind, min(max(c[ck].values()) + 64, 2000))
            if m and int(how.split()[-1]) in (11, 12, 13, 17, 44, 52):
                setattr(self, attr, m)
                self.from_rom[kind] = how
        self.ab = {norm(k[8:]): v for k, v in c["abilities"].items()}
        self.ty = {v: k for k, v in hd.type_names().items()}
        self.source = {"species": self.from_rom.get("species", "%s include/constants/species.h" % hd.ref),
                       "moves": self.from_rom.get("moves", "%s moves.h" % hd.ref),
                       "items": self.from_rom.get("items", "%s items.h" % hd.ref), "abilities": "%s abilities.h" % hd.ref,
                       "types": "%s pokemon.h (types read from the hack's species table)" % hd.ref}

    def species_id(self, sp):
        return self.sp.get(norm(sp["name"]))

    def move_id(self, mv):
        return self.mv.get(norm(mv["name"]))

    def item_id(self, it):
        return None if it is None else self.it.get(norm(it["name"]))

    def ability_id(self, ab):
        return None if ab is None else self.ab.get(norm(ab["name"]))

    def type_id(self, name):
        return self.ty.get(name)


def context(hd, ids):
    ctx = RT.load_context("gen9", 9)
    tn = hd.type_names()
    keep = {}
    for k, e in ctx["species"].items():
        sid = ids.sp.get(norm(e["name"]))
        if sid is None or sid <= 0:
            continue
        st = hd.species_stats(sid)
        if sum(st) == 0 or not all(st):
            continue
        t1, t2 = hd.species_types(sid)
        if t1 not in tn or t2 not in tn:
            continue
        e = dict(e)
        e["types"] = [tn[t1]] + ([tn[t2]] if t2 != t1 else [])
        e["stats"] = dict(zip(("hp", "atk", "def", "spe", "spa", "spd"), st))
        e["bst"] = sum(st)
        e["hack_id"] = sid
        keep[k] = e
    ctx["species"] = keep
    ctx["hack_moves"] = {k: m for k, m in ctx["hack_moves"].items() if norm(m["name"]) in ids.mv}
    ctx["hack_items"] = {k: v for k, v in ctx["hack_items"].items() if norm(v) in ids.it}
    ctx["hack_abilities"] = {k: v for k, v in ctx["hack_abilities"].items() if norm(v) in ids.ab}
    ctx["types"] = [t for t in ctx["types"] if t in ids.ty]
    ctx["gen"] = 5   # Gen 3 engine with the expansion's split, hidden abilities and 255 EVs per stat
    return ctx


# ------------------------------------------------------------------ rosters from the hack
# lane X2: the trainer table is the gTrainers literal of the hack's own CreateNPCTrainerParty (the function that
# CB2_InitBattleInternal calls for opponents A and B before SetWildMonHeldItem), record layout read from that code
TRAINERS = {"scorched-silver": ("legacy44", 0x0836CD64, "CreateNPCTrainerParty 0x08038478 literal; 44-byte legacy records"),
            "super-mariomon": ("smm44", 0x08417360, "CreateNPCTrainerParty 0x0803D4A0: movs #44, muls, ldr =0x08417360"),
            "tre-johto": ("legacy40", 0x0857F6B0, "CreateNPCTrainerParty 0x0804D3D0 literal (the code's table; "
                                                  "0x08588C88 is record 959 of the same table, a name-count artefact)")}
def rosters(hd, ids):
    """Lane X2 roster (replaces H3's byte-window walk): command-aware disassembly of each battle's won script
    (emlib: pokeemerald command lengths + the hack's own extra commands).
      Gym Leaders: every trainerbattle whose won script sets FLAG_BADGEnn_GET and that a map event reaches; one leader
        per (badge, trainer name), so hacks with two leader sets per badge (TRE Johto: its own and Kanto's) keep both.
      Elite Four: FLAG_DEFEATED_ELITE_4_* likewise (every difficulty variant of a member is one leader).
      Champion: the battles whose won script sets FLAG_IS_CHAMPION; else the battles in the rooms one warp past an
        Elite Four room in the same map group that are not Elite Four rooms (the League's own layout)."""
    import emlib as E
    E.setup(hd.key)
    rom = hd.rom
    tbs = [t for t in S.trainerbattles(rom) if t["type"] != 11]
    if hd.key in TRAINERS:
        lay, base, why = TRAINERS[hd.key]
        base -= S.GBA
        hit = sum(1 for t in set(x["tid"] for x in tbs) if S.trainer(rom, lay, base, t)["name"])
    else:
        hit, lay, base = S.locate_trainers(rom, [t["tid"] for t in tbs])
        why = "located by script trainer ids"
    if not base:
        return None, {"error": "trainer table not located"}
    fl = hd.c["flags"]
    badge = {v: int(k[10:12]) for k, v in fl.items() if re.match(r"FLAG_BADGE\d\d_GET$", k)}
    e4 = {v: k[22:] for k, v in fl.items() if k.startswith("FLAG_DEFEATED_ELITE_4_")}
    champ_flag = fl.get("FLAG_IS_CHAMPION")
    tmids = {v: int(k[2:]) for k, v in ids.it.items() if re.match(r"^TM\d\d\d?$", k)}
    mp = E.maps(hd)
    allmaps = {(g, n) for g, n, h in mp}
    where = E.reached_offsets(hd, mp, allmaps)
    info = {"trainer_table": "0x%08X" % (S.GBA + base), "layout": lay, "how": why, "name_hits": hit,
            "maps": len(mp), "script_commands_reached": len(where)}
    groups = collections.OrderedDict()
    for t in tbs:
        if t["off"] not in where:
            continue
        fs = {f for f, o in E.flags_set(rom, S.event_ptr(t) - S.GBA, limit=200)}
        rec = S.trainer(rom, lay, base, t["tid"])
        b = sorted({badge[f] for f in fs if f in badge})
        e = sorted({e4[f] for f in fs if f in e4})
        if b:
            groups.setdefault(("gym", b[0], rec["name"]), []).append((t, rec))
        elif e:
            groups.setdefault(("elite4", e[0], rec["name"]), []).append((t, rec))
        elif champ_flag in fs:
            groups.setdefault(("champion", 0, rec["name"]), []).append((t, rec))
    if not any(k[0] == "champion" for k in groups):
        e4maps = {where[t["off"]] for k, lst in groups.items() if k[0] == "elite4" for t, r in lst}
        idx = {(g, n): h for g, n, h in mp}
        battles = collections.defaultdict(list)
        for t in tbs:
            if t["type"] in (3, 10) and t["off"] in where:
                battles[where[t["off"]]].append(t)
        # the Hall of Fame: the map whose scripts set FLAG_IS_CHAMPION / FLAG_SYS_GAME_CLEAR; the Champion's room is
        # the league-group map with a battle that warps there (else: the first battle room past the Elite Four)
        hof = set()
        for g, n, kk, e, s0 in E.every_script(rom, mp):
            for o, op, bb in E.disasm(rom, s0, limit=300):
                if bb and op == 0x29 and E.u16(bb, 1) in (champ_flag, fl.get("FLAG_SYS_GAME_CLEAR")):
                    hof.add((g, n))
        swarp = collections.defaultdict(set)
        for g, n, kk, e, s0 in E.every_script(rom, mp):
            for o, op, bb in E.disasm(rom, s0, limit=300):
                if bb and op in E.SCRIPT_WARPS and len(bb) >= 3:
                    swarp[(g, n)].add((bb[1], bb[2]))
        lk = lambda m: (E.L.map_links(rom, idx[m]) | swarp[m]) if m in idx else set()
        room, best = None, 9
        for m in sorted(battles):
            if any(m[0] == x[0] for x in e4maps) and m not in e4maps:
                one = lk(m)
                d = 1 if one & hof else (2 if any(lk(x) & hof for x in one) else 9)
                if d < best:
                    room, best = m, d
        frontier, seen = ([], set()) if room else (list(e4maps), set(e4maps))
        for depth in range(3):
            nxt = []
            for m in frontier:
                for x in sorted(E.L.map_links(rom, idx[m])):
                    if x[0] == m[0] and x not in seen and x in idx:
                        seen.add(x)
                        nxt.append(x)
            hits = [m for m in nxt if battles.get(m)]
            if hits:
                room = hits[0]
                break
            frontier = nxt
        for t in battles.get(room, []):
            rec = S.trainer(rom, lay, base, t["tid"])
            groups.setdefault(("champion", 0, rec["name"]), []).append((t, rec))
        info["champion_rule"] = "the League room with a battle that warps to the Hall of Fame (the map that sets " \
                                "FLAG_IS_CHAMPION), else the first battle room within 3 warps of an Elite Four room: %s" % (room,)
    else:
        info["champion_rule"] = "won script sets FLAG_IS_CHAMPION"
    # a trainer whose party the game cannot build (species outside the hack's table) is a leftover record, not in play
    nsp = max(v for v in hd.c["species"].values() if isinstance(v, int) and v < 5000)
    dropped = []
    for k in list(groups):
        good = [(t, r) for t, r in groups[k] if (lambda ps: ps and all(0 < x <= nsp for x in ps))(S.party_species(rom, lay, r, hd.key))]
        if not good:
            dropped.append("%s %s %s" % k)
            del groups[k]
        else:
            groups[k] = good if len(good) == len(groups[k]) else groups[k]
    info["dropped_unbuildable_party"] = dropped
    order = {"gym": 0, "elite4": 1, "champion": 2}
    leaders = sorted(groups.items(), key=lambda kv: (order[kv[0][0]], str(kv[0][1]), kv[0][2]))
    tn = hd.type_names()
    out = []
    for (role, n, name), lst in leaders:
        tids = sorted({t["tid"] for t, r in lst})
        rec = lst[0][1]
        party = S.party_species(rom, lay, rec, hd.key)
        cnt = collections.Counter()
        for sp in party:
            if 0 < sp < 3000:
                a, b2 = hd.species_types(sp)
                cnt[a] += 1
                if b2 != a:
                    cnt[b2] += 1
        theme = [tn[t] for t, _ in cnt.most_common(2) if t in tn]
        reward = bagfull = None
        if role == "gym":
            for t, r in lst:
                cmds = [(o, op, bb) for o, op, bb in E.disasm(rom, S.event_ptr(t) - S.GBA, limit=300) if bb]
                for i, (o, op, bb) in enumerate(cmds):
                    if op == 0x1A and E.u16(bb, 1) == 0x8000 and E.u16(bb, 3) in tmids and i + 2 < len(cmds) and \
                            cmds[i + 1][1] == 0x1A and E.u16(cmds[i + 1][2], 1) == 0x8001 and cmds[i + 2][1] == 0x09:
                        reward = {"item_id": E.u16(bb, 3), "tm": tmids[E.u16(bb, 3)], "move": None,
                                  "from_script": "0x%08X" % (S.GBA + o)}
                        bagfull = S.bagfull_after(rom, o)
                        break
                if reward:
                    break
        key = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "leader%d" % len(out)
        k2 = "%s_%s" % ("gym%d" % n if role == "gym" else role, key)
        while any(x["key"] == k2 for x in out):
            k2 += "_b"
        out.append({"key": k2, "name": name, "role": role, "badge": n if role == "gym" else None,
                    "theme_types": [{"name": x, "id": hd.type_names_rev()[x]} for x in theme[:1]] if role != "champion" else "mixed",
                    "types": theme[:1] if role != "champion" else [],
                    "party_species": party, "trainer_ids": tids, "map": list(where[lst[0][0]["off"]]),
                    "sites": [{"off": "0x%06X" % t["off"], "type": t["type"], "tid": t["tid"]} for t, r in lst],
                    "reward": reward, "bagfull_script": "0x%08X" % bagfull if bagfull else None})
    return out, info


def type_names_rev(self):
    return {v: k for k, v in self.type_names().items()}


H.HackData.type_names_rev = type_names_rev


def generate(key):
    hd = H.HackData(key)
    ids = Ids(hd)
    ctx = context(hd, ids)
    roster, info = rosters(hd, ids)
    res = {"schema": "is2l-unc-rematch-teams/1", "tool": "x2gen.py 1.0 (lane H3)", "game": key, "gen": 3,
           "engine": hd.engine, "reference_source": hd.ref, "showdown_dex": "gen9 restricted to the hack",
           "seed": SEED, "teams_per_leader": TEAMS, "levels": {"by_round": RT.ROUND_LEVELS, "after": 255,
           "rule": "clamped at run time to the hack's own maximum level (CreateMon at 255 read back)"},
           "stats": "IVs 31, EVs 255 per stat (Gen 3 engine)", "id_sources": ids.source,
           "species_table": {"base": "0x%08X" % (H.GBA + hd.sp_base), "stride": hd.sp_stride, "how": hd.sp_how},
           "roster_source": info, "species_available": len(ctx["species"]), "leaders": [], "id_gaps": []}
    if roster is None:
        res["error"] = info["error"]
    else:
        for L in roster:
            rng = random.Random("%s|%s|%s" % (SEED, key, L["key"]))
            leader = {"types": L["types"] or ["Normal"], "key": L["key"]}
            teams = []
            for ti in range(TEAMS):
                trng = random.Random("%s|%s|%s|%d" % (SEED, key, L["key"], ti))
                if L["role"] == "champion" or not L["types"]:
                    party = RT.mixed_team(ctx, ids, leader, key, trng)
                else:
                    party, _, _ = RT.themed_team(ctx, ids, leader, key, trng)
                teams.append({"index": ti, "party": party})
            del rng
            L2 = dict(L)
            L2["teams"] = teams
            res["leaders"].append(L2)
    res["id_gaps"] = sorted(set(RT.id_gaps(res))) if res["leaders"] else []
    # facility pool
    pool = FP.build_pool(ctx, ids, key, POOL, SEED, RT.shape_mon)
    fac = {"schema": "is2l-unc-facility-pools/1", "tool": "x2gen.py 1.0 (lane H3)", "game": key, "gen": 3,
           "reference_source": hd.ref, "seed": SEED, "pool_size": len(pool), "id_sources": ids.source,
           "stats": "IVs 31, EVs 255 per stat", "pool": pool}
    fac["id_gaps"] = sorted(set(FP.gaps(pool, "pool")))
    return res, fac


def main(argv):
    out = argv[0]
    os.makedirs(out, exist_ok=True)
    for key in argv[1:]:
        res, fac = generate(key)
        json.dump(res, open(os.path.join(out, key + ".rematch.json"), "w"), indent=1)
        json.dump(fac, open(os.path.join(out, key + ".facility.json"), "w"), indent=1)
        print(key, "leaders", [(L["key"], L["types"], len(L["trainer_ids"]), (L["reward"] or {}).get("tm")) for L in res["leaders"]],
              res.get("error"), "gaps", len(res["id_gaps"]), len(fac["id_gaps"]), "species", res["species_available"])


if __name__ == "__main__":
    main(sys.argv[1:])
