"""H2: gym leaders found by the badge each battle gives (setflag 0x820-0x827 after a trainerbattle in the same
talk script, the trainer id from the command or from the setvar that feeds it)."""
import json, struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import h2lib as L


def tid_of(rom, cmds, i, b):
    tid = struct.unpack_from("<H", b, 2)[0]
    if tid < 0x4000:
        return [tid]
    vals = []
    for o, op, bb in cmds[:i]:
        if bb and op == 0x16 and struct.unpack_from("<H", bb, 1)[0] == tid:
            vals.append(struct.unpack_from("<H", bb, 3)[0])
    return vals or ["var:%04X" % tid]


def run(h):
    rom = L.rd(h["plain"])
    maps = L.all_maps(rom, L.map_groups(rom))
    T = {t["id"]: t for t in L.trainers(rom)}
    out = []
    for g, n, k, e, s in L.every_script(rom, maps):
        cmds = L.disasm_script(rom, s, limit=1500)
        badges = [struct.unpack_from("<H", b, 1)[0] for o, op, b in cmds if b and op == 0x29
                  and 0x820 <= struct.unpack_from("<H", b, 1)[0] <= 0x827]
        if not badges:
            continue
        tbs = [(o, b, tid_of(rom, cmds, i, b)) for i, (o, op, b) in enumerate(cmds) if b and op == 0x5C]
        gives = [struct.unpack_from("<H", b, 3)[0] for o, op, b in cmds if b and op == 0x1A and b[1:3] == b"\x00\x80"]
        out.append({"map": [g, n], "kind": k, "entry": s, "obj": e.get("i"), "flag": e.get("flag"),
                    "badges": sorted(set(badges)), "tbs": [(hex(o), b[1], t) for o, b, t in tbs],
                    "names": sorted({T[t]["name"] for _, _, ts in tbs for t in ts if isinstance(t, int) and t in T}),
                    "gives": gives})
    return out


if __name__ == "__main__":
    res = {}
    for h in L.hacks_fr():
        res[h["key"]] = run(h)
        print("==", h["key"])
        for r in res[h["key"]]:
            print("  ", r["map"], r["kind"][:3], hex(r["entry"]), "obj", r["obj"], "badge", [hex(x) for x in r["badges"]], r["tbs"][:4], r["names"], r["gives"][:4])
    json.dump(res, open(sys.argv[1], "w"), indent=0)
