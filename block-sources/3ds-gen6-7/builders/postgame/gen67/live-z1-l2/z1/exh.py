# UNTESTED DRAFT (lane Z1): extract the original exheaders (0x800) of the 16 revisions from the clean ROM/CIA (read only)
import sys, os, struct, json
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen67/tools-q7")
from ctr import Image, Ncch, align
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen67/live-z1-l2/tools")
import post67 as P
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "exh")
os.makedirs(out, exist_ok=True)
res = {}
def dump(key, n):
    e = n.exh
    open(os.path.join(out, key + ".exh"), "wb").write(e)
    caps = [struct.unpack_from("<I", e, 0x370 + 4 * i)[0] for i in range(28)]
    svc = set()
    for c in caps:
        if c >> 27 == 0x1E:
            idx = (c >> 24) & 7
            for b in range(24):
                if c >> b & 1: svc.add(idx * 24 + b)
    res[key] = dict(tid="%016X" % n.pid, text=n.text, ro=n.ro, data=n.data, bss=n.bss, flags=e[0xD],
                    pages=[struct.unpack_from("<I", e, o)[0] for o in (0x14, 0x24, 0x34)],
                    caps=["%08X" % c for c in caps], svc70=0x70 in svc, svc27=0x27 in svc, svc23=0x23 in svc,
                    desc_svc70=None)
    d = e[0x400 + 0x200 + 0x170: 0x400 + 0x200 + 0x1F0]
    s2 = set()
    for i in range(28):
        c = struct.unpack_from("<I", d, 4 * i)[0]
        if c >> 27 == 0x1E:
            idx = (c >> 24) & 7
            for b in range(24):
                if c >> b & 1: s2.add(idx * 24 + b)
    res[key]["desc_svc70"] = 0x70 in s2
for k, f in P.ROMS.items():
    dump(k, Image(P.CLEAN + f).ncch)
for k, f in P.UPDATE_CIA.items():
    fh = open(P.CIA + f, "rb")
    hs, _t, _v, cert, tik, tmd, _m = struct.unpack_from("<IHHIIII", fh.read(0x20), 0)
    base = align(align(align(align(hs, 64) + cert, 64) + tik, 64) + tmd, 64)
    dump(k, Ncch(fh, base))
json.dump(res, open(os.path.join(out, "exh.json"), "w"), indent=1)
for k, v in res.items(): print(k, v["tid"], v["data"], v["bss"], v["pages"], "svc70", v["svc70"], v["desc_svc70"], v["svc27"], v["flags"])
print(res["S"]["caps"])
