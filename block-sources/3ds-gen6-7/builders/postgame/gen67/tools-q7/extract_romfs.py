#!/usr/bin/env python3
import hashlib
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from ctr import Image, Ncch, RomFS, align

CLEAN = "/home/gyarados/AI/Games/Pokemon/Pokemon ROMs/Clean/"
CIA = CLEAN + "DLC/"
OUT = os.path.join(WORK, "romfs-q5")

GAMES = {
    "X": ("Pokemon X (USA) (En,Ja,Fr,De,Es,It,Ko).3ds", "a/0/1/2"),
    "Y": ("Pokemon Y (USA) (En,Ja,Fr,De,Es,It,Ko).3ds", "a/0/1/2"),
    "OR": ("Pokemon Omega Ruby (USA) (En,Ja,Fr,De,Es,It,Ko) (Rev 2).3ds", "a/0/1/3"),
    "AS": ("Pokemon Alpha Sapphire (USA) (En,Ja,Fr,De,Es,It,Ko) (Rev 2).3ds", "a/0/1/3"),
    "S": ("Pokemon Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds", "a/0/8/2"),
    "M": ("Pokemon Moon (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds", "a/0/8/3"),
    "US": ("Pokemon Ultra Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds", "a/0/8/2"),
    "UM": ("Pokemon Ultra Moon (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds", "a/0/8/3"),
}
UPDATES = {
    "X15": ("X", "Pokemon X Update v1.5 (All) for Citra.cia"),
    "Y15": ("Y", "Pokémon Y Update v1.5 (All) for Citra.cia"),
    "OR14": ("OR", "Pokemon Omega Ruby Update v1.4 for Citra - Pokemonerdotcom.cia"),
    "AS14": ("AS", "Pokemon Alpha Sapphire  Update v1.4 for Citra - Pokemonerdotcom.cia"),
    "S12": ("S", "Pokemon Sun Update v1.2 for Citra - pokemonerdotcom.cia"),
    "M12": ("M", "Pokemon Moon Update v1.2 for Citra - pokemonerdotcom.cia"),
    "US12": ("US", "Pokemon Ultra Sun v1.2 Update for Citra.cia"),
    "UM12": ("UM", "Pokemon Ultra Moon v1.2 Update for Citra.cia"),
}
TEXT = {"X": "a/0/8/0", "Y": "a/0/8/0", "OR": "a/0/7/9", "AS": "a/0/7/9", "S": "a/0/4/0", "M": "a/0/4/0", "US": "a/0/4/0", "UM": "a/0/4/0"}


def cia_ncch_base(f):
    f.seek(0)
    h = f.read(0x20)
    hs, _t, _v, cert, tik, tmd, meta = struct.unpack_from("<IHHIIII", h, 0)
    cert_off = align(hs, 64)
    tik_off = align(cert_off + cert, 64)
    tmd_off = align(tik_off + tik, 64)
    return align(tmd_off + tmd, 64)


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def main():
    os.makedirs(OUT, exist_ok=True)
    meta = {}
    for k, (fn, garc) in GAMES.items():
        img = Image(CLEAN + fn)
        files = img.romfs.files()
        ent = {}
        for path in sorted({garc, TEXT[k]}):
            data = img.romfs.read(files[path])
            dst = os.path.join(OUT, k, path)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, "wb").write(data)
            ent[path] = dict(size=len(data), sha1=sha1(data))
        meta[k] = dict(source=fn, script_garc=garc, text_garc=TEXT[k], files=ent, romfs_count=len(files))
        img.f.close()
        print(k, ent)
    for key, (game, fn) in UPDATES.items():
        with open(CIA + fn, "rb") as f:
            base = cia_ncch_base(f)
            n = Ncch(f, base)
            if not n.romfs:
                meta[key] = dict(source=fn, romfs=None)
                print(key, "no romfs")
                continue
            r = RomFS(f, base + n.romfs)
            files = r.files()
            garc = GAMES[game][1]
            hit = {}
            for path in (garc, TEXT[game]):
                if path in files:
                    data = r.read(files[path])
                    hit[path] = dict(size=len(data), sha1=sha1(data),
                                     same_as_clean=sha1(data) == meta[game]["files"][path]["sha1"])
            meta[key] = dict(source=fn, romfs_count=len(files), files=hit, sample=sorted(files)[:5])
            print(key, len(files), hit)
    json.dump(meta, open(os.path.join(OUT, "meta.json"), "w"), indent=1)


main()
