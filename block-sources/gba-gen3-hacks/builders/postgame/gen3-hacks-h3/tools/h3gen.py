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

SEED = "is2l-unc-h3"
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
def rosters(hd, ids):
    rom = hd.rom
    tbs = S.trainerbattles(rom)
    hit, lay, base = S.locate_trainers(rom, [t["tid"] for t in tbs])
    if not base or hit < 0.8 * len(set(t["tid"] for t in tbs)):
        return None, {"error": "trainer table not located (best %s hits of %d ids, layout %s)" %
                      (hit, len(set(t['tid'] for t in tbs)), lay)}
    fl = hd.c["flags"]
    badge = {v: int(k[10:12]) for k, v in fl.items() if re.match(r"FLAG_BADGE\d\d_GET$", k)}
    e4 = {v: k[23:] for k, v in fl.items() if k.startswith("FLAG_DEFEATED_ELITE_4_")}
    tmids = {v: int(k[2:]) for k, v in ids.it.items() if re.match(r"^TM\d\d\d?$", k)}
    cls_champ = hd.c["trainers"].get("TRAINER_CLASS_CHAMPION")
    info = {"trainer_table": "0x%08X" % (S.GBA + base), "layout": lay, "name_hits": hit}
    groups = collections.OrderedDict()
    e4_max = 0
    for t in tbs:
        flags, _ = S.walk(rom, S.event_ptr(t), depth=0, window=0x40)
        rec = S.trainer(rom, lay, base, t["tid"])
        b = sorted({badge[f] for f, _ in flags if f in badge})
        e = sorted({e4[f] for f, _ in flags if f in e4})
        if b and t["type"] in (0, 1, 2, 3, 4, 6, 8):
            groups.setdefault(("gym", b[0], rec["name"]), []).append((t, rec))
        elif e and t["type"] == 3:
            groups.setdefault(("elite4", e[0], rec["name"]), []).append((t, rec))
            e4_max = max(e4_max, t["off"])
    # champion: CHAMPION-class no-intro battles after the Elite Four scripts
    if e4_max:
        for t in tbs:
            if t["type"] == 3 and 0 < t["off"] - e4_max < 0x3000:
                rec = S.trainer(rom, lay, base, t["tid"])
                if rec["class"] == cls_champ:
                    groups.setdefault(("champion", 0, rec["name"]), []).append((t, rec))
    # one leader per badge: the name group with the most battles whose class is shared by the other badges' picks
    leaders = []
    by_badge = collections.defaultdict(list)
    for (role, n, name), lst in groups.items():
        if role == "gym":
            by_badge[n].append((name, lst))
    cls_count = collections.Counter(rec["class"] for v in by_badge.values() for name, lst in v for t, rec in lst
                                    if t["type"] in (1, 8))
    for n in sorted(by_badge):
        cands = by_badge[n]
        cands.sort(key=lambda c: (-sum(1 for t, r in c[1] if t["type"] in (1, 3, 8) and cls_count[r["class"]] >= 3),
                                  -len(c[1])))
        name, lst = cands[0]
        leaders.append(("gym", n, name, lst))
    for (role, n, name), lst in groups.items():
        if role != "gym":
            leaders.append((role, n, name, lst))
    allrec = [(t, S.trainer(rom, lay, base, t["tid"])) for t in tbs]
    for i, (role, n, name, lst) in enumerate(leaders):
        have = {t["off"] for t, r in lst}
        cls = lst[0][1]["class"]
        offs = [t["off"] for t, r in lst]
        for t, r in allrec:
            if t["off"] not in have and r["name"] == name and r["class"] == cls and \
                    min(abs(t["off"] - o) for o in offs) < 0x400 and t["type"] in (1, 2, 3, 8):
                lst.append((t, r))
                have.add(t["off"])
    tn = hd.type_names()
    out = []
    for role, n, name, lst in leaders:
        tids = sorted({t["tid"] for t, r in lst})
        rec = lst[0][1]
        party = S.party_species(rom, lay, rec)
        cnt = collections.Counter()
        for sp in party:
            if 0 < sp < 3000:
                a, b = hd.species_types(sp)
                cnt[a] += 1
                if b != a:
                    cnt[b] += 1
        theme = [tn[t] for t, _ in cnt.most_common(2) if t in tn]
        reward = None
        bagfull = None
        if role == "gym":
            for t, r in lst:
                _, items = S.walk(rom, S.event_ptr(t), depth=2, window=0x180)
                tms = [(i, q, o) for i, q, o in items if i in tmids]
                if tms:
                    reward = {"item_id": tms[0][0], "tm": tmids[tms[0][0]], "move": None,
                              "from_script": "0x%08X" % (S.GBA + tms[0][2])}
                    bagfull = S.bagfull_after(rom, tms[0][2])
                    break
        key = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "leader%d" % len(out)
        out.append({"key": "%s_%s" % (role if role != "gym" else "gym%d" % n, key) if role != "champion" else "champion_" + key,
                    "name": name, "role": role, "badge": n if role == "gym" else None,
                    "theme_types": [{"name": x, "id": hd.type_names_rev()[x]} for x in theme[:1]] if role != "champion" else "mixed",
                    "types": theme[:1] if role != "champion" else [],
                    "party_species": party, "trainer_ids": tids,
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
    res = {"schema": "is2l-unc-rematch-teams/1", "tool": "h3gen.py 1.0 (lane H3)", "game": key, "gen": 3,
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
    fac = {"schema": "is2l-unc-facility-pools/1", "tool": "h3gen.py 1.0 (lane H3)", "game": key, "gen": 3,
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
