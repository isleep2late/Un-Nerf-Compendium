#!/usr/bin/env python3
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from amx3ds import Script, lz11_decompress, mini_unpack
from build_scripts import CIA, CLEAN, cia_romfs_files
from ctr import Image
from dump6 import dump_script
from lazy import LazyGarc

WORK = os.path.dirname(HERE)
ROMS = {
    "S": ("Pokemon Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds", "a/0/8/2"),
    "US": ("Pokemon Ultra Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds", "a/0/8/2"),
}
UPD = {"US12": "Pokemon Ultra Sun v1.2 Update for Citra.cia"}
MAGIC = b"\xe0\xf1\x0a\x0a"


def dump_globals(G, od):
    os.makedirs(od, exist_ok=True)
    for i in range(G.count()):
        r = G.get(i)
        if r[:1] == b"\x11" and r[4:8] != MAGIC:
            r = lz11_decompress(r)
        if r[4:8] != MAGIC:
            continue
        out = ["global %d" % i]
        dump_script(Script(r), out)
        open(os.path.join(od, "%03d.txt" % i), "w").write("\n".join(out) + "\n")


def dump_zones(G, od):
    os.makedirs(od, exist_ok=True)
    for w in range(G.count() // 11):
        for sub, ident in ((7, "ZS"), (8, "ZI")):
            raw = G.get(w * 11 + sub)
            d = lz11_decompress(raw) if raw[:1] == b"\x11" else raw
            if d[:2] != ident.encode():
                continue
            _, files = mini_unpack(d)
            for k, f in enumerate(files):
                if len(f) < 0x38 or f[4:8] != MAGIC:
                    continue
                out = ["world %d %s %d" % (w, ident, k)]
                dump_script(Script(f), out)
                open(os.path.join(od, "%03d-%s%02d.txt" % (w, ident, k)), "w").write("\n".join(out) + "\n")


def main():
    want = sys.argv[1:]
    for game, (fn, zpath) in ROMS.items():
        if want and game not in want:
            continue
        img = Image(CLEAN + fn)
        files = img.romfs.files()
        dump_globals(LazyGarc(img.f, *files["a/0/9/2"]), os.path.join(WORK, "romfs-q6", "dis", game + "-g"))
        dump_zones(LazyGarc(img.f, *files[zpath]), os.path.join(WORK, "romfs-q6", "dis", game))
        img.f.close()
    for key, fn in UPD.items():
        if want and key not in want:
            continue
        f, r, files = cia_romfs_files(CIA + fn)
        dump_globals(LazyGarc(f, *files["a/0/9/2"]), os.path.join(WORK, "romfs-q6", "dis", key + "-g"))
        f.close()


if __name__ == "__main__":
    main()
