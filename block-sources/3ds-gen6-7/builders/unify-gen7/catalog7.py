#!/usr/bin/env python3
import argparse
import hashlib
import json
import os
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unify7 as U

NAMES = {"S": "Pokemon Sun", "M": "Pokemon Moon", "US": "Pokemon Ultra Sun", "UM": "Pokemon Ultra Moon"}
ROWS = {"S": "Pokemon Sun catch every Pokemon v1.0 (untested)", "S12": "Pokemon Sun catch every Pokemon v1.2 (untested)",
        "M": "Pokemon Moon catch every Pokemon v1.0 (untested)", "M12": "Pokemon Moon catch every Pokemon v1.2 (untested)",
        "US": "Pokemon Ultra Sun", "UM": "Pokemon Ultra Moon",
        "US12": "Pokemon Ultra Sun v1.2 update catch every Pokemon (untested)",
        "UM12": "Pokemon Ultra Moon v1.2 update catch every Pokemon (untested)"}

ALL = ("The unified default: Un-Nerf, catch every Pokemon, Hala's other two starters, both fossil sets at the seller, trade with "
       "yourself, the post-game (variant all: legendaries and roamers come back after the Champion, Magearna and Partner Cap "
       "Pikachu QR gates open), LEVEL255 (levels to 255), EVTOTAL (no 510 EV total), FACILITY255 and FACILITYHACKMONS LIVE "
       "(Battle Tree opponents at 255 with generated hackmons sets), REMATCH LIVE (after the Champion, captains, kahunas, the "
       "Elite Four and the Champion rebattle; tier = min(won rematches, 5): levels 100, 100, 150, 200, 250, 255, then 255) and "
       "the MultiBot type-themed hackmons first-fight teams for captains, kahunas, the Elite Four and the Champion (level 255)")
DESC = {
    "exefs/code": ALL + ". One code patch: every code change of the set is in it, and the LIVE region makes it longer than the retail .code (needs this set's exheader)",
    "exheader": "Exheader for the LIVE generator region (larger .bss) that this set's code patch needs (Azahar)",
    "luma/exheader.bin": "The same exheader change in Luma's layout (data segment grown); for Luma layeredfs only",
    "romfs_ext/a/0/1/6": "LEVEL255: growth table with 256 levels per curve",
    "romfs_ext/a/0/9/2": "Global scripts: Hala's other two starters, both fossil sets, trade with yourself, and the REMATCH hooks at every trainer battle (after the Champion)",
    "romfs_ext/a/0/8/2": "Zone archive: catch every Pokemon encounters, Hala, the post-game zone edit and the REMATCH hooks",
    "romfs_ext/a/0/8/3": "Zone archive: catch every Pokemon encounters, Hala, the post-game zone edit and the REMATCH hooks",
    "romfs_ext/Battle.cro": "Un-Nerf battle changes plus LEVEL255 and EVTOTAL battle limits",
    "romfs_ext/Resort.cro": "EVTOTAL: Poke Pelago Isle Evelup",
    "romfs_ext/StatusUpper.cro": "EVTOTAL: stat item screen",
}


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def crc(b):
    return "%08X" % (zlib.crc32(b) & 0xFFFFFFFF)


def describe(key, target, fam):
    if target in DESC:
        return DESC[target]
    t = target[len("romfs_ext/"):] if target.startswith("romfs_ext/") else target
    if t.startswith("a/0/4/"):
        return "Story text: the trade-with-yourself line"
    if t.startswith("a/0/3/"):
        return "Text: Un-Nerf text and the REMATCH trainer names"
    tr = {"sm": ("a/1/0/5", "a/1/0/6"), "usum": ("a/1/0/6", "a/1/0/7")}[fam]
    if t == tr[0]:
        return "Trainer data: first-fight gym teams (party size) and the REMATCH ladder trainers"
    if t == tr[1]:
        return "Trainer parties: first-fight hackmons gym teams at level 255 and the REMATCH ladder parties"
    if t in ("a/2/7/7", "a/2/7/8", "a/2/7/9", "a/2/8/0", "a/2/8/1", "a/2/8/2", "a/2/8/3", "a/2/8/4"):
        return "Battle Tree: FACILITYHACKMONS sets and trainers"
    if t in ("a/1/3/7", "a/1/4/1"):
        return "Battle Tree ban list + Species/Item Clause removal"
    return "Part of the unified default set"


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--keys", default=",".join(U.KEYS))
    a = ap.parse_args(argv)
    L = U.Lib(os.path.join(a.work, "gen67"))
    import rematch7 as R7
    cp = os.path.join(a.repo, "is2l", "catalog.json")
    cat = json.load(open(cp))
    byname = {e["game"]: e for e in cat["entries"]}
    exh_dir = os.path.join(a.work, "gen67", "live-z1-l2", "z1", "exh")
    for key in a.keys.split(","):
        g = U.game_of(key)
        fam = R7.FAM[g]
        e = byname[ROWS[key]]
        ddir = U.default_dir(key)
        tree = os.path.join(a.repo, ddir)
        clean = L.ctx.source_code(key)
        exh = open(os.path.join(exh_dir, key + ".exh"), "rb").read()
        src_dict = e["update"] if key.endswith("12") else e["base"]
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
                "hackmons gym teams. Built by block-sources/3ds-gen6-7/builders/unify-gen7/unify7.py; each feature is a builder switch." % ddir)
        e["notes"] = [n for n in e.get("notes", []) if not n.startswith("Unified default (")] + [note]
        print(key, ROWS[key], "rows -%d +%d" % (len(old), len(rows)))
    open(cp, "w").write(json.dumps(cat, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
