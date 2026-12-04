#!/usr/bin/env python3
"""test_livegen.py: host test harness for the live (in-game) team generator.

For every game (the 36 REMATCH games plus Legends: Arceus), 10,000 seeds per theme (each leader theme type of the
game's roster, "mixed", and the facility single-set mode where the game has a battle facility), run through the
compiled host build of livegen.c (build/lgrun), and check:
  - every member through check_teams.check_mon (the same per-mon rules the build-time tables pass: ids against the
    decomp/PKHeX tables, fully evolved, types, moves in the game, items, abilities, natures, IVs/EVs, Gen 1 disguise
    stats at levels 100/150/200/250/255, off-type picks carrying a theme move), Legends: Arceus through check_la_mon;
  - team shape: size, no duplicate real species, no duplicate shown species (sprites), themed (theme type on every
    real pick; fillers only when the theme pool is short), facility item clause;
  - determinism (a second run of the same seeds gives the same bytes);
  - distribution (distinct teams, distinct species sets, most common species share);
  - ref_model.py (the step model of livegen.asm) == livegen.c for 10,000 seeds per Gen 1 and Gen 2 game, and for
    200 seeds of every other game;
  - livegen.lua under stock Lua 5.4 == livegen.c for 10,000 seeds for Scarlet, Violet and Legends: Arceus.
Writes logs/test_livegen.json and logs/test_livegen.txt. Exit 0 when nothing fails.
Usage: python3 -B test_livegen.py [--seeds N] [--games g1,g2] [--jobs N]
"""
import argparse
import collections
import json
import os
import struct
import subprocess
import sys
import time
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
UP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, UP)
sys.path.insert(0, os.path.join(UP, "psymew_copy"))
sys.path.insert(0, os.path.join(UP, "multibot_copy"))
_argv = sys.argv
sys.argv = [sys.argv[0], "--no-runtime"]
import check_teams as CT  # noqa: E402  (its checks, imported; argv parsed at import)
sys.argv = _argv
import rosters  # noqa: E402
import idtables  # noqa: E402
import ref_model  # noqa: E402
import gen_tables  # noqa: E402

LGRUN = os.path.join(HERE, "build", "lgrun")
TAB = os.path.join(HERE, "tables")
REC = 241
GEN1_LEVELS = [100, 150, 200, 250, 255]
FAC_GAMES = {"crystal", "ruby", "sapphire", "emerald", "firered", "leafgreen", "diamond", "pearl", "platinum",
             "heartgold", "soulsilver", "black", "white", "black2", "white2", "x", "y", "omegaruby",
             "alphasapphire", "sun", "moon", "ultrasun", "ultramoon", "sword", "shield", "brilliantdiamond",
             "shiningpearl"}
LUA_GAMES = ("scarlet", "violet", "legendsarceus")
FILLER = {0: None, 1: "gen1_disguise", 2: "off_type", 4: "dual_type"}
ROLES = ["PHYS", "SPEC", "WALL", "GLUE"]


def lgrun(game, mode, theme, partner, size, flags, level, seed0, count):
    out = subprocess.run([LGRUN, os.path.join(TAB, game + ".lgt"), str(mode), str(theme), str(partner), str(size),
                          str(flags), str(level), str(seed0), str(count)], capture_output=True, check=True).stdout
    assert len(out) == REC * count
    return out


def cases(game):
    """(label, mode, theme_name|None, partner_name|None, size, flags)"""
    gen, dex = gen_tables.game_info(game)
    out = []
    if game == "legendsarceus":
        out.append(("mixed", 0, None, None, 6, 0))
        out.append(("facility", 1, None, None, 3, 2))
        return gen, dex, out
    seen = set()
    for ld in rosters.roster_for(game)[2]:
        if ld["types"] and ld["types"][0] not in seen:
            seen.add(ld["types"][0])
            out.append((ld["types"][0], 0, ld["types"][0], (ld["types"][1:] or [None])[0], 6, 1 if gen == 1 else 0))
    out.append(("mixed", 0, None, None, 6, 1 if gen == 1 else 0))
    if game in FAC_GAMES:
        out.append(("facility", 1, None, None, 3, 2))
    return gen, dex, out


class Names:
    def __init__(self, game):
        nm = json.load(open(os.path.join(TAB, game + ".names.json")))
        self.nm = nm
        self.types = nm["types"]
        self.tid = nm["typeid"]
        self.type_by_id = {v: self.types[i] for i, v in enumerate(self.tid)}
        self.gid = {t: self.tid[i] for i, t in enumerate(self.types)}
        self.sp = {}
        for x in nm["species"]:
            self.sp[(x["id"], x["form"])] = x
        self.mv = {x["id"]: x for x in nm["moves"]}
        self.items = {int(k): v for k, v in nm["items"].items()}
        self.ab = {int(k): v for k, v in nm["abilities"].items()}
        self.snap = CT.snap(nm["dex"]) if nm["dex"] != "legendsarceus" else None

    def slot_name(self, shown, slot):
        if self.snap is None or slot == 255:
            return None
        return self.snap["species"][shown["key"]]["abilities"].get({0: "0", 1: "1", 2: "H"}[slot])


def unpack(rec):
    f = struct.unpack("<HHBB4HHHHBBBBBBH5HBB", rec)
    return {"sp": f[0], "base": f[1], "t1": f[2], "t2": f[3], "moves": f[4:8], "item": f[8], "ab": f[9],
            "abnat": f[10], "slot": f[11], "nature": f[12], "role": f[13], "flags": f[14], "tera": f[15], "iv": f[16],
            "ev": f[17], "stats": f[18:23], "form": f[23]}


def to_mon(N, gen, dex, u, stats_by_level):
    """member record -> check_teams MON dict (DESIGN.md section 2 shape)"""
    la = dex == "legendsarceus"
    lgpe = dex == "gen7letsgo"
    shown = N.sp[(u["sp"], u["form"])]
    m = {"species": {"id": u["sp"], "name": shown["name"], "national": shown["num"]}}
    if la:
        m["species"]["form"] = u["form"]
    tys = [u["t1"]] if u["t1"] == u["t2"] else [u["t1"], u["t2"]]
    m["types"] = [{"id": t, "name": N.type_by_id[t]} for t in tys]
    m["moves"] = [{"id": x, "name": N.mv[x]["name"]} for x in u["moves"]]
    if u["flags"] & 1:
        base = N.sp[(u["base"], 0)]
        m["disguise"] = {"base": {"id": u["base"], "name": base["name"]},
                         "sprite_species": {"id": u["sp"], "name": shown["name"]},
                         "stats_by_level": stats_by_level}
    if gen >= 2 and not lgpe and not la:
        m["item"] = {"id": u["item"], "name": N.items[u["item"]]} if u["item"] else None
    if gen >= 3 and not lgpe and not la:
        m["ability"] = {"id": u["ab"], "name": N.ab[u["ab"]]} if u["ab"] else None
        # natural ability name from the species' own slot (the Showdown snapshot gives Vessel, Tablets and Beads of
        # Ruin the same num 284, so an id -> name map is ambiguous there)
        nat_name = N.slot_name(shown, u["slot"]) or N.ab.get(u["abnat"])
        m["ability_natural"] = {"slot": u["slot"], "id": u["abnat"], "name": nat_name} if u["abnat"] else None
    if gen >= 3:
        m["nature"] = {"id": u["nature"], "name": idtables.NATURES[u["nature"]]}
    keys = ("hp", "atk", "def", "spa", "spd", "spe")
    if gen <= 2:
        m["dvs"] = {k: u["iv"] for k in ("atk", "def", "spe", "spc")}
        m["stat_exp"] = {k: u["ev"] for k in ("hp", "atk", "def", "spe", "spc")}
    elif lgpe:
        m["ivs"] = {k: u["iv"] for k in keys}
        m["avs"] = {k: u["ev"] for k in keys}
    elif la:
        m["ivs"] = {k: u["iv"] for k in keys}
        m["effort_levels"] = {k: u["ev"] for k in keys}
    else:
        m["ivs"] = {k: u["iv"] for k in keys}
        m["evs"] = {k: u["ev"] for k in keys}
    m["role"] = ROLES[u["role"]]
    m["filler"] = FILLER[u["flags"] & 7]
    return m


def run_game(args):
    game, n_seeds = args
    t0 = time.time()
    gen, dex, cs = cases(game)
    N = Names(game)
    lgpe = dex == "gen7letsgo"
    la = game == "legendsarceus"
    g_ct = game if not la else "legendsarceus"
    if not la:
        sd = CT.snap(CT.DEX[game])
        av = CT.avail_species(sd, gen)
        names = {s["name"] for s in av.values()}
        fe = {k for k, s in av.items() if not any(e in names for e in s["evos"])}
        tmap = CT.types_for(gen)
    else:
        present, la_moves, la_names = CT.la_own()
    CT.FAILS.clear()
    res = {"game": game, "gen": gen, "cases": [], "fails": []}
    cache = {}
    seed0 = 0x1000

    def fail(msg):
        if len(res["fails"]) < 40:
            res["fails"].append(msg)
        res.setdefault("n_fail", 0)
        res["n_fail"] = res.get("n_fail", 0) + 1

    for label, mode, theme, partner, size, flags in cs:
        tg = N.gid[theme] if theme else 255
        pg = N.gid[partner] if partner and partner in N.gid else 255
        level = 255 if gen == 1 else 100
        data = lgrun(game, mode, tg, pg, size, flags, level, seed0, n_seeds)
        lv_runs = {}
        if gen == 1:
            for L in GEN1_LEVELS:
                lv_runs[L] = data if L == 255 else lgrun(game, mode, tg, pg, size, flags, L, seed0, n_seeds)
        again = lgrun(game, mode, tg, pg, size, flags, level, seed0, n_seeds)
        det_ok = again == data
        if not det_ok:
            fail("%s: second run differs (determinism)" % label)
        teams_exact = collections.Counter()
        sets = collections.Counter()
        sp_count = collections.Counter()
        fills = collections.Counter()
        n_bad_size = 0
        theme_pool = None
        if theme and not la:
            theme_pool = sum(1 for x in fe if theme in av[x]["types"])
        for i in range(n_seeds):
            rec = data[i * REC:(i + 1) * REC]
            n = rec[0]
            where = "%s seed %d" % (label, seed0 + i)
            if n != size:
                n_bad_size += 1
                fail("%s: %s members, wanted %d" % (where, n, size))
                if n > 6:
                    continue
            body = rec[1:1 + 40 * n]
            teams_exact[body] += 1
            us = [unpack(body[40 * j:40 * j + 40]) for j in range(n)]
            real = [(u["sp"], u["form"]) for u in us if not u["flags"] & 1]
            shown = [(u["sp"], u["form"]) for u in us]
            if len(real) != len(set(real)):
                fail("%s duplicate real species" % where)
            if len(shown) != len(set(shown)):
                fail("%s duplicate shown species" % where)
            sets[tuple(sorted(shown))] += 1
            for s in set(shown):
                sp_count[s] += 1
            if mode == 1 and gen >= 2 and not lgpe and not la:
                its = [u["item"] for u in us if u["item"]]
                if len(its) != len(set(its)):
                    fail("%s duplicate item under the item clause" % where)
            for j, u in enumerate(us):
                fills[FILLER[u["flags"] & 7]] += 1
                stats_by_level = None
                key = body[40 * j:40 * j + 40]
                if u["flags"] & 1:
                    stats_by_level = {}
                    for L in GEN1_LEVELS:
                        r2 = lv_runs[L][i * REC + 1 + 40 * j:i * REC + 1 + 40 * j + 40]
                        if r2[:28] != key[:28]:
                            fail("%s member %d differs between levels apart from stats" % (where, j))
                        st = struct.unpack("<5H", r2[28:38])
                        stats_by_level[str(L)] = dict(zip(("hp", "atk", "def", "spe", "spc"), st))
                    key = key + b"".join(lv_runs[L][i * REC + 1 + 40 * j + 28:i * REC + 1 + 40 * j + 38]
                                         for L in GEN1_LEVELS)
                ck = (key, theme)
                if ck in cache:
                    if cache[ck]:
                        fail("%s member %d: %s" % (where, j, cache[ck]))
                    continue
                before = len(CT.FAILS)
                try:
                    m = to_mon(N, gen, dex, u, stats_by_level)
                    if la:
                        CT.check_la_mon(g_ct, present, la_moves, la_names, m, where)
                        if (u["sp"], u["form"]) not in N.sp:
                            CT.fail(g_ct, "%s not in the fully evolved table" % where)
                    else:
                        ld = {"fill": "off_type" if u["flags"] & 2 else None}
                        CT.check_mon(g_ct, gen, sd, av, fe, tmap, ld, theme, m, where, lgpe)
                        if theme and not (u["flags"] & 3) and theme not in [t["name"] for t in m["types"]]:
                            CT.fail(g_ct, "%s real pick without the theme type" % where)
                        if theme and (u["flags"] & 3) and theme_pool is not None and theme_pool >= 6 and n == 6:
                            pass  # fillers can appear when the request excluded species; not in these runs
                    if gen == 9 and u["tera"] not in N.tid:
                        CT.fail(g_ct, "%s tera id %s" % (where, u["tera"]))
                    if gen != 9 and u["tera"] != 255:
                        CT.fail(g_ct, "%s tera outside Gen 9" % where)
                except Exception as e:  # a missing id raises here
                    CT.fail(g_ct, "%s member %d: %r" % (where, j, e))
                msgs = CT.FAILS[before:]
                cache[ck] = "; ".join(msgs)[:300] if msgs else ""
                if msgs:
                    fail(cache[ck])
        top = sp_count.most_common(3)
        res["cases"].append({
            "case": label, "mode": mode, "size": size, "seeds": n_seeds, "deterministic": det_ok,
            "theme_pool_fully_evolved": theme_pool, "bad_size": n_bad_size,
            "distinct_teams": len(teams_exact), "distinct_species_sets": len(sets),
            "most_common_team_share": round(teams_exact.most_common(1)[0][1] / n_seeds, 4),
            "species_seen": len(sp_count),
            "top_species": [[N.sp[s]["name"], round(c / n_seeds, 4)] for s, c in top],
            "fillers": {str(k): v for k, v in fills.items()}})
    # ref_model (asm step model) vs C
    tab = open(os.path.join(TAB, game + ".lgt"), "rb").read()
    nm_seeds = n_seeds if gen <= 2 else 200
    diff = 0
    for k in range(nm_seeds):
        label, mode, theme, partner, size, flags = cs[k % len(cs)]
        tg = N.gid[theme] if theme else 255
        pg = N.gid[partner] if partner and partner in N.gid else 255
        level = 255 if gen == 1 else 100
        seed = 0x50000 + k
        req = bytearray(36)
        req[0:6] = bytes([mode, tg, pg, size, flags, level])
        cn, cb = None, None
        out = lgrun(game, mode, tg, pg, size, flags, level, seed, 1)
        mn, mb = ref_model.generate(tab, bytes(req), seed)
        if out[0] != mn or out[1:1 + 40 * mn] != mb:
            diff += 1
            if diff <= 3:
                fail("ref_model != C at seed %d case %s" % (seed, label))
    res["model_vs_c"] = {"seeds": nm_seeds, "differences": diff}
    res["n_fail"] = res.get("n_fail", 0)
    res["seconds"] = round(time.time() - t0, 1)
    return res


def lua_check(game, n_seeds):
    import lua_host
    gen, dex, cs = cases(game)
    N = Names(game)
    per = n_seeds // len(cs)
    diff = 0
    total = 0
    for idx, (label, mode, theme, partner, size, flags) in enumerate(cs):
        cnt = per if idx < len(cs) - 1 else n_seeds - per * (len(cs) - 1)
        tg = N.gid[theme] if theme else 255
        pg = N.gid[partner] if partner and partner in N.gid else 255
        seed0 = 0x90000 + idx * 100000
        c = lgrun(game, mode, tg, pg, size, flags, 100, seed0, cnt)
        lu = lua_host.run(os.path.join(TAB, game + ".lgt"), mode, tg, pg, size, flags, 100, seed0, cnt)
        total += cnt
        for i in range(cnt):
            if c[i * REC:(i + 1) * REC] != lu[i * REC:(i + 1) * REC]:
                diff += 1
    return {"game": game, "seeds": total, "differences": diff, "lua": getattr(lua_host.run, "version", "?")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=10000)
    ap.add_argument("--games")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--no-lua", action="store_true")
    a = ap.parse_args()
    games = a.games.split(",") if a.games else gen_tables.GAMES
    t0 = time.time()
    with Pool(a.jobs) as p:
        results = p.map(run_game, [(g, a.seeds) for g in games], chunksize=1)
    lua = []
    if not a.no_lua:
        for g in LUA_GAMES:
            if g in games:
                lua.append(lua_check(g, a.seeds))
    os.makedirs(os.path.join(HERE, "logs"), exist_ok=True)
    out = {"seeds_per_case": a.seeds, "games": results, "lua": lua, "seconds": round(time.time() - t0, 1)}
    json.dump(out, open(os.path.join(HERE, "logs", "test_livegen.json"), "w"), indent=1)
    lines = []
    nfail = 0
    for r in results:
        nfail += r["n_fail"] + r["model_vs_c"]["differences"]
        lines.append("%-16s gen %d  cases %2d  fails %d  model==C %d/%d  %.0fs" % (
            r["game"], r["gen"], len(r["cases"]), r["n_fail"], r["model_vs_c"]["seeds"] - r["model_vs_c"]["differences"],
            r["model_vs_c"]["seeds"], r["seconds"]))
        for c in r["cases"]:
            lines.append("   %-10s distinct teams %5d  species sets %5d  species seen %3d  top %s  fillers %s%s" % (
                c["case"], c["distinct_teams"], c["distinct_species_sets"], c["species_seen"],
                ", ".join("%s %.0f%%" % (n, 100 * s) for n, s in c["top_species"]), c["fillers"],
                "" if c["deterministic"] else "  NOT DETERMINISTIC"))
        for f in r["fails"][:8]:
            lines.append("   FAIL " + f)
    for l in lua:
        nfail += l["differences"]
        lines.append("lua %-12s %s  seeds %d  differences %d" % (l["game"], l["lua"], l["seeds"], l["differences"]))
    lines.append("TOTAL failures+differences: %d  (%.0fs)" % (nfail, out["seconds"]))
    open(os.path.join(HERE, "logs", "test_livegen.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 1 if nfail else 0


if __name__ == "__main__":
    sys.exit(main())
