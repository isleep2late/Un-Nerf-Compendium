"""H2 survey: per FireRed-family hack, every trainerbattle of a Leader / Elite Four / Champion class trainer reached
from a map script, the items its script gives afterwards, the map, and the wild battles / givemon commands."""
import json, struct, sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
import h2lib as L

ROLEW = (("LEADER", "gym"), ("ELITE", "elite4"), ("CHAMPION", "champion"))


def role_of(cn):
    u = cn.upper()
    if "EX-CHAMP" in u or "DH LEADER" in u or "AQUA" in u or "MAGMA" in u or "ROCKET" in u:
        return None
    for w, r in ROLEW:
        if w in u:
            return r
    return None


def survey(h):
    rom = L.rd(h["plain"])
    mg = L.map_groups(rom)
    maps = L.all_maps(rom, mg)
    T = L.trainers(rom)
    byid = {t["id"]: t for t in T}
    res = {"key": h["key"], "maps": len(maps), "tb": [], "givemon": [], "wild": [], "specials": {}}
    seen = set()
    for g, n, k, e, s in L.every_script(rom, maps):
        cmds = L.disasm_script(rom, s, limit=800)
        for i, (o, op, b) in enumerate(cmds):
            if b is None:
                continue
            if op == 0x5C:
                tid = struct.unpack_from("<H", b, 2)[0]
                t = byid.get(tid)
                if t is None:
                    continue
                r = role_of(L.class_name(rom, t["cls"]))
                if r is None or (o, s) in seen:
                    continue
                seen.add((o, s))
                # items given later in the same reachable script
                gives = [struct.unpack_from("<H", bb, 3)[0] for oo, opp, bb in cmds[i:] if bb and opp == 0x1A and bb[1:3] == b"\x00\x80"]
                res["tb"].append({"map": [g, n], "kind": k, "entry": s, "off": o, "type": b[1], "tid": tid, "name": t["name"],
                                  "cls": L.class_name(rom, t["cls"]), "role": r, "gives": gives[:6]})
            elif op == 0x79 and (o, s) not in seen:
                seen.add((o, s))
                sp, lv = struct.unpack_from("<HB", b, 1)
                res["givemon"].append({"map": [g, n], "entry": s, "off": o, "species": sp, "level": lv})
            elif op == 0xB6 and (o, s) not in seen:
                seen.add((o, s))
                sp, lv = struct.unpack_from("<HB", b, 1)
                res["wild"].append({"map": [g, n], "entry": s, "off": o, "species": sp, "level": lv})
            elif op == 0x25:
                sid = struct.unpack_from("<H", b, 1)[0]
                res["specials"][sid] = res["specials"].get(sid, 0) + 1
    return res


if __name__ == "__main__":
    out = {}
    for h in L.hacks_fr():
        r = survey(h)
        out[h["key"]] = r
        print(h["key"], "tb", len(r["tb"]), "givemon", len(r["givemon"]), "wild", len(r["wild"]))
    json.dump(out, open(sys.argv[1], "w"), indent=0)
