import sys, os, struct, json, hashlib
T7 = "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen67/tools-q7"
sys.path.insert(0, T7)
from ctr import Image
from amx3ds import Garc
from text67 import decode_text
CLEAN = "/home/gyarados/AI/Games/Pokemon/Pokemon ROMs/Clean/"
ROMS = {
    "X": "Pokemon X (USA) (En,Ja,Fr,De,Es,It,Ko).3ds",
    "Y": "Pokemon Y (USA) (En,Ja,Fr,De,Es,It,Ko).3ds",
    "OR": "Pokemon Omega Ruby (USA) (En,Ja,Fr,De,Es,It,Ko) (Rev 2).3ds",
    "AS": "Pokemon Alpha Sapphire (USA) (En,Ja,Fr,De,Es,It,Ko) (Rev 2).3ds",
    "S": "Pokemon Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds",
    "M": "Pokemon Moon (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds",
    "US": "Pokemon Ultra Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds",
    "UM": "Pokemon Ultra Moon (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds",
}
_cache = {}
def romfs(k):
    if k not in _cache:
        img = Image(CLEAN + ROMS[k]); _cache[k] = (img, img.romfs.files())
    return _cache[k]
def read(k, p):
    img, files = romfs(k); return img.romfs.read(files[p])
def sha1(b): return hashlib.sha1(b).hexdigest()
