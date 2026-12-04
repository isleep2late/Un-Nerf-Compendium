#!/usr/bin/env python3
"""Cross-checks the decomp-derived ids against Showdown's numbering, and the TM/reward checks in out/*.json."""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import idtables, rematch_teams
HERE = os.path.dirname(os.path.abspath(__file__))
out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")
for gen, game, dex in [(1, "red", "gen1"), (1, "yellow", "gen1"), (2, "crystal", "gen2"), (3, "emerald", "gen3"), (4, "heartgold", "gen4"), (9, "scarlet", "gen9")]:
    ctx = rematch_teams.load_context(dex, gen)
    ids = idtables.for_game(gen, game)
    snap = ctx["snap"]
    miss = {"species": [], "moves": [], "items": [], "abilities": []}
    mism = {"species": 0, "moves": 0, "items": 0, "abilities": 0}
    for k in ctx["species"]:
        v = ids.species_id(snap["species"][k])
        if v is None: miss["species"].append(k)
        elif gen in (2, 4) and v != snap["species"][k]["num"]: mism["species"] += 1
    for k in ctx["hack_moves"]:
        v = ids.move_id(snap["moves"][k])
        if v is None: miss["moves"].append(k)
        elif v != snap["moves"][k]["num"]: mism["moves"] += 1
    for k in ctx["hack_items"]:
        v = ids.item_id(snap["items"][k])
        if v is None: miss["items"].append(k)
        elif gen >= 4 and v != snap["items"][k]["num"]: mism["items"] += 1
    for k in ctx["hack_abilities"]:
        v = ids.ability_id(snap["abilities"][k])
        if v is None: miss["abilities"].append(k)
        elif v != snap["abilities"][k]["num"]: mism["abilities"] += 1
    print("%-9s gen %d  species %d moves %d items %d abilities %d | unresolved %s | differs from Showdown num %s" % (
        game, gen, len(ctx["species"]), len(ctx["hack_moves"]), len(ctx["hack_items"]), len(ctx["hack_abilities"]),
        {k: (len(v), v[:6]) for k, v in miss.items() if v}, {k: v for k, v in mism.items() if v}))
    if gen == 9:
        print("   gen9 internal sample:", {n: idtables._gen9_internal(ids._g9, n) for n in (906, 917, 925, 1000, 1025)})
bad = []
for f in sorted(x for x in glob.glob(os.path.join(out_dir, "*.json")) if os.path.basename(x).count(".") == 1):
    d = json.load(open(f))
    for ld in d["leaders"]:
        r = ld["reward"] or {}
        c = r.get("decomp_check")
        if c and not c["ok"]:
            bad.append((d["game"], ld["key"], r["tm"], r["move"], c["decomp_move"]))
        if ld["trainer_ref"] is None and d["gen"] <= 3:
            bad.append((d["game"], ld["key"], "trainer_ref unresolved"))
        if r.get("kind") == "z_crystal" and r.get("item_id") is None:
            bad.append((d["game"], ld["key"], "z crystal id"))
print("reward/trainer problems:", bad or "none")

# ── G0: facility pools, Academy Ace Tournament, SV tera, rematch sha256 ──────────────────
import hashlib
import facility_pools
want = dict(reversed(l.split()) for l in open(os.path.join(HERE, "logs", "out-sha256.txt")))
changed = [f for f, h in want.items() if hashlib.sha256(open(os.path.join(out_dir, f), "rb").read()).hexdigest() != h]
print("rematch out/<game>.json byte-identical to logs/out-sha256.txt: %d/%d%s" % (
    len(want) - len(changed), len(want), (" CHANGED " + ",".join(changed)) if changed else ""))
fac_bad = []
for g in facility_pools.FACILITIES:
    p = os.path.join(out_dir, g + ".facility.json")
    if not os.path.exists(p):
        fac_bad.append((g, "missing")); continue
    d = json.load(open(p))
    keys = [f["key"] for f in d["facilities"]]
    if keys != [f["key"] for f in facility_pools.FACILITIES[g]]:
        fac_bad.append((g, "facilities", keys))
    if d["id_gaps"]:
        fac_bad.append((g, "gaps", d["id_gaps"][:3]))
    if len(d["pool"]) != d["pool_size"]:
        fac_bad.append((g, "pool size"))
    for f in d["facilities"]:
        for t in f.get("teams", []):
            if len(t["party"]) != f["team_size"]:
                fac_bad.append((g, f["key"], "team", t["index"], len(t["party"])))
    print("%-16s facility pool %d species %d facilities %s" % (g, len(d["pool"]),
          len({(m["species"]["national"], m["species"].get("form", 0)) for m in d["pool"]}), ",".join(keys)))
for g in ("scarlet", "violet"):
    for kind in ("tournament", "tera"):
        p = os.path.join(out_dir, "%s.%s.json" % (g, kind))
        if not os.path.exists(p):
            fac_bad.append((g, kind, "missing")); continue
        d = json.load(open(p))
        if kind == "tournament":
            mons = [m for e in d["entrants"] for t in e["teams"] for m in t["party"]]
            if d["id_gaps"] or any(m["tera_type"]["id"] is None for m in mons):
                fac_bad.append((g, kind, "ids"))
            print("%-16s tournament entrants %d members %d" % (g, len(d["entrants"]), len(mons)))
        else:
            src = open(os.path.join(out_dir, d["source_file"]), "rb").read()
            if hashlib.sha256(src).hexdigest() != d["source_sha256"]:
                fac_bad.append((g, kind, "source sha"))
            n = sum(len(t["tera"]) for ld in d["leaders"] for t in ld["teams"])
            print("%-16s tera members %d" % (g, n))
print("facility/tournament/tera problems:", fac_bad or "none")
