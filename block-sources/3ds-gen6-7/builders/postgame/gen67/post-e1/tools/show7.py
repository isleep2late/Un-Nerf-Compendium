import json, sys
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen67/post-e1/tools")
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen67/tools-q7")
from common import read
from amx3ds import Garc
from text67 import decode_text
key, tf = sys.argv[1], int(sys.argv[2])
names = decode_text(Garc(read(key, "a/0/3/2")).get(tf))
want = set(sys.argv[3].split(","))
d = json.load(open(sys.argv[4]))
D = Garc(read(key, {"S": "a/1/0/5", "M": "a/1/0/5", "US": "a/1/0/6", "UM": "a/1/0/6"}[key]))
for i, n in enumerate(names):
    if n in want:
        e = D.get(i)
        print(i, n, "cls", e[0], "n", e[3], [(s["where"], hex(s["wrapper"]), hex(s["proc"]), s["args"], s["cases"][:5]) for s in d.get(str(i), [])])
