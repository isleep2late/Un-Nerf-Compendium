import json
import struct



def first_fight_ids(P, key):
    C = P.REMATCH6[P.SUB[P.GAME_OF.get(key, key)]]
    out = {}
    for k, v in C["leaders"].items():
        out[k] = [v[0] if isinstance(v[0], int) else v[0][0]]
    return out, C


def rebuild(cur, rep):
    from amx3ds import Garc, materialize
    G = Garc(cur)
    plan, total = G.rebuild(rep)
    return materialize(plan, cur, total)


def write(L, key, tree, gym_json, level):
    from amx3ds import Garc
    P = L.P
    js = json.load(open(gym_json))
    roster, C = first_fight_ids(P, key)
    src_d, cur_d, _ = P.base_file(tree, key, C["trdata"])
    src_p, cur_p, _ = P.base_file(tree, key, C["trpoke"])
    Gd, Gp = Garc(cur_d), Garc(cur_p)
    cnt = 3 if C["trsize"] == 20 else 7
    rd, rp, want = {}, {}, {}
    for Ld in js["leaders"]:
        team = Ld["team"][:6]
        party = b"".join(P.trpoke6(m, level) for m in team)
        for i in roster[Ld["key"]]:
            rd[(i, 0)] = P.trdata6(Gd.get(i), C["trsize"], len(team))
            rp[(i, 0)] = party
            want[i] = (Ld["key"], [(m["species"]["id"], [x["id"] for x in m["moves"]]) for m in team])
    new_d = rebuild(cur_d, rd)
    new_p = rebuild(cur_p, rp)
    Nd, Np = Garc(new_d), Garc(new_p)
    bad = []
    for i, (lk, mons) in want.items():
        d = Nd.get(i)
        p = Np.get(i)
        if d[cnt] != len(mons) or len(p) != 18 * len(mons):
            bad.append((i, "count"))
            continue
        for k, (sp, mv) in enumerate(mons):
            m = p[18 * k:18 * k + 18]
            lv, s = struct.unpack_from("<HH", m, 2)
            moves = list(struct.unpack_from("<4H", m, 10))
            if lv != level or s != sp or moves[:len(mv)] != mv[:4]:
                bad.append((i, k))
    for i in range(Gd.count()):
        if i not in want and (Nd.get(i) != Gd.get(i) or Np.get(i) != Gp.get(i)):
            bad.append((i, "other entry changed"))
    if bad:
        raise P.Refused("%s gym teams do not read back: %s" % (key, bad[:8]))
    P.write_romfs_patch(tree, C["trdata"], src_d, new_d)
    P.write_romfs_patch(tree, C["trpoke"], src_p, new_p)
    return dict(level=level, trdata=C["trdata"], trpoke=C["trpoke"], read_back="ok",
                leaders={Ld["key"]: dict(trainer_ids=roster[Ld["key"]], species=[m["species"]["name"] for m in Ld["team"][:6]])
                         for Ld in js["leaders"]})
