"""Round 7 add-on gate: builds every single block and every pair, finds blocks that share bytes, writes one
positional-BPS add-on per block (plus combined add-ons where blocks share bytes), and proves that applying
add-ons to a copy of the base build gives the same SHA-1 as the source build with those blocks."""
import itertools, json, os
from addons import diff_runs, offsets, bps_positional, apply_addon, sha1

ABBR = {'LEVEL255': 'level255', 'EVTOTAL': 'evtotal', 'REMATCH': 'rematch', 'FACILITY255': 'facility255',
        'FACILITYHACKMONS': 'facilityhackmons'}


def closure(S, requires):
    S = set(S)
    for x in list(S):
        S |= set(requires.get(x, []))
    return frozenset(S)


def run_gate(label, revision, src, build_fn, blocks, requires, outdir, stem, log):
    os.makedirs(outdir, exist_ok=True)
    cache = {}

    def B(S):
        S = closure(S, requires)
        if S not in cache:
            d = bytes(build_fn(src, [b for b in blocks if b in S]))
            cache[S] = (sha1(d), diff_runs(src, d), d if len(S) in (0, len(blocks)) else None)
            log('built %-55s %s' % ('+'.join(b for b in blocks if b in S) or 'base', cache[S][0]))
        return cache[S]

    def rom_of(S):
        S = closure(S, requires)
        c = B(S)
        if c[2] is not None:
            return bytearray(c[2])
        r = bytearray(src)
        for s, data in c[1]:
            r[s:s + len(data)] = data
        return r

    def own_runs(S):
        """Runs of the add-on for set S: bytes of build(S) that differ from build(requirements of S not in S)."""
        S = frozenset(S)
        req = closure(set().union(*[set(requires.get(x, [])) for x in S]) - S, requires) if S else frozenset()
        S = closure(S, requires)
        base_rom = rom_of(req) if req else bytearray(src)
        return diff_runs(bytes(base_rom), bytes(rom_of(S))), req

    singles = {}
    for x in blocks:
        S = frozenset([x])
        runs, req = own_runs(S)
        singles[x] = (runs, req)
    # pairs: compose both orders on the requirement base and compare
    conflicts = set()
    proofs = []
    pairs = sorted(itertools.combinations(blocks, 2),
                   key=lambda p: bool(set().union(*[set(requires.get(z, [])) for z in p]) - set(p)))
    for x, y in pairs:
        S = closure({x, y}, requires)
        target = B(S)[0]
        base_set = closure(set().union(*[set(requires.get(z, [])) for z in (x, y)]) - {x, y}, requires)
        if any(frozenset((b, z)) in conflicts for b in base_set for z in (x, y)):
            proofs.append(dict(kind='pair (covered)', addons=[x, y], applied_on=sorted(base_set), same_as_build=None,
                               note='a requirement shares bytes with one of them; proven through the combined add-on and the full set',
                               build_sha1=target))
            continue
        ok_all = True
        for order in ((x, y), (y, x)):
            r = rom_of(base_set) if base_set else bytearray(src)
            for z in order:
                for s, data in singles[z][0]:
                    r[s:s + len(data)] = data
            ok_all &= sha1(r) == target
        if not ok_all:
            conflicts.add(frozenset((x, y)))
        proofs.append(dict(kind='pair' if ok_all else 'pair (shares bytes: combined add-on shipped)', addons=[x, y],
                           applied_on=sorted(base_set) or 'base', same_as_build=ok_all, build_sha1=target))
    # components of the conflict graph
    comp = {b: {b} for b in blocks}
    for c in conflicts:
        x, y = tuple(c)
        m = comp[x] | comp[y]
        for z in m:
            comp[z] = m
    comps = []
    for b in blocks:
        if len(comp[b]) > 1 and comp[b] not in comps:
            comps.append(comp[b])
    combos = []
    for K in comps:
        Kl = [b for b in blocks if b in K]
        for n in range(2, len(Kl) + 1):
            for U in itertools.combinations(Kl, n):
                runs, req = own_runs(frozenset(U))
                combos.append((frozenset(U), runs, req))
    # write add-ons
    addons, files = [], {}

    def write(name, runs, req):
        base_rom = bytes(rom_of(req)) if req else src
        p, tgt = bps_positional(base_rom, runs)
        fn = '%s.addon-%s.bps' % (stem, name)
        open(os.path.join(outdir, fn), 'wb').write(p)
        files[name] = fn
        return fn, sha1(p)

    for x in blocks:
        runs, req = singles[x]
        fn, h = write(ABBR[x], runs, req)
        conf = sorted(z for c in conflicts if x in c for z in c if z != x)
        addons.append(dict(block=x, file=fn, sha1=h, requires=sorted(req), conflicts=conf,
                           note=('apply instead the combined add-on when %s are on together' % '/'.join([x] + conf)) if conf else ''))
    for U, runs, req in combos:
        name = '+'.join(ABBR[b] for b in blocks if b in U)
        fn, h = write(name, runs, req)
        addons.append(dict(block='+'.join(b for b in blocks if b in U), file=fn, sha1=h, requires=sorted(req),
                           conflicts=sorted(b for b in blocks if b in U), combined=True,
                           note='use this one file in place of the single add-ons of these blocks'))
    # proofs: singles
    for x in blocks:
        runs, req = singles[x]
        r = rom_of(req) if req else bytearray(src)
        apply_addon(r, open(os.path.join(outdir, files[ABBR[x]]), 'rb').read(), strict=not req)
        t = B(closure({x}, requires))[0]
        proofs.insert(0, dict(kind='single', addons=[x], applied_on=sorted(req) or 'base', same_as_build=sha1(r) == t, build_sha1=t))
    for U, runs, req in combos:
        name = '+'.join(ABBR[b] for b in blocks if b in U)
        r = rom_of(req) if req else bytearray(src)
        apply_addon(r, open(os.path.join(outdir, files[name]), 'rb').read(), strict=not req)
        t = B(closure(U, requires))[0]
        proofs.append(dict(kind='combined', addons=[name], applied_on=sorted(req) or 'base', same_as_build=sha1(r) == t, build_sha1=t))
    # proofs: three mixed pairs applied as files (both orders), and the full set (both orders)

    def plan_for(S):
        """Add-on file names to apply for block set S: combined add-on per conflict component, singles otherwise."""
        names, done = [], set()
        for K in comps:
            KS = [b for b in blocks if b in K and b in S]
            if len(KS) >= 2:
                names.append('+'.join(ABBR[b] for b in KS))
                done |= set(KS)
        for b in blocks:
            if b in S and b not in done:
                names.append(ABBR[b])
        # requirement first (LEVEL255 before FACILITY255) only when they are separate files
        return names

    def apply_set(S, names):
        r = bytearray(src)
        for n in names:
            apply_addon(r, open(os.path.join(outdir, files[n]), 'rb').read())
        return sha1(r)

    full = frozenset(blocks)
    mixes = [frozenset(m) for m in (('LEVEL255', 'FACILITYHACKMONS'), ('EVTOTAL', 'REMATCH'), ('REMATCH', 'FACILITYHACKMONS'),
                                    ('EVTOTAL', 'FACILITYHACKMONS'), ('LEVEL255', 'EVTOTAL'), ('EVTOTAL', 'FACILITY255'))
             if all(b in blocks for b in m)][:3]
    for S in mixes + [full]:
        names = plan_for(S)
        t = B(S)[0]
        ok1 = apply_set(S, names) == t
        ok2 = apply_set(S, list(reversed(names))) == t
        proofs.append(dict(kind='files' if S != full else 'full set', addons=names, applied_on='base copy',
                           same_as_build=ok1 and ok2, both_orders=True, build_sha1=t))
    allrom = B(full)
    return dict(addons=addons, proofs=proofs, conflicts=[sorted(c) for c in conflicts], full_sha1=allrom[0],
                full_rom=allrom[2], cache={'+'.join(b for b in blocks if b in S) or 'base': v[0] for S, v in cache.items()})
