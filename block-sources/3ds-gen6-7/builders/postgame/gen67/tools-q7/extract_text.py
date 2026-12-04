#!/usr/bin/env python3
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from amx3ds import Garc
from ctr import Image
from text67 import decode_text

CLEAN = "/home/gyarados/AI/Games/Pokemon/Pokemon ROMs/Clean/"
GAMES = {
    "X": ("Pokemon X (USA) (En,Ja,Fr,De,Es,It,Ko).3ds", "a/0/8/2"),
    "OR": ("Pokemon Omega Ruby (USA) (En,Ja,Fr,De,Es,It,Ko) (Rev 2).3ds", "a/0/8/1"),
    "S": ("Pokemon Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds", "a/0/4/2"),
    "US": ("Pokemon Ultra Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds", "a/0/4/2"),
}


def main():
    for game, (fn, path) in GAMES.items():
        img = Image(CLEAN + fn)
        G = Garc(img.romfs.read(img.romfs.files()[path]))
        img.f.close()
        od = os.path.join(WORK, "romfs-q6", "text", game)
        os.makedirs(od, exist_ok=True)
        for i in range(G.count()):
            lines = decode_text(G.get(i))
            open(os.path.join(od, "%04d.txt" % i), "w").write("".join("%d\t%s\n" % (k, s) for k, s in enumerate(lines)))
        print(game, path, G.count())


main()
