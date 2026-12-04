from amx3ds import I, L, fnv
from zone6 import Asm, Zone6

GIFT_PARAM = 0x2BA0CB46
GIFT_RESULT = 0x9E1F7CDA
GIFT_SCRIPT = 2002

XY_TIERNO = dict(zone=8, choice_work=16432, gifts=[(0, 1080), (1, 1081), (2, 1082)],
                 ready=("work_ge", 16500, 2), furniture=dict(script=18, x=450, y=545, w=2, h=1, elev=153))
XY_KANTO = dict(zone=85, choice_work=16443, gifts=[(3, 1083), (4, 1084), (5, 1085)],
                ready=("flag", 319), talk_script=8)
ORAS_HOENN = dict(zone=23, choice_work=16432, gifts=[(0, 1095), (1, 1096), (2, 1097)],
                  ready=("work_ge", 16502, 3), bag_npc=4, bag_flag=779, bag_script=14, bag_global=2000,
                  hide_at=0x2178)
ORAS_FOSSILS = dict(zone=35, root=dict(fn=0x15F8, other_flag=(0x1678, 0x167C), sink=(0x170C, 0x1788)),
                    claw=dict(fn=0x17F4, other_flag=(0x1864, 0x1868), sink=(0x1908, 0x1984)))


def give_next(A, tag, d, all_taken_hide=None):
    ins = [L(tag), I("PROC")]
    kind = d["ready"]
    if kind[0] == "work_ge":
        ins += A.nat("WorkGet", kind[1])
        ins += [I("CONST.P.alt", kind[2]), I("JSLESS", 0, ref=tag + "_no")]
    else:
        ins += A.nat("FlagGet", kind[1])
        ins += [I("JZER", 0, ref=tag + "_no")]
    for n, (gift, flag) in enumerate(d["gifts"]):
        nxt = "%s_n%d" % (tag, n)
        ins += A.nat("WorkGet", d["choice_work"])
        ins += [I("CONST.P.alt", gift), I("JEQ", 0, ref=nxt)]
        ins += A.nat("FlagGet", flag)
        ins += [I("JNZ", 0, ref=nxt)]
        ins += A.nat(GIFT_PARAM, 0, gift)
        ins += A.nat(GIFT_PARAM, 1, 0)
        ins += A.nat("GlobalCall", GIFT_SCRIPT)
        ins += A.nat(GIFT_RESULT, 0)
        ins += [I("JZER", 0, ref=tag + "_no")]
        ins += A.nat("FlagSet", flag)
        if all_taken_hide is not None:
            ins += [I("JUMP", 0, ref=tag + "_hide")]
        else:
            ins += [I("JUMP", 0, ref=tag + "_yes")]
        ins += [L(nxt)]
    ins += [L(tag + "_no"), I("ZERO.pri"), I("RETN")]
    if all_taken_hide is not None:
        ins += [L(tag + "_hide")]
        for n, (gift, flag) in enumerate(d["gifts"]):
            skip = "%s_h%d" % (tag, n)
            ins += A.nat("WorkGet", d["choice_work"])
            ins += [I("CONST.P.alt", gift), I("JEQ", 0, ref=skip)]
            ins += A.nat("FlagGet", flag)
            ins += [I("JZER", 0, ref=tag + "_yes")]
            ins += [L(skip)]
        ins += A.nat("FlagSet", all_taken_hide)
    ins += [L(tag + "_yes"), I("CONST.P.pri", 1), I("RETN")]
    return ins


def block_end(A, target):
    k = A.P.index(target)
    for x in A.P.ins[k:k + 8]:
        if x.op == 0x33:
            return x.ref
    raise ValueError("no JUMP after case target")


def hook_existing_case(A, value, tag):
    tbl = None
    for x in A.P.ins:
        if x.op == 0x82 and any(v == value for v, _ in x.crefs) and any(v == -1 for v, _ in x.crefs):
            tbl = x
    if tbl is None:
        raise KeyError(value)
    orig = A.case_target(tbl, value)
    done = block_end(A, orig)
    stub = tag + "_stub"
    A.append([L(stub), I("PUSH.P.C", 0), I("CALL", 0, ref=tag), I("JNZ", 0, ref=done), I("JUMP", 0, ref=orig)])
    tbl.crefs = [(v, stub if v == value else t) for v, t in tbl.crefs]
    return tbl


def add_new_case(A, value, tag, fallback_global=None):
    tbl = None
    for x in A.P.ins:
        if x.op == 0x82 and any(v == -1 for v, _ in x.crefs) and len(x.crefs) > 2:
            tbl = x
    done = block_end(A, A.case_target(tbl, -1))
    if any(v == value for v, _ in tbl.crefs):
        raise ValueError("script id %d already used" % value)
    stub = tag + "_stub"
    body = [L(stub), I("PUSH.P.C", 0), I("CALL", 0, ref=tag)]
    if fallback_global is not None:
        body += [I("JNZ", 0, ref=done)]
        body += A.nat("GlobalCall", fallback_global)
    body += [I("JUMP", 0, ref=done)]
    A.append(body)
    A.add_case(tbl, value, stub)
    return tbl


def xy_tierno(G):
    d = XY_TIERNO
    z = Zone6(G.get(d["zone"]))
    A = Asm(z.map_script)
    add_new_case(A, d["furniture"]["script"], "q5kalos")
    A.append(give_next(A, "q5kalos", d))
    f = d["furniture"]
    z.add_furniture(f["script"], f["x"], f["y"], f["w"], f["h"], f["elev"])
    return d["zone"], z.build(map_script_bytes=A.build())


def xy_kanto(G):
    d = XY_KANTO
    z = Zone6(G.get(d["zone"]))
    A = Asm(z.map_script)
    hook_existing_case(A, d["talk_script"], "q5kanto")
    A.append(give_next(A, "q5kanto", d))
    return d["zone"], z.build(map_script_bytes=A.build())


def oras_hoenn(G):
    d = ORAS_HOENN
    z = Zone6(G.get(d["zone"]))
    A = Asm(z.map_script)
    x = A.P.find(d["hide_at"])
    assert x.op == 0xBC and x.args[0] == d["bag_flag"]
    nxt = A.P.ins[A.P.index(x) + 1]
    assert nxt.op == 0x87
    A.P.remove(x, nxt)
    add_new_case(A, d["bag_script"], "q5hoenn", fallback_global=d["bag_global"])
    A.append(give_next(A, "q5hoenn", d, all_taken_hide=d["bag_flag"]))
    old = z.set_npc_script(d["bag_npc"], d["bag_script"])
    assert old == d["bag_global"]
    return d["zone"], z.build(map_script_bytes=A.build())


def oras_fossils(G):
    d = ORAS_FOSSILS
    z = Zone6(G.get(d["zone"]))
    A = Asm(z.map_script)
    for k in ("root", "claw"):
        e = d[k]
        a, b = e["other_flag"]
        x, y = A.P.find(a), A.P.find(b)
        assert x.op == 0xBC and y.op == 0x87
        A.P.remove(x, y)
        a, b = e["sink"]
        x, y = A.P.find(a), A.P.find(b)
        assert x.op == 0xBC and y.op == 0x31
        A.P.remove(x, y)
    return d["zone"], z.build(map_script_bytes=A.build())


XY_FOSSIL = dict(zone=304, talk_script=10, jaw=710, sail=711, ready_work=16520, ready_value=5, champion=2640,
                 talker_work=32785, flag_jaw=1086, flag_sail=1087, flag_turn=1088)
XY_BIRDS = dict(zone=351, in_den=0x50BA52E6, species=0x7C7359E2, result=0xBC3EF60B, mark=0xD47509A8, captured=4,
                champion=2640, starter_work=16432, flag_first=1089, flag_mode=1090,
                birds=[(144, 0, 1091), (145, 1, 1092), (146, 2, 1093)])

PROC = 0x2E
CALL = 0x31
SYSREQ_N = 0x87
PUSH_OPS = (0xBC, 0x27)


def native_index(A, name):
    h = name if isinstance(name, int) else fnv(name)
    nat = A.S.natives()
    if h not in nat:
        raise KeyError("native %s not in script" % (name if isinstance(name, str) else "%08x" % name))
    return nat.index(h)


def proc_bounds(A, x):
    k = A.P.index(x)
    a = k
    while A.P.ins[a].op != PROC:
        a -= 1
    b = k + 1
    while b < len(A.P.ins) and A.P.ins[b].op != PROC:
        b += 1
    return a, b


def sysreqs(A, name):
    idx = native_index(A, name)
    return [x for x in A.P.ins if x.op == SYSREQ_N and x.args[0] == idx]


def proc_with_native(A, name):
    hits = {proc_bounds(A, x)[0] for x in sysreqs(A, name)}
    if len(hits) != 1:
        raise ValueError("expected one function using %s, found %d" % (name, len(hits)))
    return A.P.ins[hits.pop()]


def calls_in(A, proc):
    a, b = proc_bounds(A, proc)
    return [x for x in A.P.ins[a:b] if x.op == CALL]


def retarget(A, old, label):
    for y in A.P.ins:
        if y.ref is old:
            y.ref = label
        if y.dref is old:
            y.dref = label
        if y.crefs:
            y.crefs = [(v, label if t is old else t) for v, t in y.crefs]


def case_handler(A, value):
    for x in A.P.ins:
        if x.op == 0x82 and any(v == value for v, _ in x.crefs) and any(v == -1 for v, _ in x.crefs):
            t = A.case_target(x, value)
            k = A.P.index(t)
            for y in A.P.ins[k:k + 4]:
                if y.op == CALL:
                    return y.ref
    raise KeyError(value)


def xy_fossil(G):
    d = XY_FOSSIL
    z = Zone6(G.get(d["zone"]))
    A = Asm(z.map_script)
    give_fn = proc_with_native(A, "ItemAddCheck")
    marked = 0
    for x in list(A.P.ins):
        if x.op == CALL and x.ref is give_fn:
            k = A.P.index(x)
            item = A.P.ins[k - 2]
            if item.op in PUSH_OPS and item.args[0] in (d["jaw"], d["sail"]):
                flag = d["flag_jaw"] if item.args[0] == d["jaw"] else d["flag_sail"]
                A.P.insert_after(x, A.nat("FlagSet", flag))
                marked += 1
    if marked != 2:
        raise ValueError("expected the two fossil gifts in the scene, found %d" % marked)
    handler = case_handler(A, d["talk_script"])
    talk_calls = calls_in(A, handler)
    talk_fn = talk_calls[-1].ref
    inner = calls_in(A, talk_fn)
    if len(inner) < 4 or not any(x in sysreqs(A, "LastKeyWait") for x in A.P.ins[slice(*proc_bounds(A, talk_fn))]):
        raise ValueError("talk helper not recognised")
    begin_fn, close_fn, end_fn = inner[0].ref, inner[-2].ref, inner[-1].ref

    def give(tag, item, after):
        ins = A.nat("WorkGet", d["talker_work"])
        ins += [I("PUSH.pri"), I("PUSH.P.C", 4), I("CALL", 0, ref=begin_fn)]
        ins += A.nat("ItemAddCheck", item, 1)
        ins += [I("JZER", 0, ref=tag + "_full")]
        ins += [I("PUSH.P.C", 1), I("PUSH.P.C", 1), I("PUSH.P.C", item), I("PUSH.P.C", 12), I("CALL", 0, ref=give_fn)]
        ins += after
        ins += [I("JUMP", 0, ref=tag + "_end"), L(tag + "_full")]
        ins += [I("PUSH.P.C", 1), I("PUSH.P.C", 1), I("PUSH.P.C", item), I("PUSH.P.C", 12), I("CALL", 0, ref=give_fn)]
        ins += [L(tag + "_end"), I("PUSH.P.C", 0), I("PUSH.P.C", 4), I("CALL", 0, ref=close_fn)]
        ins += [I("PUSH.P.C", 0), I("CALL", 0, ref=end_fn), I("JUMP", 0, ref="q6fossil_yes")]
        return ins

    hook_existing_case(A, d["talk_script"], "q6fossil")
    ins = [L("q6fossil"), I("PROC")]
    ins += A.nat("WorkGet", d["ready_work"])
    ins += [I("CONST.P.alt", d["ready_value"]), I("JSLESS", 0, ref="q6fossil_no")]
    ins += A.nat("FlagGet", d["champion"])
    ins += [I("JNZ", 0, ref="q6fossil_post")]
    ins += A.nat("FlagGet", d["flag_jaw"])
    ins += [I("JZER", 0, ref="q6fossil_j")]
    ins += A.nat("FlagGet", d["flag_sail"])
    ins += [I("JZER", 0, ref="q6fossil_s"), I("JUMP", 0, ref="q6fossil_no")]
    ins += [L("q6fossil_post")]
    ins += A.nat("FlagGet", d["flag_turn"])
    ins += [I("JNZ", 0, ref="q6fossil_ps")]
    ins += give("q6fossil_g0", d["jaw"], A.nat("FlagSet", d["flag_turn"]))
    ins += [L("q6fossil_ps")]
    ins += give("q6fossil_g1", d["sail"], A.nat("FlagReset", d["flag_turn"]))
    ins += [L("q6fossil_j")]
    ins += give("q6fossil_g2", d["jaw"], A.nat("FlagSet", d["flag_jaw"]))
    ins += [L("q6fossil_s")]
    ins += give("q6fossil_g3", d["sail"], A.nat("FlagSet", d["flag_sail"]))
    ins += [L("q6fossil_no"), I("ZERO.pri"), I("RETN"), L("q6fossil_yes"), I("CONST.P.pri", 1), I("RETN")]
    A.append(ins)
    return d["zone"], z.build(map_script_bytes=A.build())


def bird_next(A, d, tag):
    ins = [L(tag), I("PROC")]
    ins += A.nat(d["in_den"])
    ins += [I("JNZ", 0, ref=tag + "_none")]
    ins += A.nat("FlagGet", d["champion"])
    ins += [I("JNZ", 0, ref=tag + "_post")]
    ins += A.nat("FlagGet", d["flag_first"])
    ins += [I("JZER", 0, ref=tag + "_none")]
    for sp, starter, flag in d["birds"]:
        nx = "%s_a%d" % (tag, sp)
        ins += A.nat("WorkGet", d["starter_work"])
        ins += [I("CONST.P.alt", starter), I("JEQ", 0, ref=nx)]
        ins += A.nat("FlagGet", flag)
        ins += [I("JNZ", 0, ref=nx), I("CONST.P.pri", sp), I("RETN"), L(nx)]
    ins += [I("JUMP", 0, ref=tag + "_none"), L(tag + "_post")]
    for sp, starter, flag in d["birds"]:
        nx = "%s_b%d" % (tag, sp)
        ins += A.nat("FlagGet", flag)
        ins += [I("JNZ", 0, ref=nx), I("CONST.P.pri", sp), I("RETN"), L(nx)]
    for sp, starter, flag in d["birds"]:
        ins += A.nat("FlagReset", flag)
    ins += [I("CONST.P.pri", d["birds"][0][0]), I("RETN"), L(tag + "_none"), I("ZERO.pri"), I("RETN")]
    return ins


def xy_birds(G):
    d = XY_BIRDS
    z = Zone6(G.get(d["zone"]))
    E = Asm(z.ent_script)
    den = sysreqs(E, d["in_den"])
    if len(den) != 1:
        raise ValueError("den check not found in the zone start script")
    k = E.P.index(den[0])
    jz = E.P.ins[k + 1]
    if jz.op != 0x35:
        raise ValueError("den check is not followed by a branch")
    arm = E.P.ins[k + 2]
    other = jz.ref
    E.P.insert_before(other, [L("q6den_else"), I("PUSH.P.C", 0), I("CALL", 0, ref="q6den_next"), I("JNZ", 0, ref=arm)])
    retarget(E, other, "q6den_else")
    E.append(bird_next(E, d, "q6den_next"))

    A = Asm(z.map_script)
    sp = sysreqs(A, d["species"])
    if len(sp) != 1:
        raise ValueError("species read not found")
    stor = A.P.ins[A.P.index(sp[0]) + 1]
    if stor.op != 0xB1:
        raise ValueError("species is not stored in a local")
    sp_local = stor.args[0]
    a, b = proc_bounds(A, sp[0])
    body = A.P.ins[a:b]
    res = [x for x in body if x.op == SYSREQ_N and x.args[0] == native_index(A, d["result"])]
    marks = [x for x in body if x.op == SYSREQ_N and x.args[0] == native_index(A, d["mark"])]
    if len(res) != 1 or len(marks) != 2:
        raise ValueError("battle result handling not recognised")
    rstor = A.P.ins[A.P.index(res[0]) + 1]
    if rstor.op != 0xB1:
        raise ValueError("battle result is not stored in a local")
    res_local = rstor.args[0]
    for n, m in enumerate(marks):
        push = A.P.ins[A.P.index(m) - 1]
        if push.op not in PUSH_OPS:
            raise ValueError("unexpected argument for the roamer mark")
        pre = "q6bird_m%d" % n
        skip = "q6bird_s%d" % n
        A.P.insert_before(push, [L(pre)] + A.nat("FlagGet", d["flag_mode"]) + [I("JNZ", 0, ref=skip)])
        retarget(A, push, pre)
        A.P.insert_after(m, [L(skip)])
    after = [I("LOAD.P.S.pri", res_local), I("EQ.P.C.pri", d["captured"]), I("JZER", 0, ref="q6bird_nc")]
    after += A.nat("FlagGet", d["flag_mode"])
    after += [I("JZER", 0, ref="q6bird_rc")]
    for spc, starter, flag in d["birds"]:
        nx = "q6bird_c%d" % spc
        after += [I("LOAD.P.S.pri", sp_local), I("EQ.P.C.pri", spc), I("JZER", 0, ref=nx)]
        after += A.nat("FlagSet", flag)
        after += [I("JUMP", 0, ref="q6bird_nc"), L(nx)]
    after += [I("JUMP", 0, ref="q6bird_nc"), L("q6bird_rc")]
    after += A.nat("FlagSet", d["flag_first"])
    after += [L("q6bird_nc")]
    A.P.insert_after(rstor, after)
    pick = [I("PUSH.P.C", 0), I("CALL", 0, ref="q6bird_next"), I("JZER", 0, ref="q6bird_ret"), I("STOR.P.S.pri", sp_local)]
    pick += A.nat("FlagSet", d["flag_mode"])
    pick += [I("JUMP", 0, ref="q6bird_go"), L("q6bird_ret")]
    pick += A.nat("FlagReset", d["flag_mode"])
    pick += [L("q6bird_go")]
    A.P.insert_after(stor, pick)
    A.append(bird_next(A, d, "q6bird_next"))
    return d["zone"], z.build(ent_script_bytes=E.build(), map_script_bytes=A.build())


ORAS_RAYQUAZA = dict(zone=181, script=7, x=40, y=23, elev=90, state_work=16593, state_scene=3, state_done=4, champion=2720,
                     encounter=28, flag_done=1098)
XY_LEGEND = dict(zone=21, talk_script=22, gone=948, champion=2640, version=0xEB6A8CAE, version_x=24, encounter_x=12,
                 encounter_y=1, flag_done=1094)
BATTLE_RESULT = 0xBC3EF60B
BATTLE_LOST = 0xF55334CC
PARTY_MAX = 6


def fade_in_proc(A):
    proc, pc, retn = I("PROC").op, I("PUSH.P.C", 0).op, I("RETN").op
    ins = A.P.ins
    for k, x in enumerate(ins):
        if x.op != proc or k + 3 >= len(ins):
            continue
        a, b = ins[k + 1], ins[k + 2]
        if a.op == pc and b.op == pc and a.args[0] == 4 and b.args[0] == 2:
            body = []
            for y in ins[k + 1:k + 10]:
                if y.op == proc:
                    break
                body.append(y)
            if body and body[-1].op == retn and any(y.op == CALL for y in body):
                return x
    raise ValueError("no fade-in helper in this script")


def suspend_proc6(A):
    hits = sorted({proc_bounds(A, x)[0] for x in sysreqs(A, "_Suspend")})
    if not hits:
        raise ValueError("script has no suspend function")
    return A.P.ins[hits[0]]


def rebattle(A, tag, gate, battle, flag_done):
    suspend = suspend_proc6(A)
    fade = fade_in_proc(A)
    ins = [L(tag), I("PROC")] + gate
    ins += A.nat("FlagGet", flag_done)
    ins += [I("JNZ", 0, ref=tag + "_no")]
    ins += A.nat("PokePartyGetCount", 0)
    ins += [I("CONST.P.alt", PARTY_MAX), I("JSLESS", 0, ref=tag + "_room")]
    ins += A.nat("BoxIsFull")
    ins += [I("JNZ", 0, ref=tag + "_no"), L(tag + "_room")]
    ins += battle
    ins += [I("PUSH.P.C", 1), I("PUSH.P.C", 4), I("CALL", 0, ref=suspend)]
    ins += A.nat(BATTLE_RESULT)
    ins += [I("JNZ", 0, ref=tag + "_won")]
    ins += A.nat(BATTLE_LOST)
    ins += [I("JUMP", 0, ref=tag + "_yes"), L(tag + "_won")]
    ins += A.nat("FlagSet", flag_done)
    ins += [I("PUSH.P.C", 0), I("CALL", 0, ref=fade)]
    ins += [L(tag + "_yes"), I("CONST.P.pri", 1), I("RETN"), L(tag + "_no"), I("ZERO.pri"), I("RETN")]
    return ins


def oras_rayquaza(G):
    d = ORAS_RAYQUAZA
    z = Zone6(G.get(d["zone"]))
    E = Asm(z.ent_script)
    reads = [x for x in sysreqs(E, "WorkGet") if E.P.ins[E.P.index(x) - 1].op in PUSH_OPS
             and E.P.ins[E.P.index(x) - 1].args[0] == d["state_work"]]
    if not reads:
        raise ValueError("Sky Pillar state check not found in the zone start script")
    head = E.P.ins[proc_bounds(E, reads[0])[0]]
    mark = E.nat("WorkGet", d["state_work"])
    mark += [I("EQ.P.C.pri", d["state_scene"]), I("JZER", 0, ref="q7ray_ns")]
    mark += E.nat("FlagSet", d["flag_done"])
    mark += [L("q7ray_ns")]
    E.P.insert_after(head, mark)
    A = Asm(z.map_script)
    add_new_case(A, d["script"], "q7ray")
    gate = A.nat("WorkGet", d["state_work"])
    gate += [I("CONST.P.alt", d["state_done"]), I("JSLESS", 0, ref="q7ray_no")]
    gate += A.nat("FlagGet", d["champion"])
    gate += [I("JZER", 0, ref="q7ray_no")]
    A.append(rebattle(A, "q7ray", gate, A.nat("CallWildBattle", d["encounter"]), d["flag_done"]))
    z.add_furniture(d["script"], d["x"], d["y"], 1, 1, d["elev"])
    return d["zone"], z.build(ent_script_bytes=E.build(), map_script_bytes=A.build())


def xy_legend(G):
    d = XY_LEGEND
    z = Zone6(G.get(d["zone"]))
    A = Asm(z.map_script)
    hook_existing_case(A, d["talk_script"], "q7xyl")
    gate = A.nat("FlagGet", d["gone"])
    gate += [I("JZER", 0, ref="q7xyl_no")]
    gate += A.nat("FlagGet", d["champion"])
    gate += [I("JZER", 0, ref="q7xyl_no")]
    battle = A.nat(d["version"])
    battle += [I("EQ.P.C.pri", d["version_x"]), I("JZER", 0, ref="q7xyl_y")]
    battle += A.nat("CallWildBattle", d["encounter_x"])
    battle += [I("JUMP", 0, ref="q7xyl_b"), L("q7xyl_y")]
    battle += A.nat("CallWildBattle", d["encounter_y"])
    battle += [L("q7xyl_b")]
    A.append(rebattle(A, "q7xyl", gate, battle, d["flag_done"]))
    return d["zone"], z.build(map_script_bytes=A.build())


FAMILY = {
    "xy": [xy_tierno, xy_kanto, xy_fossil, xy_birds, xy_legend],
    "oras": [oras_hoenn, oras_fossils, oras_rayquaza],
}
