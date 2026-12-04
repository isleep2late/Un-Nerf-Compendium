import sys, os, collections, json
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen67/tools-q7")
from ctr import Image
from amx3ds import Garc
CLEAN = "/home/gyarados/AI/Games/Pokemon/Pokemon ROMs/Clean/"
G = {"X": "Pokemon X (USA) (En,Ja,Fr,De,Es,It,Ko).3ds", "OR": "Pokemon Omega Ruby (USA) (En,Ja,Fr,De,Es,It,Ko) (Rev 2).3ds",
     "S": "Pokemon Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds", "US": "Pokemon Ultra Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds"}
for k in sys.argv[1:]:
    img = Image(CLEAN + G[k]); files = img.romfs.files()
    for p in sorted(files):
        if not p.startswith("a/"): continue
        d = img.romfs.read(files[p])
        if d[:4] != b"CRAG": continue
        try: g = Garc(d)
        except Exception: continue
        n = g.count()
        if n < 30: continue
        sizes = collections.Counter()
        for i in range(n):
            for b, s, e, ln in g.entries[i][1]: sizes[ln] += 1
        top = sizes.most_common(3)
        print(k, p, n, len(d), top)
