import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDERS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(BUILDERS, "postgame", "gen67", "tools-q7"))
sys.path.insert(0, os.path.join(BUILDERS, "takeall-gen7"))
from amx3ds import Garc, I, Prog, Script, fnv, lz11_compress, lz11_decompress, materialize

MAGIC = b"\xe0\xf1\x0a\x0a"
POSTMAN_COUNT = fnv("PostmanGetGiftCount")
FLAG_GET = fnv("FlagGet")
KIND_TYPES = 4
QUIET = 0x200
TYPE_NULL_FLAG = 499
FLAG_SET = fnv("FlagSet")
COSMOG = 789
COSMOG_GIFT = 18
COSMOG_FLAG = 1216
SECOND_FLAG = 503
MASTER_BALL_CALL = [("PUSH.C", 65539), ("PUSH.P.C", 1), ("PUSH.P.C", 1), ("PUSH.P.C", 2), ("PUSH.P.C", 16)]
SYSREQ = I("SYSREQ.N", 0, 0).op
PUSH_PC = I("PUSH.P.C", 0).op
JZER = I("JZER", 0).op
JUMP = I("JUMP", 0).op
JNZ = I("JNZ", 0).op
CALL = I("CALL", 0).op
ROM_VERSION = fnv("RomGetVersion")
PUSH_PRI = I("PUSH.pri").op
PUSH_PS = I("PUSH.P.S", 0).op
SUN, MOON = 30, 31


def load(raw):
    packed = raw[:1] == b"\x11" and raw[4:8] != MAGIC
    d = lz11_decompress(raw) if packed else raw
    return (Script(d) if d[4:8] == MAGIC else None), packed


def postman(S, P):
    nat = S.natives()
    if POSTMAN_COUNT not in nat:
        return 0
    idx = nat.index(POSTMAN_COUNT)
    n = 0
    for k, x in enumerate(P.ins):
        if x.op == SYSREQ and x.args[0] == idx and k and P.ins[k - 1].op == PUSH_PC and P.ins[k - 1].args[0] == KIND_TYPES:
            P.ins[k - 1].args[0] = KIND_TYPES | QUIET
            n += 1
    return n


def type_null(S, P):
    nat = S.natives()
    if FLAG_GET not in nat:
        return 0
    idx = nat.index(FLAG_GET)
    n = 0
    for k in range(1, len(P.ins) - 1):
        a, b, c = P.ins[k - 1], P.ins[k], P.ins[k + 1]
        if a.op == PUSH_PC and a.args[0] == TYPE_NULL_FLAG and b.op == SYSREQ and b.args[0] == idx and c.op == JZER:
            c.op = JUMP
            n += 1
    return n


def master_ball(S, P):
    want = [(I(n, 0).op, v) for n, v in MASTER_BALL_CALL]
    hits = []
    for k in range(len(P.ins) - len(want)):
        seq = P.ins[k:k + len(want) + 1]
        if seq[-1].op == CALL and all(x.op == o and x.args and x.args[0] == v for x, (o, v) in zip(seq, want)):
            hits.append(k)
    for k in reversed(hits):
        seq = P.ins[k:k + len(want) + 1]
        again = [I(n, v) for n, v in MASTER_BALL_CALL] + [I("CALL", 0, ref=seq[-1].ref)]
        P.insert_after(seq[-1], again)
    return len(hits)


def cosmog(S, P):
    nat = S.natives()
    if FLAG_SET not in nat:
        return 0
    idx = nat.index(FLAG_SET)
    want = [(PUSH_PC, 0), (PUSH_PC, COSMOG), (PUSH_PC, COSMOG_GIFT), (PUSH_PC, 12)]
    hits = []
    for k in range(len(P.ins) - 6):
        seq = P.ins[k:k + 6]
        if not all(x.op == o and x.args[0] == v for x, (o, v) in zip(seq, want)):
            continue
        if seq[4].op != CALL or seq[5].op != JNZ:
            continue
        t = P.index(seq[5].ref)
        a, b = P.ins[t], P.ins[t + 1]
        if a.op == PUSH_PC and a.args[0] == COSMOG_FLAG and b.op == SYSREQ and b.args[0] == idx:
            hits.append((seq[4].ref, b))
    for target, after in hits:
        P.insert_after(after, [I("PUSH.P.C", SECOND_FLAG), I("SYSREQ.N", idx, 4), I("PUSH.P.C", 0), I("PUSH.P.C", COSMOG),
                               I("PUSH.P.C", COSMOG_GIFT), I("PUSH.P.C", 12), I("CALL", 0, ref=target)])
    return len(hits)


def ub_reveal(S, P, other):
    nat = S.natives()
    if ROM_VERSION not in nat:
        return 0
    idx = nat.index(ROM_VERSION)
    hits = []
    for k in range(len(P.ins) - 7):
        a, b, c, d, e, f, g = P.ins[k:k + 7]
        if not (a.op == SYSREQ and a.args[0] == idx and b.op == PUSH_PRI and c.op == PUSH_PS and c.args[0] == -16
                and d.op == PUSH_PC and d.args[0] == 8 and e.op == CALL):
            continue
        if f.op == PUSH_PC and f.args[0] == 30 and g.op == PUSH_PC and g.args[0] == 60:
            hits.append(e)
    for e in hits:
        P.insert_after(e, [I("PUSH.P.C", other), I("PUSH.P.S", -16), I("PUSH.P.C", 8), I("CALL", 0, ref=e.ref)])
    return len(hits)


def edit(src, other=None):
    G = Garc(src)
    rep = {}
    info = dict(postman=[], type_null=[], master_ball=[], cosmog=[], ub_reveal=[])
    for i in range(G.count()):
        raw = G.get(i)
        S, packed = load(raw)
        if S is None:
            continue
        P = Prog(S.code())
        a, b, c, e = postman(S, P), type_null(S, P), master_ball(S, P), cosmog(S, P)
        u = ub_reveal(S, P, other) if other else 0
        if not (a or b or c or e or u):
            continue
        if u:
            info["ub_reveal"].append((i, u))
        if e:
            info["cosmog"].append((i, e))
        if a:
            info["postman"].append((i, a))
        if b:
            info["type_null"].append((i, b))
        if c:
            info["master_ball"].append((i, c))
        new = S.build(P.encode())
        out = lz11_compress(new) if packed else new
        if packed and lz11_decompress(out) != new:
            raise SystemExit("LZ11 round trip failed")
        rep[(i, 0)] = out
    if [n for _, n in info["postman"]] != [3]:
        raise SystemExit("delivery person talk script: expected one script with 3 count calls, found %s" % info["postman"])
    if [n for _, n in info["type_null"]] != [1]:
        raise SystemExit("Type: Null gift check: expected exactly one, found %s" % info["type_null"])
    if [n for _, n in info["master_ball"]] != [1]:
        raise SystemExit("Master Ball gift call: expected exactly one, found %s" % info["master_ball"])
    if [n for _, n in info["cosmog"]] != [1]:
        raise SystemExit("Cosmog gift: expected exactly one, found %s" % info["cosmog"])
    if other and [n for _, n in info["ub_reveal"]] != [1]:
        raise SystemExit("Ultra Beast reveal call: expected exactly one, found %s" % info["ub_reveal"])
    plan, total = G.rebuild(rep)
    out = materialize(plan, src, total)
    G2 = Garc(out)
    for i, (vec, subs) in enumerate(G.entries):
        for b, _s, _e, _l in subs:
            if G2.get(i, b) != rep.get((i, b), G.get(i, b)):
                raise SystemExit("archive rebuild changed entry %d" % i)
    return out, info
