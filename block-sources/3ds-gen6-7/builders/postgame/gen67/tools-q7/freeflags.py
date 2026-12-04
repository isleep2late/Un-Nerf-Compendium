#!/usr/bin/env python3
import glob
import json
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from flagscan import DIS

SPAWN = re.compile(r"spawnflag=(\d+)")
CLEAN = "/home/gyarados/AI/Games/Pokemon/Pokemon ROMs/Clean/"
ED_ROM = {"sm": ("Pokemon Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds", "a/0/8/2"),
          "usum": ("Pokemon Ultra Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds", "a/0/8/2")}


def used(fam):
    j = json.load(open(os.path.join(WORK, "romfs-q6", "scan", fam + ".json")))
    u = {int(k) for k in j["flags"]} | set(j["labelled"]) | set(j["consts_in_flag_range"])
    script = {int(k) for k in j["flags"]}
    for d in DIS[fam]:
        for p in glob.glob(os.path.join(WORK, d, "*.txt")):
            for line in open(p):
                if line.startswith("ent "):
                    m = SPAWN.search(line)
                    if m:
                        u.add(int(m.group(1)))
                elif line.startswith("=="):
                    break
    if fam in ED_ROM:
        from amx3ds import lz11_decompress
        from ctr import Image
        from lazy import LazyGarc
        fn, path = ED_ROM[fam]
        img = Image(CLEAN + fn)
        G = LazyGarc(img.f, *img.romfs.files()[path])
        for a in range(G.count() // 11):
            r = G.get(a * 11)
            d = lz11_decompress(r) if r[:1] == b"\x11" else r
            for o in range(0, len(d) - 1, 2):
                u.add(struct.unpack_from("<H", d, o)[0])
        img.f.close()
    return u, script


def runs(fam, need, lo, hi):
    u, script = used(fam)
    out = []
    for start in range(lo, hi):
        if all((start + k) not in u for k in range(need)):
            below = max((s for s in script if s < start), default=None)
            above = min((s for s in script if s >= start + need), default=None)
            out.append((start, below, above))
    return out


if __name__ == "__main__":
    fam, need, lo, hi = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    r = runs(fam, need, lo, hi)
    print(fam, "runs of", need, ":", r[:12], "... total", len(r))
