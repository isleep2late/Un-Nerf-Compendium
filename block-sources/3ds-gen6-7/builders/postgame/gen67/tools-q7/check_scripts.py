#!/usr/bin/env python3
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bps
from build_scripts import CIA, CLEAN, GAMES, HACKS, HACKS6, HACKS7, UPDATES, cia_romfs_files
from ctr import Image

WORK = os.path.dirname(HERE)


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def retail_source(game, version, path=None):
    fam, tid, fn, main_path = GAMES[game]
    path = path or main_path
    if version == "v1.0":
        img = Image(CLEAN + fn)
        src = img.romfs.read(img.romfs.files()[path])
        img.f.close()
        return src
    f, r, files = cia_romfs_files(CIA + UPDATES[game][1])
    src = r.read(files[path])
    f.close()
    return src


def main(out):
    m = json.load(open(os.path.join(out, "script-manifest.json")))
    fails = 0
    n = 0
    lines = []

    def one(rel, src, want_patch, want_result):
        nonlocal fails, n
        n += 1
        p = open(os.path.join(out, rel), "rb").read()
        try:
            res = bps.apply(src, p)
            ok = sha1(res) == want_result and (want_patch is None or sha1(p) == want_patch)
            got = sha1(res)
        except Exception as e:
            ok = False
            got = "apply failed: %s" % e
        fails += not ok
        print("OK " if ok else "BAD", rel, sha1(p), got)
        lines.append("%s  %s" % (sha1(p), rel))

    for t in m["targets"]:
        src = retail_source(t["game"], t["version"], t["romfs_file"])
        if sha1(src) != t["source_sha1"]:
            fails += 1
            print("BAD source", t["game"], t["version"])
        for rel in t["written"]:
            one(rel, src, t["patch_sha1"], t["result_sha1"])
    for h in m["hacks"]:
        if not h.get("built"):
            print("REFUSED", h["hack"], "; ".join(r["reason"] for r in h.get("refused", []))[:160])
            continue
        if h["hack"] in HACKS6:
            src = open(os.path.join(HACKS, HACKS6[h["hack"]][1]), "rb").read()
            for rel in h["written"]:
                one(rel, src, h["patch_sha1"], h["result_sha1"])
        elif h.get("hack_file"):
            src = open(os.path.join(HACKS, HACKS7[h["hack"]][1], h["romfs_file"]), "rb").read()
            for rel in h["written"]:
                one(rel, src, h["patch_sha1"], h["result_sha1"])
        else:
            for rel in h["written"]:
                if "romfs_ext-for-v1.0" in rel:
                    src = retail_source(h["game"], "v1.0", h["romfs_file"])
                    t = [x for x in m["targets"] if x["game"] == h["game"] and x["version"] == "v1.0" and x["romfs_file"] == h["romfs_file"]][0]
                    one(rel, src, t["patch_sha1"], t["result_sha1"])
                else:
                    src = retail_source(h["game"], h.get("base_version", "v1.0"), h["romfs_file"])
                    one(rel, src, h["patch_sha1"], h["result_sha1"])
    open(os.path.join(out, "SHA1SUMS-scripts"), "w").write("\n".join(sorted(lines)) + "\n")
    print("checked %d script patches, %d failure(s)" % (n, fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(WORK, "out-q7")))
