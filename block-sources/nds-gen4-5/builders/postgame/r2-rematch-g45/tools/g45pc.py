"""Lane R2-rom-g45 (quant14): finders for the trainer-party builders of Gens 4-5 (sites found by code shape)."""
import struct

u16 = lambda b, o: struct.unpack_from('<H', b, o)[0]
u32 = lambda b, o: struct.unpack_from('<I', b, o)[0]


def bl_target(B, p, ram):
    if p < 0 or p + 4 > len(B):
        return None
    h1, h2 = u16(B, p), u16(B, p + 2)
    if h1 >> 11 != 0x1E or (h2 >> 11) not in (0x1F, 0x1D):
        return None
    off = ((h1 & 0x7FF) << 12) | ((h2 & 0x7FF) << 1)
    if off & 0x400000:
        off -= 0x800000
    t = ram + p + 4 + off
    if h2 >> 11 == 0x1D:
        return ('arm', t & ~3)
    return t


def bl(src, dst):
    off = dst - (src + 4)
    if not -0x400000 <= off < 0x400000 or off & 1:
        raise SystemExit('bl out of range %08X -> %08X' % (src, dst))
    off >>= 1
    return struct.pack('<HH', 0xF000 | ((off >> 11) & 0x7FF), 0xF800 | (off & 0x7FF))


def bls(B, ram, start, end):
    out = []
    p = start - ram
    while p < end - ram:
        t = bl_target(B, p, ram)
        if t is not None:
            out.append((ram + p, t))
            p += 4
        else:
            p += 2
    return out


def body_bls(B, ram, fn, limit=0x200):
    """BLs of a Thumb function from its start to its first pop {..., pc} (or bx lr)."""
    out = []
    p = (fn & ~1) - ram
    end = p + limit
    while p < end:
        h = u16(B, p)
        t = bl_target(B, p, ram)
        if t is not None:
            out.append((ram + p, t))
            p += 4
            continue
        if h >> 8 == 0xBD or (h & 0xFF87) == 0x4700:
            return out
        p += 2
    raise SystemExit('function 0x%08X: no return within 0x%X bytes' % (fn, limit))


def callers(B, ram, t):
    return [ram + p for p in range(0, len(B) - 3, 2) if bl_target(B, p, ram) == t]


def prev_has(B, ram, site, n, pred):
    o = site - ram
    return any(pred(u16(B, q)) for q in range(max(0, o - n), o, 2))


def find_g4(A, ram, wrapper):
    """Trainer party builder (Pt TrainerData_BuildParty / HGSS CreateNPCTrainerParty / DP equivalent):
    the BL to the trainer-party read wrapper, the four BLs to Pokemon_InitWith (8 args: [sp,#12] = OT id),
    Pokemon_SetValue and Pokemon_CalcLevelAndStats from Pokemon_InitWith's own body."""
    cs = callers(A, ram, wrapper)
    if len(cs) != 1:
        raise SystemExit('trainer-party wrapper 0x%08X has %d callers' % (wrapper, len(cs)))
    load = cs[0]
    win = bls(A, ram, load + 4, load + 0x500)
    cnt = {}
    for s, t in win:
        if isinstance(t, int) and prev_has(A, ram, s, 0x18, lambda h: (h & 0xF8FF) == 0x9003):
            cnt.setdefault(t, []).append(s)
    cand = [(t, ss) for t, ss in cnt.items() if len(ss) == 4]
    if len(cand) != 1:
        raise SystemExit('Pokemon_InitWith call sites: %s' % [(hex(t), len(ss)) for t, ss in cnt.items()])
    init, sites = cand[0]
    body = body_bls(A, ram, init)
    tg = [t for s, t in body]
    sv = [t for t in set(tg) if isinstance(t, int) and tg.count(t) >= 3]
    if len(sv) != 1 or not isinstance(tg[-1], int) or tg[-1] == sv[0]:
        raise SystemExit('Pokemon_InitWith body not as expected: %s' % [hex(t) if isinstance(t, int) else t for t in tg])
    setv, calc = sv[0], tg[-1]
    fsites = [s for s, t in win if t == setv and prev_has(A, ram, s, 8, lambda h: h in (0x2170, 0x2106))]
    if not fsites:
        raise SystemExit('no SetValue(MON_DATA_FORM or HELD_ITEM) call next to the builder: SetValue 0x%08X unconfirmed' % setv)
    return dict(load=load, wrapper=wrapper, init=init, init_sites=sorted(sites), setvalue=setv, calcstats=calc,
                form_sites=fsites)


def find_g5(A, ram, wrapper):
    """TrainerUtil_LoadParty: the BL to TrainerData_ReadParty, the four BLs to TrainerUtil_SetupPkm (which ends with
    PokeParty_SetNature(pkm, pid-derived), itself PokeParty_SetParam(pkm, 0x70, n) + PokeParty_RecalcStats)."""
    cs = callers(A, ram, wrapper)
    if len(cs) != 1:
        raise SystemExit('TrainerData_ReadParty 0x%08X has %d callers' % (wrapper, len(cs)))
    load = cs[0]
    win = bls(A, ram, load + 4, load + 0x500)
    cnt = {}
    for s, t in win:
        if isinstance(t, int):
            cnt.setdefault(t, []).append(s)
    found = []
    for t, ss in cnt.items():
        if len(ss) != 4:
            continue
        try:
            body = body_bls(A, ram, t, 0x100)
        except SystemExit:
            continue
        if not body or not isinstance(body[-1][1], int):
            continue
        sn = body[-1][1]
        try:
            nb = body_bls(A, ram, sn, 0x40)
        except SystemExit:
            continue
        if len(nb) == 2 and all(isinstance(x[1], int) for x in nb) and prev_has(A, ram, nb[0][0], 8, lambda h: h == 0x2170):
            found.append(dict(setup=t, setup_sites=sorted(ss), setnature=sn, setparam=nb[0][1], recalc=nb[1][1]))
    if len(found) != 1:
        raise SystemExit('TrainerUtil_SetupPkm: %d candidates' % len(found))
    r = found[0]
    r.update(load=load, wrapper=wrapper)
    return r
