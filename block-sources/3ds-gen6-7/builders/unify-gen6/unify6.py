#!/usr/bin/env python3
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "unify-gen7"))
import unify7 as U

U.TID = {"X": "0004000000055D00", "Y": "0004000000055E00", "OR": "000400000011C400", "AS": "000400000011C500"}
U.GAME_JSON = {"X": "x", "Y": "y", "OR": "omegaruby", "AS": "alphasapphire"}
U.KEYS = ["X", "Y", "X15", "Y15", "OR", "AS"]
OPTIN = {"OR", "AS"}


def game_of(key):
    return key[:-2] if key.endswith("15") else key


def label_of(key):
    return "v1.5" if key.endswith("15") else "v1.0"


def default_dir(key):
    g = game_of(key)
    if g in ("X", "Y"):
        return os.path.join("gen6_xy", "azahar-mods", U.TID[g], label_of(key), "all")
    return os.path.join("gen6_oras", "azahar-mods", U.TID[g], "all")


def variant_of(key):
    return "all-optin" if game_of(key) in OPTIN else "all"


U.game_of, U.label_of, U.default_dir = game_of, label_of, default_dir


def postgame_code(L, key, clean, dflt, q7code):
    BP = L.BP
    orig = BP.assemble
    optin = game_of(key) in OPTIN
    BP.assemble = lambda k, g, game, cave, sites, wt, _o=False: orig(k, g, game, cave, sites, wt, optin)
    try:
        return POSTGAME_CODE(L, key, clean, dflt, q7code)
    finally:
        BP.assemble = orig


POSTGAME_CODE = U.postgame_code
U.postgame_code = postgame_code


def read_default(L, key, dtree, f, s):
    outs = []
    for ext in (".bps", ".ips"):
        p = os.path.join(dtree, "romfs_ext", f + ext)
        if os.path.exists(p):
            outs.append(L.apply(s, p))
    if len(set(outs)) > 1:
        raise U.Refused("%s: default %s .bps and .ips differ" % (key, f))
    return outs[0] if outs else s


def zone_ins(sc):
    from zone6 import Asm
    return [(x.op, None if x.ref is not None or x.crefs else tuple(x.args)) for x in Asm(sc).P.ins]


def zone_has(s, d, q):
    from zone6 import Zone6
    try:
        zs, zd, zq = Zone6(s), Zone6(d), Zone6(q)
    except Exception:
        return False
    if len(zd.files) != len(zq.files) or zd.counts != zq.counts or zd.ents != zq.ents:
        return False
    for k in range(len(zq.files)):
        if k in (1, 2):
            continue
        if zq.files[k] != zs.files[k] and zq.files[k] != zd.files[k]:
            return False
    for nm in ("ent_script", "map_script"):
        a, b = zone_ins(getattr(zq, nm)), zone_ins(getattr(zd, nm))
        it = iter(b)
        if not all(any(x == y for y in it) for x in a):
            return False
    return True


def merge_romfs(L, key, f, s, d, q):
    if q == s or q == d:
        return d, "same as default" if q == d else "unchanged"
    if f.startswith("a/") and s[:4] == b"CRAG":
        from amx3ds import Garc, materialize
        Gs, Gd, Gq = Garc(s), Garc(d), Garc(q)
        rep, taken, already = {}, [], []
        for i in range(Gs.count()):
            a, b, c = Gs.get(i), Gd.get(i), Gq.get(i)
            if c == a or c == b:
                continue
            if b != a:
                if zone_has(a, b, c):
                    already.append(i)
                    continue
                raise U.Refused("%s: post-game %s entry %d and the default both change it" % (key, f, i))
            rep[(i, 0)] = c
            taken.append(i)
        plan, total = Gd.rebuild(rep)
        out = materialize(plan, d, total)
        Go = Garc(out)
        for i in range(Gs.count()):
            want = Gq.get(i) if i in taken else Gd.get(i)
            if Go.get(i) != want:
                raise U.Refused("%s: merged %s entry %d does not read back" % (key, f, i))
        return out, "merged post-game entries %s; post-game edit already in the default script (instruction level) %s" % (taken, already)
    if len(s) == len(d) == len(q):
        bad = U.union_check(s, d, q)
        if bad:
            raise U.Refused("%s: post-game %s and the default clash at %d bytes" % (key, f, len(bad)))
        out = bytes(d[i] if d[i] != s[i] else q[i] for i in range(len(s)))
        return out, "byte union"
    raise U.Refused("%s: post-game %s differs from the default" % (key, f))


def make_base(L, key, defaults, q7root, fakeq7, postgame, report):
    g = game_of(key)
    tid = U.TID[g]
    lab = label_of(key)
    dtree = os.path.join(defaults, default_dir(key))
    clean = L.ctx.source_code(key)
    cps = [os.path.join(dtree, "exefs", "code" + e) for e in (".bps", ".ips")]
    dcs = [L.apply(clean, p) for p in cps if os.path.exists(p)]
    if len(set(dcs)) != 1:
        raise U.Refused("%s: default code .bps and .ips differ" % key)
    dcode = dcs[0]
    rep = dict(key=key, label=lab, titleId=tid, default=default_dir(key), clean_code_sha1=U.sha1(clean),
               default_code_sha1=U.sha1(dcode), postgame_variant=variant_of(key) if postgame else None)
    code = dcode
    merged = {}
    if postgame:
        qtree = os.path.join(q7root, "azahar-mods", variant_of(key), lab, tid)
        qcode = L.apply(clean, os.path.join(qtree, "exefs", "code.ips"))
        try:
            code, info = postgame_code(L, key, clean, dcode, qcode)
        except U.Refused as e:
            if "no room" not in str(e):
                raise
            LATE[key] = True
            os.environ["Z1_EXTRA"] = "0x%X" % LATE_EXTRA
            code, info = dcode, dict(cave="LIVE region (placed after post67)", reason=str(e))
        info["q7_union_conflict_bytes"] = len(U.union_check(clean, dcode, qcode))
        romfs = {}
        for f in U.romfs_files(qtree):
            s, _ = L.P.ROM.read(key, f)
            q = L.apply(s, U.patch_path(os.path.join(qtree, "romfs_ext"), f))
            d = read_default(L, key, dtree, f, s)
            out, how = merge_romfs(L, key, f, s, d, q)
            romfs[f] = how
            if out != d:
                merged[f] = (s, out)
        info["romfs"] = romfs
        rep["postgame"] = info
    dest = os.path.join(fakeq7, "azahar-mods", "all", lab, tid)
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    os.makedirs(os.path.join(dest, "exefs"))
    open(os.path.join(dest, "exefs", "code.ips"), "wb").write(L.C.ips_make(clean, code))
    for f in sorted(set(U.romfs_files(dtree)) | set(merged)):
        if f in merged:
            s, out = merged[f]
            L.P.write_romfs_patch(dest, f, s, out)
            continue
        s, _ = L.P.ROM.read(key, f)
        d = read_default(L, key, dtree, f, s)
        p = U.patch_path(os.path.join(dtree, "romfs_ext"), f)
        dd = os.path.join(dest, "romfs_ext", f + os.path.splitext(p)[1])
        os.makedirs(os.path.dirname(dd), exist_ok=True)
        shutil.copyfile(p, dd)
    rep["base_code_sha1"] = U.sha1(code)
    rec = dict(key=key, label=lab, titleId=tid, variant="all", base_code_sha1=U.sha1(clean), result_code_sha1=U.sha1(code),
               layeredfs=os.path.relpath(dest, os.path.dirname(fakeq7)))
    return rec, rep


U.make_base = make_base
LATE = {}
LATE_EXTRA = 0x200


def late_postgame(L, key, tree):
    post = os.path.dirname(os.path.dirname(tree))
    man = json.load(open(os.path.join(post, "post-manifest.json")))
    rep = [r for r in man["built"] if r["key"] == key][0]
    live = rep.get("live") or {}
    ex = live.get("extra")
    if not ex:
        raise U.Refused("%s: post-game needs the LIVE region's reserved space" % key)
    BP, D = L.BP, L.D
    clean = L.ctx.source_code(key)
    ipsp = os.path.join(tree, "exefs", "code.ips")
    cur = L.C.ips_apply(clean, open(ipsp, "rb").read())
    t = D.TARGETS[key]
    game = t["game"]
    g = D.GAMES[game]
    sites, _n, qr = BP.locate_sites(key, t, g, clean, L.ctx.text_end(key))
    BP.check_sites(key, g, cur, sites)
    optin = game_of(key) in OPTIN
    cave = ex["address"]
    blob, symtab, _s, _fl, _tl, wl, pl = BP.assemble(key, g, game, cave, sites, True, optin)[:7]
    if len(blob) > ex["size"]:
        raise U.Refused("%s: post-game %d bytes, reserved %d" % (key, len(blob), ex["size"]))
    fo = ex["file_offset"]
    out = bytearray(cur)
    if any(out[fo:fo + ex["size"]]):
        raise U.Refused("%s: reserved space is not empty" % key)
    out[fo:fo + len(blob)] = blob
    hooks = [("SetEventFlag", sites["set"], symtab["pg_set"]), ("CheckEventFlag", sites["check"], symtab["pg_chk"])]
    if wl:
        hooks.append(("SetEventWork", sites["work"], symtab["pg_work"]))
    if pl:
        hooks.append(("GetEventWorkPtr", sites["wptr"], symtab["pg_wptr"]))
    for name, at, target in hooks:
        o = at - U.BASE
        if cur[o:o + 4] != clean[o:o + 4]:
            raise U.Refused("%s: %s hook word %X is already patched" % (key, name, at))
        out[o:o + 4] = BP.b_insn(at, target)
    for q in qr:
        o = q["at"] - U.BASE
        if cur[o:o + 8] != clean[o:o + 8]:
            raise U.Refused("%s: QR check %X is already patched" % (key, q["at"]))
        out[o:o + 8] = BP.QR_PATCH
    import livez1
    ips = livez1.ips_make_live(L.C, clean, bytes(out), (live["params_file_offset"], livez1.PARAMS_LEN))
    open(ipsp, "wb").write(ips)
    return dict(cave="0x%X" % cave, cave_size=len(blob), reserved=ex["size"], file_offset="0x%X" % fo,
                hooks=[dict(function=n, at="0x%X" % a, to="0x%X" % t_) for n, a, t_ in hooks],
                qr=[dict(name=q["name"], at="0x%X" % q["at"]) for q in qr], code_sha1=U.sha1(bytes(out)))


FINISH = U.finish


def finish(L, key, tree, dest, exh):
    if LATE.get(key):
        info = late_postgame(L, key, tree)
        LATE_INFO[key] = info
        print(key, "post-game in the LIVE region", info["cave"], info["cave_size"], flush=True)
    return FINISH(L, key, tree, dest, exh)


LATE_INFO = {}
U.finish = finish
MAIN = U.main


def main(argv):
    rc = MAIN(argv)
    w = argv[argv.index("--work") + 1]
    mp = os.path.join(w, "unify7-manifest.json")
    m = json.load(open(mp))
    for r in m["built"]:
        if r["key"] in LATE_INFO:
            r["postgame"]["late"] = LATE_INFO[r["key"]]
            r["post67"]["code_sha1"] = LATE_INFO[r["key"]]["code_sha1"]
    json.dump(m, open(mp, "w"), indent=1, default=str)
    return rc
sys.path.insert(0, HERE)
import gym6
sys.modules["gym7"] = gym6

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
