#!/usr/bin/env python3
import argparse
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unify7 as U

BASE = 0x100000


def u32(b, o):
    return struct.unpack_from("<I", b, o)[0]


def files_of(tree):
    out = {}
    for r, _, fs in os.walk(tree):
        for f in fs:
            p = os.path.join(r, f)
            out[os.path.relpath(p, tree)] = p
    return out


def result_of(L, key, rel, path, clean, exh):
    if rel == "exefs/code.ips" or rel == "exefs/code.bps":
        return L.apply(clean, path)
    if rel in ("exheader.bin.bps", "luma/exheader.bin.bps"):
        return L.apply(exh, path)
    name = rel[len("romfs_ext/"):].rsplit(".", 1)[0]
    s, _ = L.P.ROM.read(key, name)
    return L.apply(s, path)


def ins_keys(raw):
    import rematch7 as R7
    from amx3ds import Script
    from zone6 import Asm
    kind, data, _ = R7.load_entry(raw)
    if kind == "g":
        return {0: [(x.op, None if x.ref is not None or x.crefs else tuple(x.args)) for x in Asm(Script(data)).P.ins]}
    if kind == "z":
        out = {}
        for k, f in enumerate(data[1]):
            if len(f) >= 0x38 and f[4:8] == R7.MAGIC:
                out[k] = [(x.op, None if x.ref is not None or x.crefs else tuple(x.args)) for x in Asm(Script(f)).P.ins]
            else:
                out[k] = f
        return out
    return {0: raw}


def kept_in(d, u):
    a, b = ins_keys(d), ins_keys(u)
    if set(a) != set(b):
        return False
    for k in a:
        if isinstance(a[k], (bytes, bytearray)):
            if a[k] != b[k]:
                return False
            continue
        it = iter(b[k])
        if not all(any(x == y for y in it) for x in a[k]):
            return False
    return True


def check_default(L, key, dtree, res, clean_code):
    from amx3ds import Garc
    out = {}
    dfiles = files_of(dtree)
    seen = set()
    for rel, p in sorted(dfiles.items()):
        stem = rel.rsplit(".", 1)[0]
        if stem in seen:
            continue
        seen.add(stem)
        if stem == "exefs/code":
            d = L.apply(clean_code, p)
            u = res["exefs/code"]
            lost = [i for i in range(len(d)) if d[i] != clean_code[i] and u[i] != d[i]]
            out[stem] = dict(default_bytes=sum(1 for i in range(len(d)) if d[i] != clean_code[i]), not_kept=len(lost),
                             not_kept_at=["0x%X" % (i + BASE) for i in lost[:16]])
            continue
        name = stem[len("romfs_ext/"):]
        s, _ = L.P.ROM.read(key, name)
        d = L.apply(s, p)
        u = res.get(stem)
        if u is None:
            out[stem] = dict(missing=True)
            continue
        if u == d:
            out[stem] = dict(same=True)
            continue
        if s[:4] == b"CRAG":
            Gs, Gd, Gu = Garc(s), Garc(d), Garc(u)
            ch = [i for i in range(Gs.count()) if Gd.get(i) != Gs.get(i)]
            again = [i for i in ch if Gu.get(i) != Gd.get(i)]
            out[stem] = dict(default_entries=len(ch), changed_again=again,
                             default_script_kept_in_order=[i for i in again if kept_in(Gd.get(i), Gu.get(i))])
        else:
            lost = [i for i in range(min(len(d), len(u))) if d[i] != s[i] and u[i] != d[i]]
            out[stem] = dict(not_kept=len(lost))
    return out


def catch_every(key, clean, code):
    sys.path.insert(0, os.path.join(U.BUILDERS, "exclusives-gen7"))
    from build7 import build
    from games7 import G
    import unit7
    gk = (U.game_of(key), "1.2" if key.endswith("12") else "1.0")
    p = build(clean, G[gk])[0]
    lost = [i for i in range(len(p)) if p[i] != clean[i] and code[i] != p[i]]
    cnt, bad, _s, n = unit7.test(gk, clean)
    return dict(hook_bytes=sum(1 for i in range(len(p)) if p[i] != clean[i]), not_in_unified=len(lost), unit7_cases=cnt, unit7_bad=bad)


def self_trade(key, clean, code):
    sys.path.insert(0, os.path.join(U.BUILDERS, "selftrade-gen7"))
    import ut_trade7
    out, bad = ut_trade7.run_game(key, clean, code[:len(clean)])
    return dict(cases=len([x for x in out if " PASS " in x or " FAIL " in x]), bad=bad, lines=out)


def growth_path(key):
    return "a/0/1/6"


def level255(L, key, code, growth):
    from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
    from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC
    C = L.C
    src = L.ctx.source_code(key)
    rows = {}
    for b in ("LEVEL255",):
        for r in C.code_changes(L.ctx, key, b, src)[1]:
            rows[r["label"]] = r
    unpatched = [lb for lb, r in rows.items() if code[r["offset"]:r["offset"] + 4] != r["patched"]]
    efl = rows["experience for level clamp"]["offset"] + BASE
    loop = rows["level from experience loop end"]["offset"] + BASE
    lfe = loop
    while u32(code, lfe - BASE) != 0xE92D4070:
        lfe -= 4
    glob = u32(code, efl + 0x18 - BASE)
    poff = next((u32(code, a - BASE) & 0xFFF for a in range(efl, efl + 0x18, 4) if (u32(code, a - BASE) & 0xFFFFF000) == 0xE5900000), 0x14)
    calls = []
    a = lfe
    while a < loop:
        w = u32(code, a - BASE)
        if (w >> 24) == 0xEB:
            off = w & 0xFFFFFF
            if off & 0x800000:
                off -= 0x1000000
            calls.append(a + 8 + off * 4)
        a += 4
    loader = [c for c in calls if c != efl][0]
    tables = C.garc_parse(growth)["files"]
    res = {}
    for curve in range(len(tables)):
        t = struct.unpack("<256I", tables[curve])
        cases = [(t[255], 255), (t[255] - 1, 254), (t[200], 200), (t[101], 101), (t[100], 100), (t[100] - 1, 99)]
        got = []
        for exp, want in cases:
            mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
            sz = (len(code) + 0xFFFF) & ~0xFFFF
            mu.mem_map(BASE, sz)
            mu.mem_write(BASE, code)
            H = 0x40000000
            mu.mem_map(H, 0x100000)
            GR, RET = H + 0x2000, H + 0x8000
            if not (BASE <= glob < BASE + sz):
                raise U.Refused("growth pointer %X outside code" % glob)
            mu.mem_write(glob + poff, struct.pack("<I", GR))
            mu.mem_write(GR + 8, tables[curve])

            def hook(u, addr, size, ud):
                if addr == loader:
                    u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))
            mu.hook_add(UC_HOOK_CODE, hook)
            mu.reg_write(UC_ARM_REG_SP, H + 0xF000)
            mu.reg_write(UC_ARM_REG_LR, RET)
            mu.reg_write(UC_ARM_REG_R0, 0)
            mu.reg_write(UC_ARM_REG_R1, 0)
            mu.reg_write(UC_ARM_REG_R2, exp)
            mu.emu_start(lfe, RET, count=100000)
            lv = mu.reg_read(UC_ARM_REG_R0)
            mu.reg_write(UC_ARM_REG_SP, H + 0xF000)
            mu.reg_write(UC_ARM_REG_LR, RET)
            mu.reg_write(UC_ARM_REG_R0, want)
            mu.emu_start(efl, RET, count=1000)
            e = mu.reg_read(UC_ARM_REG_R0)
            got.append((exp, want, lv, e == t[want]))
        res[curve] = dict(ok=all(lv == w and ok for _, w, lv, ok in got), cases=[list(x) for x in got])
    return dict(rows=len(rows), rows_not_patched=unpatched, level_from_experience="0x%X" % lfe, experience_for_level="0x%X" % efl,
                curves_ok=sum(1 for r in res.values() if r["ok"]), curves=len(res), detail=res)


def rematch(L, key, res, rm):
    from amx3ds import Garc
    import rematch7 as R7
    C = R7.PATHS[R7.FAM[U.game_of(key)]]
    Gp = Garc(res["romfs_ext/" + C["trpoke"]])
    Gd = Garc(res["romfs_ext/" + C["trdata"]])
    per = rm["trainers_added"] // len(rm["leaders"])
    bad = []
    for l in rm["leaders"]:
        for k in range(per):
            p = Gp.get(l["base"] + k)
            n = Gd.get(l["base"] + k)[3]
            lv = {struct.unpack_from("<H", p, 32 * j + 14)[0] for j in range(n)}
            if lv != {rm["rounds"][k]}:
                bad.append((l["key"], k, sorted(lv)))
    return dict(per_leader=per, leaders=len(rm["leaders"]), pick=rm.get("pick"), rounds=rm["rounds"][:per], bad=bad)


def gym(L, key, res, info):
    from amx3ds import Garc
    import rematch7 as R7
    C = R7.PATHS[R7.FAM[U.game_of(key)]]
    Gp = Garc(res["romfs_ext/" + C["trpoke"]])
    js = json.load(open(os.path.join(U.GYM_DATA, U.GAME_JSON[U.game_of(key)], "gym.json")))
    bad = []
    n = 0
    for Ld in js["leaders"]:
        for i in info["leaders"][Ld["key"]]["trainer_ids"]:
            p = Gp.get(i)
            sp = [struct.unpack_from("<H", p, 32 * j + 16)[0] for j in range(len(p) // 32)]
            lv = {struct.unpack_from("<H", p, 32 * j + 14)[0] for j in range(len(p) // 32)}
            n += 1
            if sp != [m["species"]["id"] for m in Ld["team"][:6]] or lv != {info["level"]}:
                bad.append((Ld["key"], i))
    return dict(trainers=n, bad=bad)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--defaults", required=True)
    ap.add_argument("--keys", default=",".join(U.KEYS))
    ap.add_argument("--report", required=True)
    a = ap.parse_args(argv)
    g = os.path.join(a.work, "gen67")
    L = U.Lib(g)
    man = json.load(open(os.path.join(a.work, "unify7-manifest.json")))
    reps = {r["key"]: r for r in man["built"]}
    exh_dir = os.path.join(g, "live-z1-l2", "z1", "exh")
    out = {}
    fails = 0
    for key in a.keys.split(","):
        rep = reps[key]
        tree = os.path.join(a.out, U.default_dir(key))
        clean = L.ctx.source_code(key)
        exh = open(os.path.join(exh_dir, key + ".exh"), "rb").read()
        res, ap_ = {}, {}
        for rel, p in sorted(files_of(tree).items()):
            r = result_of(L, key, rel, p, clean, exh)
            stem = rel.rsplit(".", 1)[0] if rel.startswith(("romfs_ext/", "exefs/")) else rel
            if stem in res and res[stem] != r:
                ap_[rel] = "differs from the other format"
            res[stem] = r
            ap_.setdefault(rel, U.sha1(r))
        c = dict(files=len(ap_), results=ap_)
        code = res["exefs/code"]
        c["code_matches_post67"] = U.sha1(code) == rep["post67"]["code_sha1"]
        c["default_kept"] = check_default(L, key, os.path.join(a.defaults, U.default_dir(key)), res, clean)
        c["catch_every"] = catch_every(key, clean, code)
        c["self_trade"] = self_trade(key, clean, code)
        growth = res.get("romfs_ext/" + growth_path(key))
        if growth:
            c["level255"] = level255(L, key, code, growth)
            c["level255_clean_code_control_curves_ok"] = level255(L, key, clean, growth)["curves_ok"]
        if rep["post67"].get("rematch"):
            c["rematch"] = rematch(L, key, res, rep["post67"]["rematch"])
        if rep.get("gymteams"):
            c["gym"] = gym(L, key, res, rep["gymteams"])
        lost = sum(v.get("not_kept", 0) for v in c["default_kept"].values())
        lost += sum(len(v.get("changed_again", [])) - len(v.get("default_script_kept_in_order", [])) for v in c["default_kept"].values())
        ok = (c["code_matches_post67"] and c["catch_every"]["not_in_unified"] == 0 and c["catch_every"]["unit7_bad"] == 0
              and c["self_trade"]["bad"] == 0 and (not growth or (c["level255"]["curves_ok"] == c["level255"]["curves"]
                                                                  and not c["level255"]["rows_not_patched"]))
              and not c.get("rematch", {}).get("bad") and not c.get("gym", {}).get("bad")
              and not any(v.get("missing") for v in c["default_kept"].values()) and lost == 0)
        c["ok"] = ok
        c["default_code_bytes_not_kept"] = lost
        fails += not ok
        out[key] = c
        print(key, "ok" if ok else "FAIL", "files", len(ap_), "catch", c["catch_every"]["unit7_cases"], c["catch_every"]["unit7_bad"],
              c["catch_every"]["not_in_unified"], "trade", c["self_trade"]["cases"], c["self_trade"]["bad"],
              "lv255", c.get("level255", {}).get("curves_ok"), "gym", c.get("gym", {}).get("trainers"),
              "rematch", c.get("rematch", {}).get("bad"), "default", {k: v for k, v in c["default_kept"].items() if not v.get("same")},
              flush=True)
    json.dump(out, open(a.report, "w"), indent=1, default=str)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
