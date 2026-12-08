import copy, struct

KINDS = [('grass', 12), ('swarm', 2), ('day', 2), ('night', 2), ('radar', 4), ('forms', 5), ('unown', 1), ('ruby', 2),
         ('sapphire', 2), ('emerald', 2), ('firered', 2), ('leafgreen', 2)]
WATER = ['surf', 'unused', 'old', 'good', 'super']
LISTS = ['grass', 'swarm', 'day', 'night', 'radar', 'ruby', 'sapphire', 'emerald', 'firered', 'leafgreen', 'surf', 'old', 'good', 'super']
PRIO = ['grass', 'day', 'night', 'surf', 'old', 'good', 'super', 'swarm', 'radar', 'ruby', 'sapphire', 'emerald', 'firered', 'leafgreen']
GRASS_SLOT = {'swarm': [0, 1], 'day': [2, 3], 'night': [2, 3], 'radar': [4, 5, 10, 11], 'ruby': [8, 9], 'sapphire': [8, 9],
              'emerald': [8, 9], 'firered': [8, 9], 'leafgreen': [8, 9]}


def parse(b):
    d = {'grass_rate': struct.unpack_from('<i', b, 0)[0]}
    o = 4
    d['grass'] = [struct.unpack_from('<bxxxi', b, o + 8 * i) for i in range(12)]
    o += 96
    for k, n in KINDS[1:]:
        d[k] = list(struct.unpack_from('<%di' % n, b, o))
        o += 4 * n
    for w in WATER:
        d[w + '_rate'] = struct.unpack_from('<i', b, o)[0]
        o += 4
        d[w] = [struct.unpack_from('<bbxxi', b, o + 8 * i) for i in range(5)]
        o += 40
    if o != len(b) or len(b) != 0x1A8:
        raise SystemExit('encounter record size %X' % len(b))
    return d


def build(d):
    b = bytearray(struct.pack('<i', d['grass_rate']))
    for lv, s in d['grass']:
        b += struct.pack('<bxxxi', lv, s)
    for k, n in KINDS[1:]:
        b += struct.pack('<%di' % n, *d[k])
    for w in WATER:
        b += struct.pack('<i', d[w + '_rate'])
        for mx, mn, s in d[w]:
            b += struct.pack('<bbxxi', mx, mn, s)
    return bytes(b)


def sp(e):
    return e[-1] if isinstance(e, tuple) else e


def species_of(d):
    return {sp(e) for k in LISTS for e in d[k] if sp(e)}


def wild(tabs, extra):
    s = set(x for x in extra if x)
    for t in tabs:
        s |= species_of(t)
    return s


def place(target, excl, pairs, relax=None, extra=()):
    out = copy.deepcopy(target)
    recs = []
    for ti, srcs in pairs:
        T = out[ti]
        for L in PRIO:
            for ver, si, S in srcs:
                for i, e in enumerate(S[L]):
                    s = sp(e)
                    if excl.get(s) != ver:
                        continue
                    own = sp(T[L][i])
                    if own == s or own in excl:
                        continue
                    if L == 'grass' or L in GRASS_SLOT:
                        if T['grass_rate'] == 0:
                            continue
                    elif T[L + '_rate'] == 0:
                        continue
                    if L in GRASS_SLOT and T['grass'][GRASS_SLOT[L][i]][0] != S['grass'][GRASS_SLOT[L][i]][0]:
                        continue
                    if own and own not in [sp(x) for j, x in enumerate(T[L]) if j != i]:
                        if relax is None or s not in relax:
                            continue
                        if sum(1 for t in out for LL in LISTS for x in t[LL] if sp(x) == own) <= 1 and own not in extra:
                            continue
                    T[L][i] = e
                    recs.append(dict(table=ti, list=L, index=i, species=s, origin=ver, replaced=own, src_table=si,
                                     relaxed=relax is not None))
    return out, recs


def plan(target, excl, pairs, extra):
    out, recs = place(target, excl, pairs)
    miss = set(excl) - {r['species'] for r in recs}
    if miss:
        out, more = place(out, excl, pairs, relax=miss, extra=set(extra))
        recs += more
    lost = wild(target, ()) - wild(out, ())
    if lost - set(extra):
        raise SystemExit('own species leave the wild: %s' % sorted(lost - set(extra)))
    return out, recs, sorted(set(excl) - {r['species'] for r in recs}), sorted(lost)
