#!/usr/bin/env python3
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from amx3ds import Garc, Script, lz11_decompress, mini_unpack
from dump6 import dump_script

WORK = os.path.dirname(HERE)


def main():
    game, path = sys.argv[1], sys.argv[2]
    G = Garc(open(os.path.join(WORK, "romfs-q5", game, path), "rb").read())
    od = os.path.join(WORK, "romfs-q5", "dis", game)
    os.makedirs(od, exist_ok=True)
    for w in range(G.count() // 11):
        for sub, ident in ((7, "ZS"), (8, "ZI")):
            raw = G.get(w * 11 + sub)
            d = lz11_decompress(raw) if raw[:1] == b"\x11" else raw
            if d[:2] != ident.encode():
                continue
            _, files = mini_unpack(d)
            for k, f in enumerate(files):
                if len(f) < 0x38 or f[4:8] != b"\xe0\xf1\x0a\x0a":
                    continue
                out = ["world %d %s %d" % (w, ident, k)]
                dump_script(Script(f), out)
                open(os.path.join(od, "%03d-%s%02d.txt" % (w, ident, k)), "w").write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
