import json
import struct

import rematch7 as R7
from amx3ds import Garc, materialize


def first_fight_ids(L, key, tree, js):
    P = L.P
    fam = R7.FAM[P.GAME_OF.get(key, key)]
    C = R7.PATHS[fam]
    (ni, names), (ci, classes) = R7.find_tables(P, key)
    src_d, cur_d, _ = P.base_file(tree, key, C["trdata"])
    D = [Garc(src_d).get(i) for i in range(len(names))]
    src_g, cur_g, _ = P.base_file(tree, key, R7.GLOBALS)
    td = R7.title_defense_ids(cur_g)
    return R7.map_roster(js, names, classes, D, td), names


def rebuild(cur, rep):
    G = Garc(cur)
    plan, total = G.rebuild(rep)
    return materialize(plan, cur, total)


def write(L, key, tree, gym_json, level):
    P = L.P
    js = json.load(open(gym_json))
    fam = R7.FAM[P.GAME_OF.get(key, key)]
    C = R7.PATHS[fam]
    roster, names = first_fight_ids(L, key, tree, js)
    src_d, cur_d, _ = P.base_file(tree, key, C["trdata"])
    src_p, cur_p, _ = P.base_file(tree, key, C["trpoke"])
    Gd, Gp = Garc(cur_d), Garc(cur_p)
    rd, rp, want = {}, {}, {}
    for Ld in js["leaders"]:
        team = Ld["team"][:6]
        party = b"".join(R7.trpoke7(m, level) for m in team)
        for i in roster[Ld["key"]]:
            e = bytearray(Gd.get(i))
            e[3] = len(team)
            rd[(i, 0)] = bytes(e)
            rp[(i, 0)] = party
            want[i] = (Ld["key"], [(m["species"]["id"], m["species"].get("form") or 0, [x["id"] for x in m["moves"]]) for m in team])
    new_d = rebuild(cur_d, rd)
    new_p = rebuild(cur_p, rp)
    Nd, Np = Garc(new_d), Garc(new_p)
    bad = []
    for i, (lk, mons) in want.items():
        d = Nd.get(i)
        p = Np.get(i)
        if d[3] != len(mons) or len(p) != 32 * len(mons):
            bad.append((i, "count"))
            continue
        for k, (sp, fo, mv) in enumerate(mons):
            m = p[32 * k:32 * k + 32]
            lv, s, f = struct.unpack_from("<HHH", m, 14)
            moves = list(struct.unpack_from("<4H", m, 24))
            if lv != level or s != sp or f != fo or moves[:len(mv)] != mv[:4]:
                bad.append((i, k))
    for i in range(Gd.count()):
        if i not in want and (Nd.get(i) != Gd.get(i) or Np.get(i) != Gp.get(i)):
            bad.append((i, "other entry changed"))
    if bad:
        raise R7.Refused("%s gym teams do not read back: %s" % (key, bad[:8]))
    R7.write_garc(P, tree, C["trdata"], src_d, new_d)
    R7.write_garc(P, tree, C["trpoke"], src_p, new_p)
    return dict(level=level, trdata=C["trdata"], trpoke=C["trpoke"], read_back="ok",
                leaders={Ld["key"]: dict(name=names[roster[Ld["key"]][0]], trainer_ids=roster[Ld["key"]],
                                         species=[m["species"]["name"] for m in Ld["team"][:6]]) for Ld in js["leaders"]})
