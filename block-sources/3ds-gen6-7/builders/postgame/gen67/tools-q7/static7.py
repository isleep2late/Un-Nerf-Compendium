#!/usr/bin/env python3
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from amx3ds import lz11_decompress
from ctr import Image
from lazy import LazyGarc

CLEAN = "/home/gyarados/AI/Games/Pokemon/Pokemon ROMs/Clean/"
ROMS = {
    "S": "Pokemon Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds",
    "M": "Pokemon Moon (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds",
    "US": "Pokemon Ultra Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds",
    "UM": "Pokemon Ultra Moon (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds",
}
STATIC_GARC = {"S": "a/1/5/5", "M": "a/1/5/5", "US": "a/1/5/9", "UM": "a/1/5/9"}
SIZE_GIFT = 0x14
SIZE_STATIC = 0x38


def main():
    out = {}
    for game, fn in ROMS.items():
        img = Image(CLEAN + fn)
        files = img.romfs.files()
        G = LazyGarc(img.f, *files[STATIC_GARC[game]])
        ent = {}
        for i in range(G.count()):
            r = G.get(i)
            if r[:1] == b"\x11":
                r = lz11_decompress(r)
            ent[i] = r
        gifts = [dict(index=k, species=struct.unpack_from("<H", ent[0], k * SIZE_GIFT)[0], form=ent[0][k * SIZE_GIFT + 2],
                      level=ent[0][k * SIZE_GIFT + 3]) for k in range(len(ent[0]) // SIZE_GIFT)]
        stat = [dict(index=k, species=struct.unpack_from("<H", ent[1], k * SIZE_STATIC)[0], form=ent[1][k * SIZE_STATIC + 2],
                     level=ent[1][k * SIZE_STATIC + 3]) for k in range(len(ent[1]) // SIZE_STATIC)]
        out[game] = dict(files={str(i): len(b) for i, b in ent.items()}, gifts=gifts, statics=stat)
        img.f.close()
        print(game, len(gifts), "gifts", len(stat), "statics")
    od = os.path.join(WORK, "romfs-q6", "scan")
    os.makedirs(od, exist_ok=True)
    json.dump(out, open(os.path.join(od, "static7.json"), "w"), indent=0)


main()
