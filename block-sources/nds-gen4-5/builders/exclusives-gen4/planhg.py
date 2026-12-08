import copy, struct

TIMES = ['morn', 'day', 'nite']
WATER = [('surf', 0x64, 5), ('rock', 0x78, 2), ('old', 0x80, 5), ('good', 0x94, 5), ('super', 0xA8, 5)]
PRIO = ['morn', 'day', 'nite', 'surf', 'old', 'good', 'super', 'rock', 'hoenn', 'sinnoh']
SOUND_SLOT = [2, 4]


def parse(b):
    if len(b) != 0xC4:
        raise SystemExit('encounter record size %X' % len(b))
    d = {'rates': list(b[0:6]), 'levels': list(b[8:20])}
    for k, t in enumerate(TIMES):
        d[t] = list(struct.unpack_from('<12H', b, 0x14 + 24 * k))
    d['hoenn'] = list(struct.unpack_from('<2H', b, 0x5C))
    d['sinnoh'] = list(struct.unpack_from('<2H', b, 0x60))
    for n, o, c in WATER:
        d[n] = [struct.unpack_from('<BBH', b, o + 4 * i) for i in range(c)]
    d['swarm'] = list(struct.unpack_from('<4H', b, 0xBC))
    d['raw'] = bytes(b)
    return d


def slot_level(d, L, i):
    if L in TIMES:
        return d['levels'][i]
    if L in ('hoenn', 'sinnoh'):
        return d['levels'][SOUND_SLOT[i]]
    return None


def build(d):
    b = bytearray(d['raw'])
    for k, t in enumerate(TIMES):
        struct.pack_into('<12H', b, 0x14 + 24 * k, *d[t])
    for n, o, c in WATER:
        for i, (mn, mx, s) in enumerate(d[n]):
            struct.pack_into('<BBH', b, o + 4 * i, mn, mx, s)
    struct.pack_into('<2H', b, 0x5C, *d['hoenn'])
    struct.pack_into('<2H', b, 0x60, *d['sinnoh'])
    return bytes(b)


def species_of(d):
    s = set(d['hoenn'] + d['sinnoh'] + d['swarm'])
    for t in TIMES:
        s |= set(d[t])
    for n, o, c in WATER:
        s |= {e[2] for e in d[n]}
    s.discard(0)
    return s


def rate(d, L):
    if L in TIMES or L in ('hoenn', 'sinnoh'):
        return d['rates'][0]
    return d['rates'][1 + [n for n, o, c in WATER].index(L)]


def sp(e):
    return e[2] if isinstance(e, tuple) else e


def place(target, srcs_all, excl, relax=None, extra=()):
    out = copy.deepcopy(target)
    recs = []
    for ti in range(len(out)):
        T = out[ti]
        for L in PRIO:
            for ver, S in srcs_all:
                S = S[ti]
                for i, e in enumerate(S[L]):
                    s = sp(e)
                    if excl.get(s) != ver:
                        continue
                    own = sp(T[L][i])
                    if own == s or own in excl or rate(T, L) == 0:
                        continue
                    if slot_level(T, L, i) != slot_level(S, L, i):
                        continue
                    if own and own not in [sp(x) for j, x in enumerate(T[L]) if j != i]:
                        if relax is None or s not in relax:
                            continue
                        if sum(1 for t in out for x in species_list(t) if x == own) <= 1 and own not in extra:
                            continue
                    T[L][i] = e
                    recs.append(dict(table=ti, list=L, index=i, species=s, origin=ver, replaced=own, relaxed=relax is not None))
    return out, recs


def species_list(d):
    r = d['hoenn'] + d['sinnoh'] + d['swarm']
    for t in TIMES:
        r += d[t]
    for n, o, c in WATER:
        r += [e[2] for e in d[n]]
    return [x for x in r if x]


def wild(tabs, extra):
    s = set(x for x in extra if x)
    for t in tabs:
        s |= species_of(t)
    return s


def plan(target, srcs_all, excl, extra):
    out, recs = place(target, srcs_all, excl)
    miss = set(excl) - {r['species'] for r in recs}
    if miss:
        out, more = place(out, srcs_all, excl, relax=miss, extra=set(extra))
        recs += more
    lost = wild(target, ()) - wild(out, ())
    if lost - set(extra):
        raise SystemExit('own species leave the wild: %s' % sorted(lost - set(extra)))
    return out, recs, sorted(set(excl) - {r['species'] for r in recs}), sorted(lost)
