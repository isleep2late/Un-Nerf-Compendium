#!/usr/bin/env python3
import hashlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ctr import Image, Ncch, RomFS
CLEAN = "/home/gyarados/AI/Games/Pokemon/Pokemon ROMs/Clean/"
CIA = CLEAN + "DLC/"
OUT = os.path.join(os.path.dirname(HERE), "romfs")
GAMES = {
    "X": "Pokemon X (USA) (En,Ja,Fr,De,Es,It,Ko).3ds",
    "Y": "Pokemon Y (USA) (En,Ja,Fr,De,Es,It,Ko).3ds",
    "OR": "Pokemon Omega Ruby (USA) (En,Ja,Fr,De,Es,It,Ko) (Rev 2).3ds",
    "AS": "Pokemon Alpha Sapphire (USA) (En,Ja,Fr,De,Es,It,Ko) (Rev 2).3ds",
    "S": "Pokemon Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds",
    "M": "Pokemon Moon (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds",
    "US": "Pokemon Ultra Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds",
    "UM": "Pokemon Ultra Moon (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds",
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
GROWTH = {"X": "a/2/1/7", "Y": "a/2/1/7"}


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def cia_ncch_base(f):
    import struct
    def al(x, a): return (x + a - 1) & ~(a - 1)
    f.seek(0)
    hs, _t, _v, cert, tik, tmd, meta = struct.unpack_from("<IHHIIII", f.read(0x20), 0)
    c = al(hs, 64); t = al(c + cert, 64); m = al(t + tik, 64)
    return al(m + tmd, 64)


def want(p):
    return p.endswith(".cro") or p.endswith(".crr") or p in extra


def main():
    meta = {}
    global extra
    extra = set(sys.argv[1:])
    for k, fn in GAMES.items():
        img = Image(CLEAN + fn)
        files = img.romfs.files()
        ent = {}
        for p in sorted(files):
            if want(p):
                d = img.romfs.read(files[p])
                dst = os.path.join(OUT, k, p)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                open(dst, "wb").write(d)
                ent[p] = sha1(d)
        meta[k] = ent
        img.f.close()
    for key, (game, fn) in UPDATES.items():
        with open(CIA + fn, "rb") as f:
            base = cia_ncch_base(f)
            n = Ncch(f, base)
            ent = {}
            if n.romfs:
                r = RomFS(f, base + n.romfs)
                files = r.files()
                for p in sorted(files):
                    if want(p):
                        d = r.read(files[p])
                        dst = os.path.join(OUT, key, p)
                        os.makedirs(os.path.dirname(dst), exist_ok=True)
                        open(dst, "wb").write(d)
                        ent[p] = sha1(d)
            meta[key] = ent
    json.dump(meta, open(os.path.join(OUT, "meta.json"), "w"), indent=1)
    for k, v in meta.items():
        print(k, len(v), sorted(v)[:40])


main()
