import sys
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen67/post-e1/tools")
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen67/tools-q7")
from common import read
from amx3ds import Garc
from text67 import decode_text
TR = {"S": ("a/1/0/5", "a/1/0/4"), "M": ("a/1/0/5", "a/1/0/4"), "US": ("a/1/0/6", "a/1/0/5"), "UM": ("a/1/0/6", "a/1/0/5")}
def tables(key):
    T = Garc(read(key, "a/0/3/2"))
    D = Garc(read(key, TR[key][0]))
    nc = Garc(read(key, TR[key][1])).count()
    names = cls = None
    for i in range(T.count()):
        try:
            t = decode_text(T.get(i))
        except Exception:
            continue
        if len(t) == D.count() and names is None and "Ilima" in t:
            names = (i, t)
        if len(t) == nc and cls is None and any("Kahuna" in x for x in t):
            cls = (i, t)
    return names, cls, D
if __name__ == "__main__":
    key = sys.argv[1]
    (ni, names), (ci, cls), D = tables(key)
    print("names file", ni, "class file", ci)
    for i, n in enumerate(names):
        if n in sys.argv[2].split(","):
            e = D.get(i)
            print(i, n, e[0], cls[e[0]], "n", e[3], "type", e[1], "AI %x" % int.from_bytes(e[12:16], "little"))
