#!/usr/bin/env python3
# UNTESTED DRAFT (2026-12-02, lane E3 quant7; copy by lane Z1-gen6-7-live: uses live-z1/tools/post67.py, so FACILITYHACKMONS is LIVE by default, POOL with Z1_SETS_MODE=POOL): LEVEL255, EVTOTAL, FACILITY255, FACILITYHACKMONS for the ten
# Gens 6-7 hacks the gen67 line covers, merged into the RomFS files each hack replaces.
# Uses round 6 caps67.py and round 7 post67.py (post-c7/tools) as libraries, unchanged:
#  - Gen 6 hacks (own code.bin, code-q2/<hack>.code.bin): every code row is located in the hack's own code;
#    a RomFS file the hack replaces (its romfs/) is read from the hack and patched there; a file it does not
#    replace is the retail one (Azahar's romfs_ext patches the retail file, as for the retail build).
#  - Patches for files the hack replaces go to romfs_hackfile/<path>.<ips|bps> (apply to the hack's file and
#    install the result in the hack's romfs/; Azahar's romfs_ext would try them on the retail file and refuse).
#  - Gen 7 hacks run the retail v1.0 code and replace none of the files these four blocks touch (checked), so
#    their add-ons are the retail title's v1.0 add-ons over the hack folder (hacks7() proves that).
import argparse, hashlib, json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
E3 = os.path.dirname(HERE)
WORK = os.path.dirname(os.path.dirname(E3))
sys.path.insert(0, os.path.join(os.path.dirname(E3), "tools"))   # live-z1/tools (lane Z1)
import post67 as P  # noqa: E402
caps67, bps, Refused = P.caps67, P.bps, P.Refused
HACKS = "/home/gyarados/AI/Games/is2l/bundle-2026-10-12/scratch/u09/3ds/"   # read only
ROOTS = {"XtremeYangX": ("X", "XtremeYang/Xtreme-Yang X/RomFS"),
         "RavYinY": ("Y", "RavYin/Rav-Yin Y/RomFS"),
         "RutileRuby": ("OR", "Rutile_Ruby_679/luma/titles/000400000011c400/romfs"),
         "StarSapphire": ("AS", "Star_Sapphire_679/luma/titles/000400000011c500/romfs"),
         "RisingRuby": ("OR", "RRSSv2.1/RRSSv2.1/Drop-In Files/Rising Ruby/Drop-It-In (CRO FOR LUMA3DS ONLY)/romfs"),
         "SinkingSapphire": ("AS", "RRSSv2.1/RRSSv2.1/Drop-In Files/Sinking Sapphire/Drop-It-In (CRO FOR LUMA3DS ONLY)/romfs"),
         "NovaSun": ("S", "Nova_Sun_Expanded/luma/titles/0004000000164800/romfs"),
         "UmbraMoon": ("M", "Umbra_Moon_Expanded/luma/titles/0004000000175E00/romfs"),
         "SupernovaSun": ("US", "Supernova_Sun_Expanded/luma/titles/00040000001B5000/romfs"),
         "PenumbraMoon": ("UM", "Penumbra_Moon_Expanded/luma/titles/00040000001B5100/romfs")}
HACK6 = [k for k, (g, _) in ROOTS.items() if caps67.FAMILY[g] == "A"]
HACK7 = [k for k, (g, _) in ROOTS.items() if caps67.FAMILY[g] == "B"]
for k, (g, _) in ROOTS.items():
    caps67.FAMILY[k] = caps67.FAMILY[g]
    caps67.GAME_OF[k] = g
REPLACED = {}   # hack -> set of RomFS paths it replaces among the files the blocks touch


def hack_path(key, path):
    if key not in ROOTS:
        return None
    p = os.path.join(HACKS, ROOTS[key][1], path)
    return p if os.path.isfile(p) else None


class Ctx(caps67.Ctx):
    def romfs_file(self, key, name):
        p = hack_path(key, name)
        if p:
            REPLACED.setdefault(key, set()).add(name)
            return p, key
        return super().romfs_file(key, name)


_orig_read = P.ROM.read


def rom_read(key, path):
    p = hack_path(key, path)
    if p:
        REPLACED.setdefault(key, set()).add(path)
        return open(p, "rb").read(), key
    return _orig_read(key, path)


P.ROM.read = rom_read


def touched(fam, game):
    files = set(r[0] for b in caps67.CRO_RULES[fam] for r in caps67.CRO_RULES[fam][b])
    files.add(caps67.GROWTH[game])
    F = P.FACILITY[P.SUB[game]]
    return files | set(F["sets"]) | set(F["trainers"])


def move_hackfiles(tree, key):
    for path in sorted(REPLACED.get(key, ())):
        for ext in (".ips", ".bps"):
            s = os.path.join(tree, "romfs_ext", path + ext)
            if os.path.exists(s):
                d = os.path.join(tree, "romfs_hackfile", path + ext)
                os.makedirs(os.path.dirname(d), exist_ok=True)
                shutil.move(s, d)


def build(out, blocks, sigs):
    man = json.load(open(os.path.join(caps67.Q7, "manifest.json")))
    recs = [r for r in man["built"] if r["variant"] == caps67.Q7_VARIANT and r["key"] in HACK6]
    ctx = Ctx()
    os.makedirs(out, exist_ok=True)
    reports, refused, rows = [], [], []
    for r in recs:
        try:
            rep = P.build(ctx, r, blocks, out, rows)
            move_hackfiles(os.path.join(out, r["label"], r["titleId"]), r["key"])
            rep["hack_replaces"] = sorted(REPLACED.get(r["key"], ()))
            reports.append(rep)
            print("%-16s %-40s built, hack files: %s" % (r["key"], ",".join(blocks) or "-", rep["hack_replaces"]))
        except Refused as e:
            refused.append(dict(key=r["key"], label=r["label"], reason=str(e)))
            print("%-16s REFUSED %s" % (r["key"], e))
    json.dump(dict(tool="hacks67", blocks=blocks, built=reports, refused=refused), open(os.path.join(out, "hack-manifest.json"), "w"),
              indent=1, default=str)
    if sigs:
        for x in rows:
            x["hack"] = x["revision"]
        json.dump(rows, open(sigs, "w"), indent=1)
    return 1 if refused else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--blocks", default="")
    ap.add_argument("--signatures", default=None)
    a = ap.parse_args()
    sys.exit(build(a.out, [b for b in a.blocks.split(",") if b], a.signatures))
