from common import *
k = sys.argv[1]; pats = [s.encode("utf-16-le") for s in sys.argv[2:]]
img, files = romfs(k)
for p in sorted(files):
    if files[p][1] > 50_000_000 if isinstance(files[p], tuple) else False: continue
    d = read(k, p)
    if len(d) > 60_000_000: continue
    blobs = []
    if d[:4] == b"CRAG":
        try:
            g = Garc(d)
            for i in range(g.count()):
                for b, s, e, ln in g.entries[i][1]:
                    blobs.append((i, g.raw[g.data_off+s:g.data_off+s+ln]))
        except Exception: blobs = [(0, d)]
    else: blobs = [(0, d)]
    for i, b in blobs:
        for pt in pats:
            if pt in b: print(p, i, len(b), pt.decode("utf-16-le"), b.find(pt))
