#!/usr/bin/env python3
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDERS = os.path.dirname(HERE)
GEN67 = os.path.join(BUILDERS, "postgame", "gen67")
REPO = os.path.dirname(os.path.dirname(os.path.dirname(BUILDERS)))
INPUTS = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen67"
SETS = [("S", "0004000000164800", "v1.0"), ("M", "0004000000175E00", "v1.0"),
        ("S12", "0004000000164800", "v1.2"), ("M12", "0004000000175E00", "v1.2")]
EXTRA = 0x13000
GLOBAL = "a/0/9/2"


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def libs():
    sys.path.insert(0, HERE)
    sys.path.insert(0, os.path.join(BUILDERS, "takeall-gen7"))
    sys.path.insert(0, os.path.join(GEN67, "tools-q7"))
    sys.path.insert(0, os.path.join(GEN67, "caps-c5", "tools"))
    sys.path.insert(0, os.path.join(GEN67, "live-z1-l2", "tools"))
    sys.path.insert(0, os.path.join(GEN67, "live-z1-l2", "z1"))
    os.environ.setdefault("GEN67_TOOLS_Q7", os.path.join(GEN67, "tools-q7"))


def scripts(defaults, work, report):
    import bps
    import post67
    import scripts7
    import tools_plan
    mine = os.path.join(work, "defaults")
    if os.path.isdir(mine):
        shutil.rmtree(mine)
    shutil.copytree(os.path.join(defaults, "gen7_sm"), os.path.join(mine, "gen7_sm"))
    for key, tid, lab in SETS:
        src, _ = post67.ROM.read(key, GLOBAL)
        p = os.path.join(mine, "gen7_sm", "azahar-mods", tid, lab, "all", "romfs_ext", GLOBAL + ".bps")
        cur = bps.apply(src, open(p, "rb").read())
        new, info = scripts7.edit(cur, scripts7.MOON if key.startswith("S") else scripts7.SUN)
        patch = tools_plan.make(src, new)
        if bps.apply(src, patch) != new:
            raise SystemExit("%s: global script patch does not round-trip" % key)
        open(p, "wb").write(patch)
        feat = os.path.join(REPO, "gen7_sm", "azahar-mods", tid, lab, "features", "choices.a-0-9-2.bps")
        open(feat, "wb").write(patch)
        report[key] = dict(global_clean=sha1(src), global_before=sha1(cur), global_scripts=info, feature_patch=sha1(patch))
    return mine


def unify(mine, work, keys):
    env = dict(os.environ)
    env["Z1_EXTRA"] = hex(EXTRA)
    cmd = [sys.executable, os.path.join(BUILDERS, "unify-gen7", "unify7.py"), "--defaults", mine, "--work", os.path.join(work, "unify"),
           "--out", os.path.join(work, "out"), "--keys", ",".join(keys)]
    subprocess.run(cmd, env=env, check=True)
    return json.load(open(os.path.join(work, "unify", "unify7-manifest.json")))


def events(work, man, report):
    import caps67
    import cards7
    import code7
    import livez1
    sys.path.insert(0, os.path.join(BUILDERS, "exclusives-gen7"))
    import games7
    for b in man["built"]:
        key = b["key"]
        tid = b["titleId"]
        lab = b["label"]
        game = key[:-2] if key.endswith("12") else key
        tree = os.path.join(work, "out", "gen7_sm", "azahar-mods", tid, lab, "all")
        clean = open(os.path.join(INPUTS, "code-q2" if key.endswith("12") else "code-clean", key + ".code.bin"), "rb").read()
        exh = open(os.path.join(INPUTS, "live-z1-l2", "z1", "exh", key + ".exh"), "rb").read()
        ipsp = os.path.join(tree, "exefs", "code.ips")
        code = caps67.ips_apply(clean, open(ipsp, "rb").read())
        live = b["post67"]["live"]
        table, cards_off, rows = cards7.table(game)
        new, info = code7.place(code, clean, exh, table, cards_off, live["extra"])
        new, second = code7.origin(new, clean, exh, games7.G[(game, lab[1:])])
        report[key]["second_cosmog"] = second
        import bps
        grown = [bps.apply(exh, open(os.path.join(tree, x), "rb").read()) for x in ("exheader.bin.bps", os.path.join("luma", "exheader.bin.bps"))]
        new, report[key]["ro_base"] = code7.ro_base(new, clean, grown)
        ips = livez1.ips_make_live(caps67, clean, new, (live["params_file_offset"], livez1.PARAMS_LEN))
        if caps67.ips_apply(clean, ips) != new:
            raise SystemExit("%s: code patch does not round-trip" % key)
        open(ipsp, "wb").write(ips)
        info.update(cards=len(rows), eggs=sum(1 for e in rows if e["card"][0xD1] == 1), code_before=sha1(code), code_after=sha1(new),
                    clean_code=sha1(clean), code_ips=sha1(ips))
        report[key]["events"] = info
        report[key]["card_list"] = [dict(source=e["source"], card_id=cards7.card_id(e["card"]), bit=e["bit"],
                                         species=int.from_bytes(e["card"][0x82:0x84], "little"), form=e["card"][0x84],
                                         level=e["card"][0xD0], egg=e["card"][0xD1], language=e["card"][0x85]) for e in rows]
        open(os.path.join(work, key + ".code.bin"), "wb").write(new)


def install(work, report):
    for key, tid, lab in SETS:
        if key not in report or "events" not in report[key]:
            continue
        src = os.path.join(work, "out", "gen7_sm", "azahar-mods", tid, lab, "all")
        dst = os.path.join(REPO, "gen7_sm", "azahar-mods", tid, lab, "all")
        shutil.rmtree(dst)
        shutil.copytree(src, dst)
        files = {}
        for r, _, fs in os.walk(dst):
            for f in fs:
                p = os.path.join(r, f)
                files[os.path.relpath(p, dst)] = sha1(open(p, "rb").read())
        report[key]["files"] = files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--defaults", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--keys", default="S,M,S12,M12")
    ap.add_argument("--step", default="all", choices=["all", "scripts", "unify", "events"])
    a = ap.parse_args()
    libs()
    work = os.path.abspath(a.work)
    os.makedirs(work, exist_ok=True)
    rp = os.path.join(work, "pcevents-sm.json")
    report = json.load(open(rp)) if a.step == "events" and os.path.exists(rp) else {}
    keys = a.keys.split(",")
    if a.step in ("all", "scripts", "unify"):
        mine = scripts(a.defaults, work, report)
        json.dump(report, open(rp, "w"), indent=1)
    if a.step in ("all", "unify"):
        unify(mine, work, keys)
    if a.step in ("all", "events"):
        man = json.load(open(os.path.join(work, "unify", "unify7-manifest.json")))
        events(work, man, report)
        install(work, report)
        json.dump(report, open(rp, "w"), indent=1)
    for k, v in report.items():
        print(k, {x: v[x] for x in v if x not in ("card_list", "files")})


if __name__ == "__main__":
    main()
