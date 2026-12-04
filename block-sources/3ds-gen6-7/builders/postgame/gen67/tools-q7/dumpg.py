#!/usr/bin/env python3
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ctr import Image
from amx3ds import Garc, Script, lz11_decompress
from dump6 import dump_script

WORK = os.path.dirname(HERE)


def main():
    game, rom, path = sys.argv[1], sys.argv[2], sys.argv[3]
    img = Image(rom)
    files = img.romfs.files()
    G = Garc(img.romfs.read(files[path]))
    od = os.path.join(WORK, "romfs-q5", "dis", game + "-g")
    os.makedirs(od, exist_ok=True)
    for i in range(G.count()):
        r = G.get(i)
        if r[:1] == b"\x11" and r[4:8] != b"\xe0\xf1\x0a\x0a":
            r = lz11_decompress(r)
        if r[4:8] != b"\xe0\xf1\x0a\x0a":
            continue
        out = ["global %d" % i]
        dump_script(Script(r), out)
        open(os.path.join(od, "%03d.txt" % i), "w").write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
