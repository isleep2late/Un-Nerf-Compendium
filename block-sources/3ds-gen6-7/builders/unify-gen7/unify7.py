#!/usr/bin/env python3
import argparse
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDERS = os.path.dirname(HERE)
GEN67 = os.path.join(BUILDERS, "postgame", "gen67")
REPO = os.path.dirname(os.path.dirname(os.path.dirname(BUILDERS)))
GYM_DATA = os.path.join(REPO, "block-sources", "shared", "gymteams", "data")
INPUTS = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen67"
REMATCH_OUT = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/out"
BASE = 0x100000

TID = {"S": "0004000000164800", "M": "0004000000175E00", "US": "00040000001B5000", "UM": "00040000001B5100"}
GAME_JSON = {"S": "sun", "M": "moon", "US": "ultrasun", "UM": "ultramoon"}
KEYS = ["S", "M", "US", "UM", "S12", "M12", "US12", "UM12"]
ALL_BLOCKS = ["LEVEL255", "EVTOTAL", "FACILITY255", "FACILITYHACKMONS", "REMATCH"]


def game_of(key):
    return key[:-2] if key.endswith("12") else key


def label_of(key):
    return "v1.2" if key.endswith("12") else "v1.0"


def default_dir(key):
    g = game_of(key)
    if g in ("S", "M"):
        return os.path.join("gen7_sm", "azahar-mods", TID[g], label_of(key), "all")
    return os.path.join("gen7_usum", "azahar-mods", TID[g], "update-1.2" if key.endswith("12") else "all")


def sha1(b):
    return hashlib.sha1(b).hexdigest()


class Refused(Exception):
    pass


def setup_work(work, inputs):
    g = os.path.join(work, "gen67")
    if os.path.isdir(g):
        shutil.rmtree(g)
    os.makedirs(os.path.join(g, "caps-c5"))
    os.makedirs(os.path.join(g, "live-z1-l2"))
    for d in ("tools-q7", "src-q7"):
        shutil.copytree(os.path.join(GEN67, d), os.path.join(g, d))
    shutil.copytree(os.path.join(GEN67, "caps-c5", "tools"), os.path.join(g, "caps-c5", "tools"))
    for d in ("tools", "z1"):
        shutil.copytree(os.path.join(GEN67, "live-z1-l2", d), os.path.join(g, "live-z1-l2", d))
    os.symlink(os.path.join(inputs, "caps-c5", "romfs"), os.path.join(g, "caps-c5", "romfs"))
    os.symlink(os.path.join(inputs, "code-clean"), os.path.join(g, "code-clean"))
    os.symlink(os.path.join(inputs, "code-q2"), os.path.join(g, "code-q2"))
    os.symlink(os.path.join(inputs, "live-z1-l2", "z1", "exh"), os.path.join(g, "live-z1-l2", "z1", "exh"))
    subprocess.run(["bash", os.path.join(g, "live-z1-l2", "z1", "build_rt.sh")], check=True, stdout=subprocess.DEVNULL)
    return g


def ladder_dir(work):
    d = os.path.join(work, "ladder")
    os.makedirs(d, exist_ok=True)
    for name in GAME_JSON.values():
        shutil.copyfile(os.path.join(GYM_DATA, name, "ladder.json"), os.path.join(d, name + ".json"))
        shutil.copyfile(os.path.join(REMATCH_OUT, name + ".facility.json"), os.path.join(d, name + ".facility.json"))
    return d


class Lib:
    def __init__(self, g):
        sys.path.insert(0, os.path.join(g, "live-z1-l2", "tools"))
        sys.path.insert(0, os.path.join(g, "tools-q7"))
        os.environ["GEN67_TOOLS_Q7"] = os.path.join(g, "tools-q7")
        import post67
        import caps67
        import build_postgame
        import gen67_defs
        import bps
        self.P, self.C, self.BP, self.D, self.bps = post67, caps67, build_postgame, gen67_defs, bps
        self.ctx = caps67.Ctx()

    def apply(self, src, path):
        return self.P.apply_patch(src, path)


def patch_path(tree, rel):
    for ext in (".bps", ".ips"):
        p = os.path.join(tree, rel + ext)
        if os.path.exists(p):
            return p
    return None


def romfs_files(tree):
    out = set()
    root = os.path.join(tree, "romfs_ext")
    for r, _, fs in os.walk(root):
        for f in fs:
            out.add(os.path.relpath(os.path.join(r, f), root).rsplit(".", 1)[0])
    return sorted(out)


def free_run(code, base, start, end, size):
    o = (start + 0xF) & ~0xF
    while o + size <= end:
        if not any(code[o:o + size]) and not any(base[o:o + size]):
            return o
        o += 0x10
    return None


def postgame_code(L, key, clean, dflt, q7code):
    BP, D = L.BP, L.D
    t = D.TARGETS[key]
    game = t["game"]
    g = D.GAMES[game]
    text_end = L.ctx.text_end(key)
    sites, _notes, qr = BP.locate_sites(key, t, g, clean, text_end)
    BP.check_sites(key, g, dflt, sites)
    page_end = (text_end + 0xFFF) & ~0xFFF
    blob = BP.assemble(key, g, game, BASE + text_end, sites, True, False)[0]
    size = len(blob) + 0x20
    q7cave = None
    for o in range(text_end, page_end):
        if q7code[o] != clean[o]:
            q7cave = o
            break
    cave_off = None
    if q7cave is not None and not any(dflt[q7cave:q7cave + size]):
        cave_off = q7cave
    if cave_off is None:
        used = max([i for i, b in enumerate(dflt[text_end:page_end]) if b] + [-1]) + 1
        cave_off = free_run(dflt, clean, text_end + used + 0x10, page_end, size)
    if cave_off is None:
        cave_off = free_run(dflt, clean, text_end, page_end, size)
    if cave_off is None:
        raise Refused("%s: no room for the post-game cave of %d bytes" % (key, len(blob)))
    cave = cave_off + BASE
    blob, symtab, _s, _fl, _tl, wl, pl = BP.assemble(key, g, game, cave, sites, True, False)[:7]
    hooks = [("SetEventFlag", sites["set"], symtab["pg_set"]), ("CheckEventFlag", sites["check"], symtab["pg_chk"])]
    if wl:
        hooks.append(("SetEventWork", sites["work"], symtab["pg_work"]))
    if pl:
        hooks.append(("GetEventWorkPtr", sites["wptr"], symtab["pg_wptr"]))
    out = bytearray(dflt)
    if any(out[cave_off:cave_off + len(blob)]):
        raise Refused("%s: cave area %X is not empty" % (key, cave))
    out[cave_off:cave_off + len(blob)] = blob
    words = []
    for name, at, target in hooks:
        o = at - BASE
        if dflt[o:o + 4] != clean[o:o + 4]:
            raise Refused("%s: %s hook word %X is already patched" % (key, name, at))
        out[o:o + 4] = BP.b_insn(at, target)
        words.append(o)
    for q in qr:
        o = q["at"] - BASE
        if dflt[o:o + 8] != clean[o:o + 8]:
            raise Refused("%s: QR check %X is already patched" % (key, q["at"]))
        out[o:o + 8] = BP.QR_PATCH
    info = dict(cave="0x%X" % cave, cave_size=len(blob), q7_cave="0x%X" % (q7cave + BASE) if q7cave is not None else None,
                hooks=[dict(function=n, at="0x%X" % a, to="0x%X" % t_) for n, a, t_ in hooks],
                qr=[dict(name=q["name"], at="0x%X" % q["at"]) for q in qr])
    return bytes(out), info


def union_check(clean, a, b):
    bad = []
    for i in range(len(clean)):
        if a[i] != clean[i] and b[i] != clean[i] and a[i] != b[i]:
            bad.append(i)
    return bad


def make_base(L, key, defaults, q7root, fakeq7, postgame, report):
    g = game_of(key)
    tid = TID[g]
    lab = label_of(key)
    dtree = os.path.join(defaults, default_dir(key))
    clean = L.ctx.source_code(key)
    dcode = L.apply(clean, patch_path(dtree, "exefs/code"))
    rep = dict(key=key, label=lab, titleId=tid, default=default_dir(key), clean_code_sha1=sha1(clean),
               default_code_sha1=sha1(dcode))
    code = dcode
    if postgame:
        qtree = os.path.join(q7root, "azahar-mods", "all", lab, tid)
        qcode = L.apply(clean, os.path.join(qtree, "exefs", "code.ips"))
        code, info = postgame_code(L, key, clean, dcode, qcode)
        clash = union_check(clean, dcode, qcode)
        info["q7_union_conflict_bytes"] = len(clash)
        if not clash:
            u = bytearray(clean)
            for i in range(len(clean)):
                if dcode[i] != clean[i]:
                    u[i] = dcode[i]
                elif qcode[i] != clean[i]:
                    u[i] = qcode[i]
            info["equals_q7_union"] = bytes(u) == code
        romfs = {}
        for f in romfs_files(qtree):
            s, _ = L.P.ROM.read(key, f)
            q = L.apply(s, patch_path(os.path.join(qtree, "romfs_ext"), f))
            dp = patch_path(os.path.join(dtree, "romfs_ext"), f)
            d = L.apply(s, dp) if dp else s
            if q != s and q != d:
                romfs[f] = "differs"
                if f.startswith("a/") and s[:4] == b"CRAG":
                    from amx3ds import Garc
                    Gs, Gd, Gq = Garc(s), Garc(d), Garc(q)
                    for i in range(Gs.count()):
                        if Gq.get(i) != Gs.get(i) and Gq.get(i) != Gd.get(i):
                            raise Refused("%s: post-game %s entry %d is not in the default" % (key, f, i))
                    romfs[f] = "post-game entries all equal in the default"
                else:
                    raise Refused("%s: post-game %s differs from the default" % (key, f))
            else:
                romfs[f] = "same as default" if q == d else "unchanged"
        info["romfs"] = romfs
        rep["postgame"] = info
    dest = os.path.join(fakeq7, "azahar-mods", "all", lab, tid)
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    os.makedirs(os.path.join(dest, "exefs"))
    open(os.path.join(dest, "exefs", "code.ips"), "wb").write(L.C.ips_make(clean, code))
    for f in romfs_files(dtree):
        p = patch_path(os.path.join(dtree, "romfs_ext"), f)
        d = os.path.join(dest, "romfs_ext", f + os.path.splitext(p)[1])
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copyfile(p, d)
    rep["base_code_sha1"] = sha1(code)
    rec = dict(key=key, label=lab, titleId=tid, variant="all", base_code_sha1=sha1(clean), result_code_sha1=sha1(code),
               layeredfs=os.path.relpath(dest, os.path.dirname(fakeq7)))
    return rec, rep


def run_post(g, out, keys, blocks, env):
    cmd = [sys.executable, os.path.join(g, "live-z1-l2", "tools", "post67.py"), "--out", out, "--keys", ",".join(keys),
           "--blocks", ",".join(blocks)]
    r = subprocess.run(cmd, env=env, cwd=os.path.join(g, "live-z1-l2", "tools"))
    return r.returncode


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--defaults", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--inputs", default=INPUTS)
    ap.add_argument("--keys", default=",".join(KEYS))
    ap.add_argument("--postgame", default="on", choices=["on", "off"])
    ap.add_argument("--blocks", default=",".join(ALL_BLOCKS))
    ap.add_argument("--rematch-mode", default="LIVE", choices=["LIVE", "POOL"])
    ap.add_argument("--facility-mode", default="LIVE", choices=["LIVE", "POOL"])
    ap.add_argument("--rematch-pick", default="LADDER", choices=["LADDER", "RANDOM"])
    ap.add_argument("--rematch-source", default="gymteams", choices=["gymteams", "rematch-out"])
    ap.add_argument("--gymteams", default="on", choices=["on", "off"])
    ap.add_argument("--gym-level", type=int, default=255)
    ap.add_argument("--skip-setup", action="store_true")
    a = ap.parse_args(argv)
    keys = [k for k in a.keys.split(",") if k]
    blocks = [b for b in a.blocks.split(",") if b]
    for b in blocks:
        if b not in ALL_BLOCKS:
            raise SystemExit("unknown block " + b)
    work = os.path.abspath(a.work)
    os.makedirs(work, exist_ok=True)
    g = os.path.join(work, "gen67") if a.skip_setup else setup_work(work, a.inputs)
    fakeq7 = os.path.join(g, "out-q7")
    os.makedirs(fakeq7, exist_ok=True)
    L = Lib(g)
    recs, reps = [], []
    for k in keys:
        rec, rep = make_base(L, k, a.defaults, os.path.join(a.inputs, "out-q7"), fakeq7, a.postgame == "on", reps)
        recs.append(rec)
        reps.append(rep)
        print(k, "base", rep.get("postgame", {}).get("cave"), rep["base_code_sha1"][:12], flush=True)
    json.dump(dict(built=recs), open(os.path.join(fakeq7, "manifest.json"), "w"), indent=1)
    env = dict(os.environ)
    env["GEN67_TOOLS_Q7"] = os.path.join(g, "tools-q7")
    env["REMATCH7_CACHE"] = os.path.join(work, "cache-r7")
    env["Z1_TEAMS_MODE"] = a.rematch_mode
    env["Z1_SETS_MODE"] = a.facility_mode
    env["REMATCH_PICK"] = a.rematch_pick
    if a.rematch_source == "gymteams":
        env["REMATCH_DIR"] = ladder_dir(work)
        env["REMATCH_TEAMS"] = "6"
    post = os.path.join(work, "post")
    if os.path.isdir(post):
        shutil.rmtree(post)
    rc = run_post(g, post, keys, blocks, env)
    if rc:
        raise SystemExit("post67 exit %d" % rc)
    man = json.load(open(os.path.join(post, "post-manifest.json")))
    by = {(r["key"], r["label"]): r for r in man["built"]}
    sys.path.insert(0, HERE)
    import gym7
    out = os.path.abspath(a.out)
    for k, rep in zip(keys, reps):
        tree = os.path.join(post, label_of(k), TID[game_of(k)])
        rep["post67"] = {x: by.get((k, label_of(k)), {}).get(x) for x in ("blocks", "modes", "rematch", "live", "files", "code_sha1")}
        if a.gymteams == "on":
            rep["gymteams"] = gym7.write(L, k, tree, os.path.join(GYM_DATA, GAME_JSON[game_of(k)], "gym.json"), a.gym_level)
        dest = os.path.join(out, default_dir(k))
        exh = open(os.path.join(g, "live-z1-l2", "z1", "exh", k + ".exh"), "rb").read()
        rep["files"] = finish(L, k, tree, dest, exh)
        print(k, "done", flush=True)
    json.dump(dict(tool="unify7", switches=dict(postgame=a.postgame, blocks=blocks, rematch_mode=a.rematch_mode,
                                                facility_mode=a.facility_mode, rematch_pick=a.rematch_pick,
                                                rematch_source=a.rematch_source, gymteams=a.gymteams, gym_level=a.gym_level),
                   built=reps), open(os.path.join(work, "unify7-manifest.json"), "w"), indent=1, default=str)
    return 0


def bps_diff(L, src, dst):
    plan = []
    i, n = 0, len(dst)
    while i < n:
        j = i
        if src[i] == dst[i]:
            while j < n and src[j] == dst[j]:
                j += 1
            plan.append((i, j - i, i, None))
        else:
            while j < n and (src[j] != dst[j] or (j + 8 < n and src[j:j + 8] != dst[j:j + 8])):
                j += 1
            plan.append((i, j - i, None, dst[i:j]))
        i = j
    p = L.bps.make(src, dst, plan)
    if L.bps.apply(src, p) != dst:
        raise Refused("exheader BPS round trip failed")
    return p


def finish(L, key, tree, dest, exh):
    if os.path.isdir(dest):
        for r, _, fs in os.walk(dest, topdown=False):
            for f in fs:
                os.remove(os.path.join(r, f))
            if r != dest and not os.listdir(r):
                os.rmdir(r)
    os.makedirs(dest, exist_ok=True)
    files = {}
    for r, _, fs in os.walk(tree):
        for f in fs:
            s = os.path.join(r, f)
            rel = os.path.relpath(s, tree)
            d = os.path.join(dest, rel)
            os.makedirs(os.path.dirname(d), exist_ok=True)
            data = open(s, "rb").read()
            if f == "exheader.bin":
                data = bps_diff(L, exh, data)
                d += ".bps"
                rel += ".bps"
            open(d, "wb").write(data)
            files[rel] = sha1(data)
    return files


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
