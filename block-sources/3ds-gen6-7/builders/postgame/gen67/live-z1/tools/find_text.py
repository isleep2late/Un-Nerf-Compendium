from common import *
k = sys.argv[1]
img, files = romfs(k)
for p in sorted(files):
    if not p.startswith("a/"): continue
    d = read(k, p)
    if d[:4] != b"CRAG": continue
    try: g = Garc(d)
    except Exception: continue
    if g.count() < 100: continue
    hit = []
    for i in range(g.count()):
        try: lines = decode_text(g.get(i))
        except Exception: break
        if not lines: continue
        s = "\n".join(map(str, lines))
        if ("Viola" in s and "Grant" in s) or ("Roxanne" in s and "Brawly" in s) or ("Ilima" in s and "Hala" in s):
            hit.append((i, len(lines)))
    if hit: print(k, p, hit)
