#!/usr/bin/env python3
import argparse
import hashlib
import json
import os
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "unify-gen7"))
import unify6
import unify7 as U

NAMES = {"X": "Pokemon X", "Y": "Pokemon Y", "OR": "Pokemon Omega Ruby", "AS": "Pokemon Alpha Sapphire"}
ROWS = {"X": "Pokemon X catch every Pokemon v1.0 (untested)", "X15": "Pokemon X catch every Pokemon v1.5 (untested)",
        "Y": "Pokemon Y catch every Pokemon v1.0 (untested)", "Y15": "Pokemon Y catch every Pokemon v1.5 (untested)",
        "OR": "Pokemon Omega Ruby catch every Pokemon v1.0 (untested)", "AS": "Pokemon Alpha Sapphire catch every Pokemon v1.0 (untested)"}
ALSO = {"OR": ["Pokemon Omega Ruby"], "AS": ["Pokemon Alpha Sapphire"]}

ALL = ("The unified default: Un-Nerf, catch every Pokemon, every choice (X/Y: all Kalos and Kanto starters, both fossils, the "
       "three birds; OR/AS: all Hoenn starters, both desert fossils), Master Ball again, trade with yourself, the post-game "
       "(X/Y variant all, OR/AS variant all-optin with Cosplay Pikachu), LEVEL255 (levels to 255), EVTOTAL (no 510 EV total), "
       "FACILITY255 and FACILITYHACKMONS LIVE (Battle Maison opponents at 255 with generated hackmons sets), REMATCH LIVE (after "
       "the Champion, Gym Leaders, the Elite Four and the Champion rebattle; tier = min(won rematches, 5): levels 100, 100, 150, "
       "200, 250, 255, then 255) and the MultiBot type-themed hackmons first-fight teams for Gym Leaders, the Elite Four and the "
       "Champion (level 255)")
DESC = {
    "exefs/code": ALL + ". One code patch: every code change of the set is in it, and the LIVE region makes it longer than the retail .code (needs this set's exheader)",
    "exheader": "Exheader for the LIVE generator region (larger .bss) that this set's code patch needs (Azahar)",
    "luma/exheader.bin": "The same exheader change in Luma's layout (data segment grown); for Luma layeredfs only",
    "romfs_ext/DllField.cro": "Trade with yourself: field trade hooks",
    "romfs_ext/DllBattle.cro": "Un-Nerf battle changes plus the LEVEL255 and EVTOTAL battle limits",
}
TR = {"xy": ("a/0/3/8", "a/0/4/0", "a/0/1/2", ["a/0/7/%d" % i for i in range(2, 10)], ["a/2/0/3", "a/2/0/4", "a/2/0/5", "a/2/0/6"]),
      "oras": ("a/0/3/6", "a/0/3/8", "a/0/1/3", ["a/0/7/%d" % i for i in range(1, 9)], ["a/1/8/2", "a/1/8/3", "a/1/8/4", "a/1/8/5"])}


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def crc(b):
    return "%08X" % (zlib.crc32(b) & 0xFFFFFFFF)


def describe(key, target, fam):
    if target in DESC:
        return DESC[target]
    t = target[len("romfs_ext/"):] if target.startswith("romfs_ext/") else target
    trd, trp, zones, names, fac = TR[fam]
    if t == zones:
        return "Zone archive: catch every Pokemon encounters, every choice, Master Ball again, trade with yourself, the post-game edits and the REMATCH hooks"
    if t == trd:
        return "Trainer data: first-fight gym teams (party size) and the REMATCH ladder trainers"
    if t == trp:
        return "Trainer parties: first-fight hackmons gym teams at level 255 and the REMATCH ladder parties"
    if t in names:
        return "Text: the REMATCH trainer names"
    if t in fac:
        return "Battle Maison: FACILITYHACKMONS sets and trainers"
    if t.startswith(("a/0/8/", "a/0/7/")):
        return "Story text: the trade-with-yourself line"
    return "Part of the unified default set"


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--keys", default=",".join(U.KEYS))
    a = ap.parse_args(argv)
    L = U.Lib(os.path.join(a.work, "gen67"))
    cp = os.path.join(a.repo, "is2l", "catalog.json")
    cat = json.load(open(cp))
    byname = {e["game"]: e for e in cat["entries"]}
    exh_dir = os.path.join(a.work, "gen67", "live-z1-l2", "z1", "exh")
    for key in a.keys.split(","):
        g = U.game_of(key)
        fam = "xy" if g in ("X", "Y") else "oras"
        e = byname[ROWS[key]]
        ddir = U.default_dir(key)
        tree = os.path.join(a.repo, ddir)
        clean = L.ctx.source_code(key)
        exh = open(os.path.join(exh_dir, key + ".exh"), "rb").read()
        src_dict = e["update"] if key.endswith("15") and "update" in e else e["base"]
        old = [f for f in e["files"] if f["path"].startswith(ddir + "/")]
        old_paths = {f["path"] for f in old}
        group = next((f.get("exclusive_group") for f in old if f.get("target") == "exefs/code"), "%s %s code: one exefs/code patch" % (NAMES[g], U.label_of(key)))
        rows = []
        for r, _, fs in os.walk(tree):
            for fn in sorted(fs):
                p = os.path.join(r, fn)
                rel = os.path.relpath(p, tree)
                path = os.path.relpath(p, a.repo)
                data = open(p, "rb").read()
                fmt = os.path.splitext(fn)[1][1:]
                if rel == "exheader.bin.bps":
                    target, src, res = "exheader", exh, L.apply(exh, p)
                elif rel == "luma/exheader.bin.bps":
                    target, src, res = "luma/exheader.bin", exh, L.apply(exh, p)
                elif rel.startswith("exefs/code."):
                    target, src, res = "exefs/code", clean, L.apply(clean, p)
                else:
                    name = rel[len("romfs_ext/"):].rsplit(".", 1)[0]
                    target = "romfs_ext/" + name
                    src, owner = L.P.ROM.read(key, name)
                    res = L.apply(src, p)
                    k = "/" + name
                    if k not in src_dict.setdefault("romfs", {}):
                        src_dict["romfs"][k] = dict(size=len(src), crc32=crc(src), sha1=U.sha1(src))
                row = dict(path=path, sha256=sha256(data), size=len(data),
                           result=dict(sha1=U.sha1(res), crc32=crc(res), size=len(res)), target=target, format=fmt, feature="all")
                if target == "exefs/code":
                    row["exclusive_group"] = group
                if target in ("exheader", "luma/exheader.bin"):
                    row["over"] = "retail"
                    row["source"] = dict(size=len(src), sha1=U.sha1(src), crc32=crc(src).lower())
                row["description"] = describe(key, target, fam)
                row["published_in"] = None
                rows.append(row)
        keep = [f for f in e["files"] if f["path"] not in old_paths]
        e["files"] = keep + rows
        new_paths = [r["path"] for r in rows if r["target"] != "luma/exheader.bin"]
        for lst in ("recommended", "toggle"):
            if isinstance(e.get(lst), list):
                e[lst] = [x for x in e[lst] if x not in old_paths] + new_paths
        note = ("Unified default (2026-12-08, UNTESTED in play): %s/ now carries one patch per file with every default feature, "
                "the post-game and the LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS and REMATCH blocks (LIVE) plus the "
                "hackmons gym teams. Built by block-sources/3ds-gen6-7/builders/unify-gen6/unify6.py; each feature is a builder switch." % ddir)
        e["notes"] = [n for n in e.get("notes", []) if not n.startswith("Unified default (")] + [note]
        for nm in ALSO.get(key, []):
            o = byname[nm]
            gone = {f["path"] for f in o["files"] if f["path"].startswith(ddir + "/")}
            o["files"] = [f for f in o["files"] if f["path"] not in gone] + [dict(r) for r in rows]
            for lst in ("recommended", "toggle"):
                if isinstance(o.get(lst), list):
                    o[lst] = [x for x in o[lst] if x not in gone] + new_paths
        print(key, ROWS[key], "rows -%d +%d" % (len(old), len(rows)))
    open(cp, "w").write(json.dumps(cat, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
