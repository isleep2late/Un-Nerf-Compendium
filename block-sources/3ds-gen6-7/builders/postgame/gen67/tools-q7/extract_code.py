import sys, os, json, hashlib
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/v104-draft/hack-unnerf/tools/ctr")
from ctr import Image
CLEAN = "/home/gyarados/AI/Games/Pokemon/Pokemon ROMs/Clean"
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
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "code-clean")
os.makedirs(out, exist_ok=True)
meta = {}
for k, fn in GAMES.items():
    img = Image(os.path.join(CLEAN, fn))
    n = img.ncch
    code, raw = n.code()
    p = os.path.join(out, k + ".code.bin")
    with open(p, "wb") as f:
        f.write(code)
    meta[k] = dict(tid="%016X" % n.tid, version=n.version, nocrypto=n.nocrypto, remaster=n.remaster, text=n.text, ro=n.ro, data=n.data, bss=n.bss, size=len(code), sha1=hashlib.sha1(code).hexdigest()[:12])
    print(k, meta[k])
    img.f.close()
with open(os.path.join(out, "meta.json"), "w") as f:
    json.dump(meta, f, indent=1)
