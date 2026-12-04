from common import *
import dump6
from amx3ds import Script, lz11_decompress, mini_unpack
k, path = sys.argv[1], sys.argv[2]
od = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scan", "dis", k); os.makedirs(od, exist_ok=True)
G = Garc(read(k, path))
for i in range(G.count()):
    raw = G.get(i)
    if raw[:1] != b"\x11": continue
    d = lz11_decompress(raw)
    if d[:2] != b"ZO": continue
    _, files = mini_unpack(d)
    out = ["zone %d" % i]
    ln, ents, sc = dump6.zone_entities(files[1])
    for j, (kind, r) in enumerate(ents): out.append("ent %d %s" % (j, dump6.describe(kind, r)))
    out.append("== entity script"); dump6.dump_script(Script(sc), out)
    out.append("== map script"); dump6.dump_script(Script(files[2]), out)
    open(os.path.join(od, "%03d.txt" % i), "w").write("\n".join(out) + "\n")
