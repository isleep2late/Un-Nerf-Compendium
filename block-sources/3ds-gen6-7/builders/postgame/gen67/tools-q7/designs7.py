import struct

from amx3ds import I, L, Prog, Script, lz11_compress, lz11_decompress
from designs6 import PUSH_OPS, block_end, sysreqs, proc_bounds
from zone6 import Asm

MAGIC = b"\xe0\xf1\x0a\x0a"
HALA = {
    "sm": dict(talks=[30210, 31464, 30302, 30322], choice_work=16532, gifts=[(0, 1237), (1, 1238), (2, 1239)]),
    "usum": dict(talks=[53560, 31182, 31464, 30302, 30322], choice_work=16532, gifts=[(0, 1765), (1, 1766), (2, 1767)]),
}
ADD_REST = (0, -1, 0, 2, 1)
FADE_OUT = (0, 15, 2, 0)
FADE_IN = (15, 2, 0)
PARTY_MAX = 6


def load(raw):
    packed = raw[:1] == b"\x11" and raw[4:8] != MAGIC
    data = lz11_decompress(raw) if packed else raw
    if data[4:8] != MAGIC:
        return None, packed
    return Script(data), packed


def dispatch_with(P, value):
    for x in P.ins:
        if x.op == 0x82 and any(v == value for v, _ in x.crefs) and any(v == -1 for v, _ in x.crefs):
            return x
    return None


def suspend_proc(A):
    hits = sorted({proc_bounds(A, x)[0] for x in sysreqs(A, "_Suspend")})
    if not hits:
        raise ValueError("script has no suspend function")
    return A.P.ins[hits[0]]


def wait_fade(A, tag, suspend):
    ins = [L(tag + "_w")]
    ins += A.nat("FadeWait_")
    ins += [I("JNZ", 0, ref=tag + "_d"), I("PUSH.P.C", 1), I("PUSH.P.C", 4), I("CALL", 0, ref=suspend),
            I("JUMP", 0, ref=tag + "_w"), L(tag + "_d")]
    return ins


def give_next(A, tag, d):
    suspend = suspend_proc(A)
    ins = [L(tag), I("PROC")]
    ins += A.nat("PokePartyGetCount", 0)
    ins += [I("CONST.P.alt", 1), I("JSLESS", 0, ref=tag + "_no")]
    for n, (gift, flag) in enumerate(d["gifts"]):
        nxt = "%s_n%d" % (tag, n)
        room = "%s_r%d" % (tag, n)
        ins += A.nat("WorkGet", d["choice_work"])
        ins += [I("CONST.P.alt", gift), I("JEQ", 0, ref=nxt)]
        ins += A.nat("FlagGet", flag)
        ins += [I("JNZ", 0, ref=nxt)]
        ins += A.nat("PokePartyGetCount", 0)
        ins += [I("CONST.P.alt", PARTY_MAX), I("JSLESS", 0, ref=room)]
        ins += A.nat("BoxIsFull")
        ins += [I("JNZ", 0, ref=tag + "_no"), L(room)]
        ins += A.nat("FadeOut_", *FADE_OUT)
        ins += wait_fade(A, "%s_o%d" % (tag, n), suspend)
        ins += A.nat("PokemonAdd", gift, *ADD_REST)
        ins += A.nat("FlagSet", flag)
        ins += A.nat("FadeIn_", *FADE_IN)
        ins += wait_fade(A, "%s_i%d" % (tag, n), suspend)
        ins += [I("JUMP", 0, ref=tag + "_yes"), L(nxt)]
    ins += [L(tag + "_no"), I("ZERO.pri"), I("RETN"), L(tag + "_yes"), I("CONST.P.pri", 1), I("RETN")]
    return ins


def hala(G, fam):
    d = HALA[fam]
    left = set(d["talks"])
    out = []
    for i in range(G.count()):
        if not left:
            break
        raw = G.get(i)
        S, packed = load(raw)
        if S is None:
            continue
        P = Prog(S.code())
        here = [v for v in sorted(left) if dispatch_with(P, v) is not None]
        if not here:
            continue
        A = Asm(S)
        for v in here:
            tbl = dispatch_with(A.P, v)
            orig = A.case_target(tbl, v)
            done = block_end(A, orig)
            stub = "q6hala_s%d" % v
            A.append([L(stub), I("PUSH.P.C", 0), I("CALL", 0, ref="q6hala"), I("JNZ", 0, ref=done), I("JUMP", 0, ref=orig)])
            tbl.crefs = [(c, stub if c == v else t) for c, t in tbl.crefs]
            left.discard(v)
        A.append(give_next(A, "q6hala", d))
        new = A.build()
        out.append(dict(index=i, old=raw, new=lz11_compress(new) if packed else new, packed=packed, talks=here,
                        old_script=lz11_decompress(raw) if packed else raw, new_script=new))
    if left:
        raise ValueError("Hala talk scripts not found: %s" % sorted(left))
    return out


HALA_ZONE = dict(path="a/0/8/2", entry=18, anchor=30322, stages=(8, 16))


def hala_zone_script(S, fam):
    d = HALA[fam]
    A = Asm(S)
    try:
        calls = sysreqs(A, "GlobalCall")
    except KeyError:
        return None
    anchor = [x for x in calls if A.P.ins[A.P.index(x) - 1].op in PUSH_OPS and A.P.ins[A.P.index(x) - 1].args[0] == HALA_ZONE["anchor"]]
    if len(anchor) != 1:
        return None
    done = A.P.ins[A.P.index(anchor[0]) + 1]
    if done.op != I("JUMP", 0).op:
        raise ValueError("Hala's talk does not end its stage branch with a jump")
    done = done.ref
    a, b = proc_bounds(A, anchor[0])
    eq, jz = I("EQ.P.C.pri", 0).op, I("JZER", 0).op
    hooked = []
    for x in list(A.P.ins[a:b]):
        if x.op == eq and x.args[0] in HALA_ZONE["stages"]:
            nxt = A.P.ins[A.P.index(x) + 1]
            if nxt.op != jz:
                raise ValueError("stage check is not followed by a branch")
            A.P.insert_after(nxt, [I("PUSH.P.C", 0), I("CALL", 0, ref="q7halaz"), I("JNZ", 0, ref=done)])
            hooked.append(x.args[0])
    if sorted(hooked) != sorted(HALA_ZONE["stages"]):
        raise ValueError("expected Hala's stage 8 and stage 16 branches, found %s" % hooked)
    A.append(give_next(A, "q7halaz", d))
    return A.build()


ZS_ALIGN = 0x80


def zs_unpack(mini):
    if mini[:2] != b"ZS":
        raise ValueError("not a zone script pack")
    n = struct.unpack_from("<H", mini, 2)[0]
    offs = struct.unpack_from("<%dI" % (n + 1), mini, 4)
    return offs[0], [mini[offs[i]:offs[i + 1]] for i in range(n)]


def zs_pack(start, files):
    head = bytearray(b"ZS" + struct.pack("<H", len(files)))
    body = bytearray()
    offs = []
    for f in files:
        offs.append(start + len(body))
        body += f
        while len(body) % ZS_ALIGN:
            body.append(0)
    offs.append(start + len(body))
    for o in offs:
        head += struct.pack("<I", o)
    if len(head) > start:
        raise ValueError("zone script pack header does not fit")
    head += b"\0" * (start - len(head))
    return bytes(head + body)


def hala_zone(G, fam):
    i = HALA_ZONE["entry"]
    raw = G.get(i)
    packed = raw[:1] == b"\x11"
    mini = lz11_decompress(raw) if packed else raw
    start, files = zs_unpack(mini)
    if zs_pack(start, files) != mini:
        raise ValueError("zone script pack does not round-trip")
    files = list(files)
    for k, f in enumerate(files):
        if len(f) < 0x38 or f[4:8] != MAGIC:
            continue
        new = hala_zone_script(Script(f), fam)
        if new is None:
            continue
        old = f
        files[k] = new
        out = zs_pack(start, files)
        return [dict(index=i, old=raw, new=lz11_compress(out) if packed else out, packed=packed, talks=list(HALA_ZONE["stages"]),
                     old_script=old, new_script=new, zone_script=k)]
    raise ValueError("Hala's Iki Town talk was not found in zone script entry %d" % i)
