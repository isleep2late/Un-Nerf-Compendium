#!/usr/bin/env python3
"""check_livegen.py: independent checker for the live (in-game) team generator. Separate from test_livegen.py:
it does not import check_teams, ref-model results or the .names.json files; legality is judged from the Showdown
snapshots (data/showdown-<dex>.json), the game id tables (idtables.py) and, for Legends: Arceus, PKHeX personal_la.

Parts (each writes into logs/check_livegen.json and logs/check_livegen.txt):
  build    build outputs exist, sizes match logs/build_sizes.txt, blob == ELF .text, entry at 0, freestanding
           (no undefined symbols, no .data/.bss/.rodata, only PC-relative relocations, no svc), static stack use
  legal    host build (its own ctypes library from livegen.c) over fresh random seeds, every game, EVERY type as a
           theme, mixed, facility (random size, random exclusions, item clause), Gen 1 disguise stats at 100..255
  equal    the same first 1,000 seeds per game: livegen.c == ref_model.py; == livegen.lua (stock Lua 5.4) for
           Scarlet, Violet, Legends: Arceus; == livegen.asm EXECUTED by check_sm83.py for the Gen 1-2 games
  fuzz     an ASan/UBSan build over random request bytes on every table (no out-of-bounds, no UB, no crash)
Usage: python3 -B check_livegen.py [--seeds N] [--eq N] [--asm N] [--jobs J] [--parts build,legal,equal,fuzz]
"""
import argparse
import ctypes
import json
import os
import random
import re
import struct
import subprocess
import sys
import time
import zlib
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
UP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, UP)
sys.path.insert(0, os.path.join(UP, "psymew_copy"))
import idtables  # noqa: E402
import rosters  # noqa: E402

B = os.path.join(HERE, "build")
CK = os.path.join(B, "check")
TAB = os.path.join(HERE, "tables")
GAMES = list(rosters.GAMES) + ["legendsarceus"]
FAC = {"crystal", "ruby", "sapphire", "emerald", "firered", "leafgreen", "diamond", "pearl", "platinum",
       "heartgold", "soulsilver", "black", "white", "black2", "white2", "x", "y", "omegaruby", "alphasapphire",
       "sun", "moon", "ultrasun", "ultramoon", "sword", "shield", "brilliantdiamond", "shiningpearl",
       "legendsarceus"}
GEN1_LEVELS = [100, 150, 200, 250, 255]
SP_MAX = {1: 151, 2: 251, 3: 386, 4: 493, 5: 649, 6: 721, 7: 809, 8: 905, 9: 1025}


def bad_moves():
    src = open(os.path.join(UP, "psymew_copy", "romhack_team.py")).read()
    m = re.search(r"BAD_MOVES = \{(.*?)\}", src, re.S)
    return set(re.findall(r'"(\w+)"', m.group(1)))


# ───────────────────────── game knowledge (independent of gen_tables / names.json) ─────────────────────────
class Game:
    def __init__(self, game):
        self.game = game
        if game == "legendsarceus":
            self._la()
            return
        gen, dex, roster = rosters.GAMES[game]
        self.gen, self.dex, self.roster = gen, dex, roster
        self.lgpe = dex == "gen7letsgo"
        self.la = False
        snap = json.load(open(os.path.join(UP, "data", "showdown-%s.json" % dex)))
        self.snap = snap
        ids = idtables.for_game(gen, game)
        self.types = dict(ids.types)                     # name -> game id
        self.tname = {v: k for k, v in self.types.items()}
        avail = {k: s for k, s in snap["species"].items()
                 if s["isNonstandard"] is None and s["num"] > 0 and not s["forme"] and s["gen"] <= gen
                 and s["num"] <= SP_MAX[gen] and not s["battleOnly"]}
        names = {s["name"] for s in avail.values()}
        self.sp = {}                                      # game id -> species dict (+ fe)
        for k, s in avail.items():
            gid = ids.species_id(s)
            if gid is None:
                continue
            fe = not any(e in names for e in s["evos"])
            self.sp[gid] = dict(s, key=k, fe=fe)
        self.mewtwo = next((g for g, s in self.sp.items() if s["key"] == "mewtwo"), None)
        self.mew = next((g for g, s in self.sp.items() if s["key"] == "mew"), None)
        self.mv = {}
        for k, m in snap["moves"].items():
            if m["isNonstandard"] is not None or m["isZ"] or m["isMax"] or m["gen"] > gen or k == "struggle":
                continue
            gid = ids.move_id(m)
            if gid:
                self.mv[gid] = m
        self.items, self.ab = {}, {}
        if gen >= 2 and not self.lgpe:
            for k, it in snap["items"].items():
                if it["isNonstandard"] is None and it["gen"] <= gen:
                    gid = ids.item_id(it)
                    if gid:
                        self.items[gid] = it
        if gen >= 3 and not self.lgpe:
            ruin = {"vesselofruin": 284, "swordofruin": 285, "tabletsofruin": 286, "beadsofruin": 287}
            for k, a in snap["abilities"].items():
                if a["isNonstandard"] is None and a["gen"] <= gen:
                    gid = ruin[k] if (gen >= 9 and k in ruin) else ids.ability_id(a)
                    if gid:
                        self.ab.setdefault(gid, []).append(a)
        self.abid = {}
        for gid, lst in self.ab.items():
            for a in lst:
                self.abid[a["name"]] = gid

    def _la(self):
        import facility_pools as FP
        self.gen, self.dex, self.la, self.lgpe, self.roster = 8, "legendsarceus", True, False, []
        ents, learn, shop, _ = FP.la_tables()
        present = [e for e in ents if e["present"] and e["species"] > 0]
        t6 = list(idtables.GEN6_TYPES)
        self.types = {t: i for i, t in enumerate(t6)}
        self.tname = {i: t for i, t in enumerate(t6)}
        self.la_present = {}
        for e in present:
            self.la_present[(e["species"], e["form"])] = e
        self.la_moves = set(shop)
        for e in present:
            if e["index"] < len(learn):
                self.la_moves.update(learn[e["index"]])
        self.la_moves.discard(0)
        snap = json.load(open(os.path.join(UP, "data", "showdown-gen9.json")))
        self.snap = snap
        self.evos_by_num = {}
        nums_present = {k[0] for k in self.la_present}
        name_num = {s["name"]: s["num"] for s in snap["species"].values()}
        for s in snap["species"].values():
            if not s["forme"]:
                self.evos_by_num[s["num"]] = [name_num[e] for e in s["evos"] if e in name_num]
        self.la_fe = {n: not any(x in nums_present for x in self.evos_by_num.get(n, [])) for n in nums_present}
        self.mv_by_num = {m["num"]: m for m in snap["moves"].values()}
        self.sp, self.mv, self.items, self.ab = {}, {}, {}, {}
        self.mewtwo = self.mew = None

    def theme_pool(self, tid):
        return [g for g, s in self.sp.items() if s["fe"] and self.tname.get(tid) in s["types"]]


def cases(G):
    """(label, mode, theme gid, partner gid, size, flags, level)"""
    out = []
    g1 = 1 if G.gen == 1 else 0
    partners = {}
    for ld in G.roster:
        if ld["types"]:
            partners.setdefault(ld["types"][0], set()).add((ld["types"][1:] or [None])[0])
    if not G.la:
        for tname, tid in sorted(G.types.items(), key=lambda x: x[1]):
            ps = sorted(partners.get(tname, {None}), key=lambda x: x or "")
            for p in ps:
                out.append(("theme:%s/%s" % (tname, p), 0, tid, G.types[p] if p else 255, 6, g1))
            if G.gen == 1:
                out.append(("theme:%s/nodisguise" % tname, 0, tid, 255, 6, 0))
    out.append(("mixed", 0, 255, 255, 6, g1))
    if G.game in FAC:
        out.append(("facility", 1, 255, 255, 3, 2))
    return out


# ───────────────────────── host library ─────────────────────────
def lib():
    so = os.path.join(CK, "liblg.so")
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(os.path.join(HERE, "livegen.c")):
        subprocess.run(["gcc", "-std=c99", "-O2", "-fPIC", "-shared", "-o", so, os.path.join(HERE, "livegen.c")],
                       check=True)
    L = ctypes.CDLL(so)
    L.lg_generate.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_void_p]
    return L


def mkreq(mode, theme, partner, size, flags, level, seed, exsp=(), exit_=()):
    q = bytearray(36)
    q[0:6] = bytes([mode, theme, partner, size, flags, level])
    q[6], q[7] = len(exsp), len(exit_)
    struct.pack_into("<I", q, 8, seed & 0xFFFFFFFF)
    for i, v in enumerate(exsp):
        struct.pack_into("<H", q, 12 + 2 * i, v)
    for i, v in enumerate(exit_):
        struct.pack_into("<H", q, 24 + 2 * i, v)
    return bytes(q)


def run_c(L, tab, req):
    out = ctypes.create_string_buffer(b"\xEE" * 260, 260)
    n = L.lg_generate(tab, req, out, None, None)
    if out.raw[240:260] != b"\xEE" * 20:
        n = -99   # wrote past the 240-byte output
    return n, out.raw[:240]


def unpack(rec):
    f = struct.unpack("<HHBB4HHHHBBBBBBH5HBB", rec)
    return {"sp": f[0], "base": f[1], "t1": f[2], "t2": f[3], "moves": f[4:8], "item": f[8], "ab": f[9],
            "abnat": f[10], "slot": f[11], "nature": f[12], "role": f[13], "flags": f[14], "tera": f[15],
            "iv": f[16], "ev": f[17], "stats": f[18:23], "form": f[23], "pad": f[24]}


def gen1_stat(base, lv, hp):
    v = ((base + 15) * 2 + 63) * lv // 100 + (lv + 10 if hp else 5)
    return min(v, 999)


# ───────────────────────── legality ─────────────────────────
def check_member(G, u, ctx, fails, info):
    gen, where = G.gen, ctx["where"]

    def bad(msg):
        if len(fails) < 400:
            fails.append("%s %s: %s" % (G.game, where, msg))
        ctx["nfail"] += 1

    if u["pad"] != 0:
        bad("pad byte %d" % u["pad"])
    if u["role"] > 3:
        bad("role %d" % u["role"])
    mv = [m for m in u["moves"]]
    if 0 in mv or len(set(mv)) != 4:
        bad("moves %s (missing or duplicate)" % (mv,))
    if G.la:
        key = (u["sp"], u["form"])
        e = G.la_present.get(key)
        if not e:
            bad("species %s form %s not in Legends: Arceus" % key)
            return
        if not G.la_fe.get(u["sp"], False):
            bad("species %d not fully evolved in LA" % u["sp"])
        want = [e["types"][0], e["types"][1]]
        if [u["t1"], u["t2"]] != want:
            bad("types %s != personal_la %s" % ([u["t1"], u["t2"]], want))
        for m in mv:
            if m not in G.la_moves:
                bad("move %d not in LA" % m)
        if u["item"] or u["ab"] or u["abnat"] or u["slot"] != 255 or u["tera"] != 255:
            bad("item/ability/tera in LA")
        if u["iv"] != 31 or u["ev"] != 10 or u["nature"] > 24:
            bad("iv/effort/nature %d/%d/%d" % (u["iv"], u["ev"], u["nature"]))
        if u["sp"] in ctx["shown"]:
            bad("duplicate species %d" % u["sp"])
        ctx["shown"].add(u["sp"])
        ctx["real_theme"] += 1
        return
    s = G.sp.get(u["sp"])
    disg = bool(u["flags"] & 1)
    if s is None:
        bad("species id %d does not exist in the game" % u["sp"])
        return
    if not s["fe"]:
        bad("%s is not fully evolved" % s["name"])
    if u["sp"] in ctx["shown"]:
        bad("duplicate shown species %s" % s["name"])
    ctx["shown"].add(u["sp"])
    if u["form"] != 0:
        bad("form %d outside LA" % u["form"])
    types_g = [G.types[t] for t in s["types"]]
    if disg:
        if gen != 1 or not ctx["flags"] & 1:
            bad("disguise outside Gen 1 / without the flag")
        if u["base"] not in (G.mewtwo, G.mew):
            bad("disguise base %d is not Mewtwo/Mew" % u["base"])
        if u["sp"] in (G.mewtwo, G.mew):
            bad("disguise sprite is Mewtwo/Mew")
        b = G.sp[u["base"]]["baseStats"]
        lv = ctx["level"] or 100
        want = [gen1_stat(b["hp"], lv, 1), gen1_stat(b["atk"], lv, 0), gen1_stat(b["def"], lv, 0),
                gen1_stat(b["spe"], lv, 0), gen1_stat(b["spa"], lv, 0)]
        if list(u["stats"]) != want:
            bad("disguise stats %s != CalcStat %s at L%d" % (list(u["stats"]), want, lv))
        if u["t1"] not in G.tname or u["t2"] not in G.tname:
            bad("disguise type ids %d/%d" % (u["t1"], u["t2"]))
        if ctx["theme"] != 255 and u["t1"] != ctx["theme"]:
            bad("themed disguise primary type %d != theme %d" % (u["t1"], ctx["theme"]))
        ctx["disg"] += 1
        stab_ok = {u["t1"], u["t2"]}
    else:
        if u["base"] != u["sp"]:
            bad("base %d != species %d" % (u["base"], u["sp"]))
        if any(u["stats"]):
            bad("stats written for a non-disguise")
        want = [types_g[0], types_g[-1]]
        if [u["t1"], u["t2"]] != want:
            bad("types %s != %s" % ([u["t1"], u["t2"]], want))
        if ctx["theme"] != 255:
            if ctx["theme"] in types_g:
                if u["flags"] & 2:
                    bad("off_type flag on a theme species")
                ctx["real_theme"] += 1
            elif not u["flags"] & 2:
                bad("%s lacks theme type and is not declared filler" % s["name"])
            else:
                ctx["offtype"] += 1
                if not any(G.types[G.mv[m]["type"]] == ctx["theme"] for m in mv if m in G.mv):
                    if any(G.types.get(x["type"]) == ctx["theme"] and x["category"] != "Status" and x["basePower"]
                           and x["id"] not in ctx["bad_moves"] for x in G.mv.values()):
                        bad("off-type filler %s carries no theme move" % s["name"])
                    else:
                        info["no_theme_move_exists"] = info.get("no_theme_move_exists", 0) + 1
        if u["flags"] & 4 and gen < 2:
            bad("dual_type flag in Gen 1")
        stab_ok = set(types_g)
    for m in mv:
        if gen == 1 and not 1 <= m <= 164:
            bad("Gen 1 move id %d outside 1..164 (glitch range / Struggle)" % m)
        if gen == 2 and (not 1 <= m <= 251 or m == 165):
            bad("Gen 2 move id %d outside 1..251 or Struggle" % m)
        if m not in G.mv:
            bad("move id %d does not exist in the game" % m)
            continue
        if G.mv[m]["id"] in ctx["bad_moves"] and G.mv[m]["category"] != "Status":
            bad("PsyMew BAD_MOVES move %s" % G.mv[m]["name"])
    dmg = [m for m in mv if m in G.mv and G.mv[m]["category"] != "Status"]
    if not dmg:
        bad("no damaging move")
    if ctx["mode"] == 0 and ctx["theme"] == 255 and dmg and not any(G.types[G.mv[m]["type"]] in stab_ok for m in dmg):
        info["no_stab_move"] = info.get("no_stab_move", 0) + 1
    if gen >= 2 and not G.lgpe:
        if u["item"]:
            if u["item"] not in G.items:
                bad("item id %d does not exist in the game" % u["item"])
            ctx["items"].append(u["item"])
        else:
            info["no_item"] = info.get("no_item", 0) + 1
    elif u["item"]:
        bad("item in a game without held items")
    if gen >= 3 and not G.lgpe:
        if u["ab"] not in G.ab:
            bad("ability id %d does not exist in the game" % u["ab"])
        if gen == 3 and u["ab"] and not any(a["name"] in s["abilities"].values() for a in G.ab.get(u["ab"], [])):
            bad("Gen 3 ability %d is not the species' own" % u["ab"])
        slot = {0: "0", 1: "1", 2: "H"}.get(u["slot"])
        nm = s["abilities"].get(slot) if slot else None
        if nm is None or G.abid.get(nm) != u["abnat"]:
            bad("natural ability %d slot %d != %s's own (%s)" % (u["abnat"], u["slot"], s["name"], nm))
        if gen == 3 and u["slot"] == 2:
            bad("hidden ability slot in Gen 3")
        if not 0 <= u["nature"] <= 24:
            bad("nature %d" % u["nature"])
    else:
        if u["ab"] or u["abnat"] or u["slot"] != 255:
            bad("ability fields in a game without abilities")
        if G.lgpe:
            if not 0 <= u["nature"] <= 24:
                bad("nature %d" % u["nature"])
        elif u["nature"] != 255:
            bad("nature %d before Gen 3" % u["nature"])
    if gen == 9:
        if u["tera"] not in G.tname:
            bad("tera %d" % u["tera"])
    elif u["tera"] != 255:
        bad("tera outside Gen 9")
    exp = [(15, 65535)] if gen <= 2 else [(31, 200)] if G.lgpe else [(31, 255), (31, 252)] if gen <= 5 else [(31, 252)]
    if (u["iv"], u["ev"]) not in exp:
        bad("iv/ev %d/%d != %s" % (u["iv"], u["ev"], exp))


def legal_game(args):
    game, nseeds, seed_base = args
    G = Game(game)
    L = lib()
    tab = open(os.path.join(TAB, game + ".lgt"), "rb").read()
    rng = random.Random(seed_base ^ zlib.crc32(game.encode()))
    bm = bad_moves()
    fails, info = [], {}
    stats = {"teams": 0, "members": 0, "cases": 0, "short": 0, "det_mismatch": 0, "fill_when_pool_full": 0,
             "champion": {"real": 0, "disg": 0, "teams": 0}, "facility_dup_item": 0}
    item_pool = sorted(G.items) if G.items else []
    for (label, mode, theme, partner, size, flags) in cases(G):
        stats["cases"] += 1
        pool_n = len(G.theme_pool(theme)) if theme != 255 else 999
        for k in range(nseeds):
            seed = rng.getrandbits(32)
            sz = size if k % 4 else rng.randint(1, 6)
            lv = GEN1_LEVELS[k % 5] if G.gen == 1 else 100
            exsp, exit_ = (), ()
            if mode == 1:
                sz = rng.randint(1, 6) if k % 2 else size
                exsp = tuple(rng.sample(sorted(G.sp) if G.sp else [u[0] for u in G.la_present], rng.randint(0, 6)))
                exit_ = tuple(rng.sample(item_pool, rng.randint(0, 6))) if item_pool else ()
            req = mkreq(mode, theme, partner, sz, flags, lv if k % 7 else (0 if lv == 100 else lv), seed, exsp, exit_)
            n, out = run_c(L, tab, req)
            n2, out2 = run_c(L, tab, req)
            if (n, out) != (n2, out2):
                stats["det_mismatch"] += 1
            if n < 1 or n > sz:
                if len(fails) < 400:
                    fails.append("%s %s seed %08x: returned %d for size %d" % (game, label, seed, n, sz))
                continue
            if n < sz:
                stats["short"] += 1
            if any(b != 0xEE for b in out[n * 40:]):
                fails.append("%s %s: wrote past member %d" % (game, label, n))
            ctx = {"where": "%s seed %08x" % (label, seed), "nfail": 0, "shown": set(exsp), "theme": theme,
                   "flags": flags, "level": req[5], "mode": mode, "bad_moves": bm, "real_theme": 0, "disg": 0,
                   "offtype": 0, "items": []}
            for i in range(n):
                check_member(G, unpack(out[i * 40:(i + 1) * 40]), ctx, fails, info)
            stats["teams"] += 1
            stats["members"] += n
            if theme != 255 and (ctx["disg"] or ctx["offtype"]) and pool_n >= sz and not G.la:
                stats["fill_when_pool_full"] += 1
                info.setdefault("fill_when_pool_full_cases", set()).add("%s pool %d" % (label, pool_n))
            if theme == 255 and mode == 0 and G.gen == 1 and flags & 1:
                stats["champion"]["teams"] += 1
                stats["champion"]["disg"] += ctx["disg"]
                stats["champion"]["real"] += n - ctx["disg"]
            if mode == 1:
                its = ctx["items"]
                if len(its) != len(set(its)) or set(its) & set(exit_):
                    stats["facility_dup_item"] += 1
                    fails.append("%s facility seed %08x: item clause broken %s / excluded %s" % (game, seed, its, exit_))
    for k, v in list(info.items()):
        if isinstance(v, set):
            info[k] = sorted(v)
    return game, stats, fails, info


# ───────────────────────── equality: C vs ref_model / Lua / executed asm ─────────────────────────
def eq_game(args):
    game, neq, nasm = args
    import ref_model
    G = Game(game)
    L = lib()
    path = os.path.join(TAB, game + ".lgt")
    tab = open(path, "rb").read()
    cs = cases(G)
    res = {"ref": [0, 0], "lua": [0, 0], "asm": [0, 0], "asm_bad_mem": [], "asm_cycles_max": 0, "asm_sp_min": None,
           "cb_ok": True, "first_diff": []}
    reqs = []
    for s in range(neq):
        label, mode, theme, partner, size, flags = cs[s % len(cs)]
        lv = GEN1_LEVELS[s % 5] if G.gen == 1 else 100
        reqs.append((label, mkreq(mode, theme, partner, size, flags, lv, s), s))
    for label, req, s in reqs:
        n, out = run_c(L, tab, req)
        rn, ro = ref_model.generate(tab, req, s)
        ok = rn == n and ro == out[:max(n, 0) * 40]
        res["ref"][0 if ok else 1] += 1
        if not ok and len(res["first_diff"]) < 5:
            res["first_diff"].append("ref %s seed %d" % (label, s))
    # rng callback path: called exactly once, same bytes as the request seed
    calls = []
    CB = ctypes.CFUNCTYPE(ctypes.c_uint32, ctypes.c_void_p)
    for label, req, s in reqs[:50]:
        calls.clear()
        fn = CB(lambda ctx, s=s: (calls.append(1), s)[1])
        out = ctypes.create_string_buffer(240)
        n = L.lg_generate(tab, req[:8] + b"\x99\x99\x99\x99" + req[12:], out, ctypes.cast(fn, ctypes.c_void_p), None)
        n0, o0 = run_c(L, tab, req)
        if len(calls) != 1 or n != n0 or out.raw[:n * 40] != o0[:n0 * 40]:
            res["cb_ok"] = False
    if game in ("scarlet", "violet", "legendsarceus"):
        import lua_host
        for label, mode, theme, partner, size, flags in cs:
            data = lua_host.run(path, mode, theme, partner, size, flags, 100, 0, neq)
            for s in range(neq):
                rec = data[s * 241:(s + 1) * 241]
                n, out = run_c(L, tab, mkreq(mode, theme, partner, size, flags, 100, s))
                nb = n if n >= 0 else 0xF0 + (n & 15)
                ok = rec[0] == nb and rec[1:1 + n * 40] == out[:n * 40]
                res["lua"][0 if ok else 1] += 1
                if not ok and len(res["first_diff"]) < 5:
                    res["first_diff"].append("lua %s seed %d" % (label, s))
    if G.gen <= 2 and nasm:
        import check_sm83 as S
        rom = open(os.path.join(B, "gb-sm83", "livegen_link.gb"), "rb").read()
        sym = S.load_sym(os.path.join(B, "gb-sm83", "livegen.sym"))
        for label, req, s in reqs[:nasm]:
            cpu = S.CPU(rom, sym)
            try:
                an, ao, _ = cpu.run_generate(tab, req)
            except S.Fault as e:
                res["asm"][1] += 1
                res["first_diff"].append("asm %s seed %d fault %s" % (label, s, e))
                continue
            n, out = run_c(L, tab, req)
            if an >= 0xF0 - 256:
                pass
            want = n if n >= 0 else {-1: -2, -2: -3}[n]   # asm: $FE bad table, $FD bad request
            ok = an == want and ao[:max(n, 0) * 40] == out[:max(n, 0) * 40]
            res["asm"][0 if ok else 1] += 1
            if not ok and len(res["first_diff"]) < 5:
                res["first_diff"].append("asm %s seed %d (asm %d, C %d)" % (label, s, an, n))
            if cpu.bad_w or cpu.bad_r:
                res["asm_bad_mem"].append("%s seed %d: writes %s reads %s" % (
                    label, s, sorted(map(str, cpu.bad_w))[:4], sorted(map(hex, cpu.bad_r))[:4]))
            res["asm_cycles_max"] = max(res["asm_cycles_max"], cpu.cycles)
            res["asm_cycles_sum"] = res.get("asm_cycles_sum", 0) + cpu.cycles
            res["asm_sp_min"] = cpu.minsp if res["asm_sp_min"] is None else min(res["asm_sp_min"], cpu.minsp)
        # error paths: size 0 / 7, a theme id the game lacks, and a Gen 3 table (the asm is Gens 1-2 only)
        errs = []
        for req, t, want in ((mkreq(0, 255, 255, 0, 0, 100, 5), tab, -3), (mkreq(0, 255, 255, 7, 0, 100, 5), tab, -3),
                             (mkreq(0, 0x77, 255, 6, 0, 100, 5), tab, -3),
                             (mkreq(0, 255, 255, 6, 0, 100, 5), open(os.path.join(TAB, "emerald.lgt"), "rb").read()[:9000], -2)):
            cpu = S.CPU(rom, sym)
            an = cpu.run_generate(t, req)[0]
            errs.append(an == want)
        res["asm_errors_ok"] = all(errs)
    return game, res


# ───────────────────────── build / freestanding ─────────────────────────
def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout


def check_build(fails):
    rep = {}
    log = open(os.path.join(HERE, "logs", "build_sizes.txt")).read()
    for name, pfx in (("gba-thumb", "arm-none-eabi-"), ("ds-thumb", "arm-none-eabi-"), ("3ds-arm", "arm-none-eabi-")):
        d = os.path.join(B, name)
        o, elf, bn = d + "/livegen.o", d + "/livegen.elf", d + "/livegen.bin"
        size = os.path.getsize(bn)
        m = re.search(r"^%s .*?blob (\d+) bytes" % name, log, re.M)
        if not m or int(m.group(1)) != size:
            fails.append("build %s: blob size %d not as logged" % (name, size))
        und = sh(pfx + "nm -u " + o).split()
        secs = sh(pfx + "size -A " + elf)
        data = sum(int(l.split()[1]) for l in secs.splitlines() if re.match(r"\.(data|bss|rodata)", l))
        rels = set(re.findall(r"R_ARM_\w+", sh(pfx + "readelf -r " + o)))
        badrel = rels - {"R_ARM_THM_CALL", "R_ARM_CALL", "R_ARM_JUMP24", "R_ARM_THM_JUMP24", "R_ARM_THM_JUMP11",
                         "R_ARM_THM_JUMP8", "R_ARM_PC24", "R_ARM_THM_PC8", "R_ARM_V4BX"}
        entry = re.search(r"(\w+) T lg_generate", sh(pfx + "nm " + elf))
        txt = subprocess.run([pfx + "objcopy", "-O", "binary", "-j", ".text", elf, "/dev/stdout"],
                             capture_output=True).stdout
        dis = sh(pfx + "objdump -d " + elf)
        svc = len(re.findall(r"\t(svc|swi|bkpt|mcr|mrc|ldrex|strex)\b", dis))
        if und:
            fails.append("build %s: undefined symbols %s" % (name, und))
        if data:
            fails.append("build %s: %d bytes of data sections" % (name, data))
        if badrel:
            fails.append("build %s: non PC-relative relocations %s" % (name, badrel))
        if not entry or int(entry.group(1), 16) != 0:
            fails.append("build %s: entry not at 0" % name)
        if txt != open(bn, "rb").read():
            fails.append("build %s: blob != ELF .text" % name)
        if svc:
            fails.append("build %s: %d system/coprocessor instructions" % (name, svc))
        rep[name] = {"blob": size, "undefined": len(und), "data": data, "relocs": sorted(rels), "svc": svc}
    d = os.path.join(B, "switch-aarch64")
    o = d + "/livegen.o"
    size = os.path.getsize(d + "/livegen.bin")
    m = re.search(r"^switch-aarch64 .*?blob (\d+) bytes", log, re.M)
    if not m or int(m.group(1)) != size:
        fails.append("build switch: blob size not as logged")
    und = sh("llvm-nm-18 -u " + o).split()
    rel = re.findall(r"R_AARCH64_\w+", sh("llvm-readelf-18 -r " + o))
    secs = sh("llvm-size-18 -A " + o)
    data = sum(int(l.split()[1]) for l in secs.splitlines() if re.match(r"\.(data|bss|rodata)", l))
    syms = sh("llvm-nm-18 " + o)
    entry = re.search(r"(\w+) T lg_generate", syms)
    dis = sh("llvm-objdump-18 -d " + o)
    svc = len(re.findall(r"\t(svc|hvc|smc|brk|mrs|msr)\b", dis))
    nfunc = len(re.findall(r" [Tt] ", syms))
    if und or rel or data or not entry or int(entry.group(1), 16) != 0 or svc:
        fails.append("build switch: und %s rel %s data %d entry %s svc %d" % (und, rel, data, entry and entry.group(1), svc))
    rep["switch-aarch64"] = {"blob": size, "undefined": len(und), "relocs": len(rel), "data": data, "svc": svc,
                             "text_symbols": nfunc}
    # static stack use per target (-fstack-usage, lg_generate with everything inlined into it or listed)
    su = {}
    for name, cc in (("gba-thumb", "arm-none-eabi-gcc -mthumb -mcpu=arm7tdmi"),
                     ("ds-thumb", "arm-none-eabi-gcc -mthumb -mcpu=arm946e-s"),
                     ("3ds-arm", "arm-none-eabi-gcc -marm -mcpu=mpcore -mfloat-abi=soft"),
                     ("host", "gcc")):
        out = os.path.join(CK, "su-" + name + ".o")
        subprocess.run(cc.split() + ["-std=c99", "-Os", "-ffreestanding", "-fno-builtin", "-fno-jump-tables",
                                     "-fno-tree-loop-distribute-patterns", "-fno-stack-protector",
                                     "-ffunction-sections", "-fstack-usage", "-c", "-o", out,
                                     os.path.join(HERE, "livegen.c")], check=True, cwd=CK)
        lines = open(out[:-2] + ".su").read().splitlines()
        su[name] = {l.split("\t")[0].split(":")[-1]: int(l.split("\t")[1]) for l in lines}
    rep["stack_usage_bytes"] = su
    # SM83: only the two sections, sizes as logged, no fixed addresses in the source
    mp = open(os.path.join(B, "gb-sm83", "livegen.map")).read()
    rom = int(re.search(r"ROMX: (\d+) bytes", mp).group(1))
    wram = int(re.search(r"WRAM0: (\d+) bytes", mp).group(1))
    m = re.search(r"gb-sm83 .*?code (\d+) bytes ROMX, WRAM (\d+)", log)
    if not m or (int(m.group(1)), int(m.group(2))) != (rom, wram):
        fails.append("build gb: sizes not as logged")
    asm = open(os.path.join(HERE, "livegen.asm")).read()
    hw = re.findall(r"^\s*(ldh|di|ei|halt|stop|rst)\b.*$", asm, re.M)
    if hw:
        fails.append("asm uses %s" % hw[:5])
    rep["gb-sm83"] = {"romx": rom, "wram": wram, "sections": re.findall(r'SECTION "([^"]+)", (\w+)', asm)}
    return rep


# ───────────────────────── fuzz under ASan/UBSan ─────────────────────────
FUZZ_C = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "livegen.h"
int main(int argc, char **argv) {
    unsigned long iters = strtoul(argv[1], 0, 0); unsigned x = 2463534242u; int g;
    for (g = 2; g < argc; g++) {
        FILE *f = fopen(argv[g], "rb"); long n; unsigned char *tab, req[LG_REQ_SIZE], *out; unsigned long i;
        fseek(f, 0, SEEK_END); n = ftell(f); fseek(f, 0, SEEK_SET);
        tab = malloc(n); fread(tab, 1, n, f); fclose(f);
        out = malloc(LG_OUT_SIZE);
        for (i = 0; i < iters; i++) {
            int k, r;
            for (k = 0; k < LG_REQ_SIZE; k++) { x ^= x << 13; x ^= x >> 17; x ^= x << 5; req[k] = (unsigned char)x; }
            if (i & 1) { req[0] &= 1; req[3] = 1 + req[3] % 6; req[6] %= 7; req[7] %= 7;
                         if (i & 2) req[1] = 0xFF; if (i & 4) req[2] = 0xFF; }
            if ((i & 7) == 3) { req[1] = tab[ (tab[24] | tab[25] << 8) + (req[1] % tab[6]) ]; }
            r = lg_generate(tab, req, out, 0, 0);
            if (r < -2 || r > 6) { printf("bad return %d\n", r); return 1; }
        }
        free(tab); free(out);
    }
    printf("ok\n");
    return 0;
}
"""


def fuzz(iters, fails):
    src = os.path.join(CK, "fuzz.c")
    open(src, "w").write(FUZZ_C)
    exe = os.path.join(CK, "fuzz_asan")
    subprocess.run(["gcc", "-std=c99", "-O1", "-g", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-I", HERE, "-o", exe, src, os.path.join(HERE, "livegen.c")], check=True)
    tabs = sorted(os.path.join(TAB, f) for f in os.listdir(TAB) if f.endswith(".lgt"))
    p = subprocess.run([exe, str(iters)] + tabs, capture_output=True, text=True)
    ok = p.returncode == 0 and p.stdout.strip().endswith("ok")
    if not ok:
        fails.append("fuzz: rc %d %s %s" % (p.returncode, p.stdout[-300:], p.stderr[-800:]))
    return {"tables": len(tabs), "requests_per_table": iters, "ok": ok}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=1500)
    ap.add_argument("--eq", type=int, default=1000)
    ap.add_argument("--asm", type=int, default=1000)
    ap.add_argument("--fuzz", type=int, default=20000)
    ap.add_argument("--jobs", type=int, default=14)
    ap.add_argument("--games", default="")
    ap.add_argument("--parts", default="build,legal,equal,fuzz")
    a = ap.parse_args()
    os.makedirs(CK, exist_ok=True)
    games = a.games.split(",") if a.games else GAMES
    parts = a.parts.split(",")
    lib()
    rep, fails, t0 = {"games": games}, [], time.time()
    if "build" in parts:
        rep["build"] = check_build(fails)
    if "fuzz" in parts:
        rep["fuzz"] = fuzz(a.fuzz, fails)
    with Pool(a.jobs) as P:
        if "legal" in parts:
            rep["legal"] = {}
            seed_base = int.from_bytes(os.urandom(4), "little")
            rep["legal_seed_base"] = seed_base
            for game, st, fl, info in P.imap_unordered(legal_game, [(g, a.seeds, seed_base) for g in games]):
                rep["legal"][game] = {"stats": st, "info": info, "fails": len(fl)}
                fails += fl[:50]
        if "equal" in parts:
            rep["equal"] = {}
            for game, r in P.imap_unordered(eq_game, [(g, a.eq, a.asm) for g in games]):
                rep["equal"][game] = r
                for k in ("ref", "lua", "asm"):
                    if r[k][1]:
                        fails.append("equal %s: %s mismatches %d (%s)" % (game, k, r[k][1], r["first_diff"][:3]))
                if r["asm_bad_mem"]:
                    fails.append("equal %s: asm memory outside its WRAM/stack %s" % (game, r["asm_bad_mem"][:2]))
                if r.get("asm_errors_ok") is False:
                    fails.append("equal %s: asm error codes wrong" % game)
                if not r["cb_ok"]:
                    fails.append("equal %s: rng callback path differs or not called once" % game)
    rep["fails"] = fails
    rep["seconds"] = round(time.time() - t0)
    tag = a.parts.replace(",", "-") if a.parts != "build,legal,equal,fuzz" else "all"
    json.dump(rep, open(os.path.join(HERE, "logs", "check_livegen.%s.json" % tag), "w"), indent=1, default=str)
    with open(os.path.join(HERE, "logs", "check_livegen.%s.txt" % tag), "w") as f:
        f.write("check_livegen.py parts=%s games=%d seconds=%d failures=%d\n" % (a.parts, len(games), rep["seconds"],
                                                                                len(fails)))
        for x in fails:
            f.write("FAIL " + x + "\n")
        if "legal" in rep:
            T = sum(v["stats"]["teams"] for v in rep["legal"].values())
            M = sum(v["stats"]["members"] for v in rep["legal"].values())
            f.write("legal: %d teams, %d members, seed base %08x\n" % (T, M, rep["legal_seed_base"]))
            for g, v in sorted(rep["legal"].items()):
                f.write("  %-16s %s %s\n" % (g, json.dumps(v["stats"]), json.dumps(v["info"])[:400]))
        if "equal" in rep:
            for g, r in sorted(rep["equal"].items()):
                f.write("  equal %-16s ref %s lua %s asm %s cb %s asm_cycles_max %s mean %s asm_sp_min %s errors_ok %s\n" % (
                    g, r["ref"], r["lua"], r["asm"], r["cb_ok"], r["asm_cycles_max"],
                    r.get("asm_cycles_sum", 0) // max(1, sum(r["asm"])), r["asm_sp_min"], r.get("asm_errors_ok")))
        for k in ("build", "fuzz"):
            if k in rep:
                f.write("%s: %s\n" % (k, json.dumps(rep[k])))
    print(open(os.path.join(HERE, "logs", "check_livegen.%s.txt" % tag)).read()[:6000])
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
