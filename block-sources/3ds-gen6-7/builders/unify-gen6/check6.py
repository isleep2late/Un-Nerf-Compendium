#!/usr/bin/env python3
import argparse
import json
import os
import shutil
import struct
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unify6
import unify7 as U
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "unify-gen7"))
import check7 as C7

BASE = 0x100000


def ins_list(script):
    from zone6 import Asm
    return [(x.op, None if x.ref is not None or x.crefs else tuple(x.args)) for x in Asm(script).P.ins]


def in_order(a, b):
    it = iter(b)
    return all(any(x == y for y in it) for x in a)


def zone_kept(d, u):
    from zone6 import Zone6
    try:
        zd, zu = Zone6(d), Zone6(u)
    except Exception:
        return False
    if len(zd.files) != len(zu.files) or any(zd.files[i] != zu.files[i] for i in range(len(zd.files)) if i not in (1, 2)):
        return False
    if zd.counts != zu.counts or zd.ents != zu.ents:
        return False
    return in_order(ins_list(zd.ent_script), ins_list(zu.ent_script)) and in_order(ins_list(zd.map_script), ins_list(zu.map_script))


C7.kept_in = zone_kept


def catch_every(key, clean, code):
    sys.path.insert(0, os.path.join(U.BUILDERS, "exclusives-gen6"))
    from build6 import build, bl
    from games6 import G
    import unit6
    gk = (U.game_of(key), "1.5" if key.endswith("15") else "1.0")
    g = G[gk]
    p, s, n = build(clean, g)
    lost = [i for i in range(len(p)) if p[i] != clean[i] and code[i] != p[i]]
    cnt = bad = 0
    for sp in [0, 1, 25, 150, 721] + g["species"]:
        ins = sp in g["species"]
        for k in g["sites"]:
            regs = {unit6.UC_ARM_REG_R4: 0x10003000, unit6.UC_ARM_REG_R7: 0x10003000, unit6.UC_ARM_REG_R5: 5, unit6.UC_ARM_REG_R6: 6}
            log, mu = unit6.run(code, g, k - 12, regs, k + 4, sp)
            sets = [l for l in log if l[0] == "setv"]
            ok = (sets == [("setv", 0x10003000, g["other"] if ins else g["own"])] and mu.reg_read(unit6.UC_ARM_REG_PC) == k + 4
                  and mu.reg_read(unit6.UC_ARM_REG_SP) == 0x1000F000 and mu.reg_read(unit6.UC_ARM_REG_R5) == 5)
            cnt += 1
            bad += not ok
    return dict(hook_bytes=sum(1 for i in range(len(p)) if p[i] != clean[i]), not_in_unified=len(lost), unit7_cases=cnt, unit7_bad=bad,
                cave="0x%X" % g["cave"])


def self_trade(key, clean, code, res):
    sys.path.insert(0, os.path.join(U.BUILDERS, "selftrade-gen6"))
    import cro6
    import ut_trade6 as T
    import post67
    raw = {f: post67.ROM.read(key, f)[0] for f in ("static.crs", "DllField.cro")}
    c = code[:len(clean)]
    built, info = cro6.build(raw["DllField.cro"], raw["DllField.cro"], raw["static.crs"], c)
    shipped = res["romfs_ext/DllField.cro"]
    lost = [i for i in range(len(built)) if built[i] != raw["DllField.cro"][i] and (i >= len(shipped) or shipped[i] != built[i])]
    info["SER_ENC"] = cro6.bl_to(c, T.SB, [x for x in range(info["SER"], info["SER"] + 0x40, 4) if cro6.is_bl(T.u32(c, x - T.SB))][0])
    lines, bad = [], 0
    for mode in ("self", "trader"):
        for where in ("box", "party"):
            r = T.run_case(c, raw["static.crs"], shipped, info, mode, where)
            lines.append("%s %s %s %s" % (key, mode, where, "PASS" if r["ok"] else "FAIL"))
            bad += not r["ok"]
    for where in ("box", "party"):
        r = T.run_case(c, raw["static.crs"], raw["DllField.cro"], dict(info), "trader", where)
        lines.append("%s clean-trader %s %s" % (key, where, "PASS" if r["ok"] else "FAIL"))
        bad += not r["ok"]
    return dict(cases=len(lines), bad=bad + (len(lost) > 0), selftrade_cro_bytes_missing=len(lost),
                shipped_equals_selftrade_build=shipped == built, lines=lines)


def unify6_growth(key):
    import caps67
    return caps67.GROWTH[U.game_of(key)]


def rematch(L, key, res, rm):
    from amx3ds import Garc
    P = L.P
    C = P.REMATCH6[P.SUB[U.game_of(key)]]
    Gp = Garc(res["romfs_ext/" + C["trpoke"]])
    Gd = Garc(res["romfs_ext/" + C["trdata"]])
    cnt = 3 if C["trsize"] == 20 else 7
    per = rm["trainers_added"] // len(rm["leaders"])
    bad = []
    for l in rm["leaders"]:
        for k in range(per):
            p = Gp.get(l["base"] + k)
            n = Gd.get(l["base"] + k)[cnt]
            lv = {struct.unpack_from("<H", p, 18 * j + 2)[0] for j in range(n)}
            if lv != {rm["rounds"][k]}:
                bad.append((l["key"], k, sorted(lv)))
    return dict(per_leader=per, leaders=len(rm["leaders"]), pick=rm.get("pick"), rounds=rm["rounds"][:per], bad=bad)


def gym(L, key, res, info):
    from amx3ds import Garc
    P = L.P
    C = P.REMATCH6[P.SUB[U.game_of(key)]]
    Gp = Garc(res["romfs_ext/" + C["trpoke"]])
    js = json.load(open(os.path.join(U.GYM_DATA, U.GAME_JSON[U.game_of(key)], "gym.json")))
    bad, n = [], 0
    for Ld in js["leaders"]:
        for i in info["leaders"][Ld["key"]]["trainer_ids"]:
            p = Gp.get(i)
            sp = [struct.unpack_from("<H", p, 18 * j + 4)[0] for j in range(len(p) // 18)]
            lv = {struct.unpack_from("<H", p, 18 * j + 2)[0] for j in range(len(p) // 18)}
            n += 1
            if sp != [m["species"]["id"] for m in Ld["team"][:6]] or lv != {info["level"]}:
                bad.append((Ld["key"], i))
    return dict(trainers=n, bad=bad)


C7.catch_every = catch_every
C7.growth_path = lambda key: unify6_growth(key)
C7.rematch = rematch
C7.gym = gym
_st = {}


def self_trade_hook(key, clean, code):
    return self_trade(key, clean, code, _st["res"])


C7.self_trade = self_trade_hook
_orig_result_of = C7.result_of


def result_of(L, key, rel, path, clean, exh):
    r = _orig_result_of(L, key, rel, path, clean, exh)
    _st.setdefault("res", {})[rel.rsplit(".", 1)[0]] = r
    return r


C7.result_of = result_of

if __name__ == "__main__":
    sys.exit(C7.main(sys.argv[1:]))
