#!/usr/bin/env python3
STEPS = [
    "UNNERF",
    "PIECES",
    "LEVEL255",
    "EVTOTAL",
    "REMATCH",
    "FACILITY255",
    "FACILITYHACKMONS",
    "POSTCREATE",
    "GYMTEAMS",
    "GYMTEAMS_ALTS",
    "PCEVENTS",
]

import hashlib, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDERS = os.path.join(HERE, '..')
PG = os.path.join(BUILDERS, 'postgame')
ROOT = os.path.join(BUILDERS, '..', '..', '..')
SHARED = os.path.join(BUILDERS, '..', '..', 'shared')
UH = os.environ.get('UNNERF_HACKS', '/home/gyarados/AI/Games/Pokemon/Pokemon ROMs/Unnerfed Hacks/')
BLOCK_STEPS = ["LEVEL255", "EVTOTAL", "REMATCH", "FACILITY255", "FACILITYHACKMONS"]

HACKS = {
    'frp': dict(gen=4, plain='9fe37a855782265c8567d5d19aebe6a8ebae9bd6', gym='platinum', pce=True,
                unnerf=('script', os.path.join(ROOT, 'hacks', 'gen4_platinum', 'frp-2.0', 'frp_unnerf.py'),
                        '2202d71070369c53099639fd6ef6c201b7f26bde'),
                alts={261: [981, 982, 983], 262: [984, 985, 986], 263: [987, 988, 989], 264: [990, 991, 992],
                      267: [993, 994, 995]}),
    'bb2r': dict(gen=5, pce=True, plain='3a51c56e46280edc9bac1c30d0d1ab899b760076', gym='black2',
                 unnerf=('rom', UH + 'Pokemon Black 2 Redux Complete (v1.4.1) [Un-Nerf].nds',
                         'f29ab681b6930d2b61b77e1073dde4d6a849ec97')),
    'bb2r-evless': dict(gen=5, pce=True, plain='4e7401bc9cc5564f7d7d3d9e6da184b54601fc6d', gym='black2',
                        unnerf=('rom', UH + 'Pokemon Black 2 Redux Complete EVless (v1.4.1) [Un-Nerf].nds',
                                '61bdf9d88d9126450b85c0dc32719b4a6b83bb62')),
    'vw2r': dict(gen=5, pce=True, plain='5019476ed4241cfaa66306424a9ba5fd5bd1b053', gym='white2',
                 unnerf=('rom', UH + 'Pokemon Volt White 2 Redux Complete (v1.4.1) [Un-Nerf].nds',
                         '5d9898d237f03cca4d10dc6f956fefc189a759cf')),
    'vw2r-evless': dict(gen=5, pce=True, plain='9cb100024fc19c0e932eac4a4b67b7beccdabb46', gym='white2',
                        unnerf=('rom', UH + 'Pokemon Volt White 2 Redux Complete EVless (v1.4.1) [Un-Nerf].nds',
                                '218ef32b2fbaa852db199f03a8a71b3a0286fdc6')),
    'ohg': dict(gen='ohg', plain='a54a647599d59ed0060dfc4375c289d6e041318a', gym=None),
}


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def unnerf(key, plain, work):
    kind, path, want = HACKS[key]['unnerf']
    if kind == 'script':
        p = os.path.join(work, 'plain.nds')
        o = os.path.join(work, 'unnerf.nds')
        open(p, 'wb').write(plain)
        if os.path.exists(o):
            os.remove(o)
        subprocess.check_call([sys.executable, path, p, '--out', o])
        out = open(o, 'rb').read()
    else:
        out = open(path, 'rb').read()
    if sha1(out) != want:
        raise SystemExit('%s: Un-Nerf build %s, expected %s' % (key, sha1(out), want))
    return out


def pieces(key, rom):
    sys.path.insert(0, os.path.join(PG, 'r8c-hacks45'))
    if HACKS[key]['gen'] == 4:
        import r8c_base4 as RB
        out, rep = RB.build(rom, list(RB.PIECES))
    else:
        import r8c_base5 as RB
        out, rep = RB.build(rom, list(RB.PIECES))
    return out


def blocks(key, rom, blks, postcreate, work):
    g = HACKS[key]['gen']
    sys.path.insert(0, os.path.join(PG, 'r2-rematch-g45-l2'))
    sys.path.insert(0, os.path.join(PG, 'hacks-gen45-live'))
    sys.path.insert(0, os.path.join(PG, 'hacks-gen45-live', 'gen%d' % g))
    import pc45
    pc45.POSTCREATE = postcreate
    if g == 4:
        import live_hack4 as LV
        pc45.install_g4(LV, work)
    else:
        import live_hack5 as LV
        pc45.install_g5(LV, work)
    if hasattr(LV, 'R8'):
        LV.R8.HERE = work
    LV.B7.HERE = work
    LV.TABLES = os.path.join(work, 'tables')
    hk = key + '+pieces' if 'PIECES' in STEPS else key
    d, info = LV.build(rom, blks, hk, 'LIVE')
    return bytes(d)


def gymteams(key, rom, work):
    i = os.path.join(work, 'pre-gym.nds')
    o = os.path.join(work, 'gym.nds')
    open(i, 'wb').write(rom)
    if os.path.exists(o):
        os.remove(o)
    rc = subprocess.call([sys.executable, os.path.join(SHARED, 'gymteams', 'apply.py'), HACKS[key]['gym'], i, o])
    if rc:
        raise SystemExit('%s: gym team writer exit %d' % (key, rc))
    return open(o, 'rb').read()


def gym_keep(key, rom, pre, n0):
    if HACKS[key]['gen'] != 5:
        return rom
    sys.path.insert(0, os.path.join(PG, 'gen5', 'bcaps'))
    import gen5_postgame as G5
    a, b = G5.Rom(bytearray(rom)), G5.Rom(bytearray(pre))
    for path in ('a/0/9/1', 'a/0/9/2'):
        F, fm, fv = G5.narc_parse(a.file(path))
        P, _, _ = G5.narc_parse(b.file(path))
        if len(F) != len(P):
            raise SystemExit('%s: %s changed length' % (key, path))
        F = [bytes(f) for f in F[:n0]] + [bytes(p) for p in P[n0:]]
        a.replace_file(path, G5.narc_build(F, fm, fv))
    print('kept REMATCH trainers %d-%d as built' % (n0, len(P) - 1))
    return bytes(a.d)


def trainer_count(key, rom):
    if HACKS[key]['gen'] != 5:
        return None
    sys.path.insert(0, os.path.join(PG, 'gen5', 'bcaps'))
    import gen5_postgame as G5
    return len(G5.narc_parse(G5.Rom(bytearray(rom)).file('a/0/9/1'))[0])


def gym_alts(key, rom):
    alts = HACKS[key].get('alts')
    if not alts:
        return rom
    sys.path.insert(0, os.path.join(SHARED, 'gymteams', 'writers'))
    sys.path.insert(0, os.path.join(PG, 'blocks7-gen4', 'tools'))
    import g4lib
    import gen4 as W
    W.G = g4lib
    d = bytearray(rom)
    fmt, ftd, ftp, leaders = W.game(d)
    trd = g4lib.Narc(g4lib.read_file(d, ftd))
    trp = g4lib.Narc(g4lib.read_file(d, ftp))
    for tid, copies in sorted(alts.items()):
        for c in copies:
            if trd.files[c][1] != trd.files[tid][1]:
                raise SystemExit('%s: trainer %d is not the class of trainer %d' % (key, c, tid))
            trd.files[c] = trd.files[tid]
            trp.files[c] = trp.files[tid]
            print('alt trainer %d = trainer %d' % (c, tid))
    W.put(d, ftd, trd.build())
    W.put(d, ftp, trp.build())
    g4lib.fix_header_crc(d)
    return bytes(d)


def pcevents(key, rom, work):
    g = HACKS[key]['gen']
    i = os.path.join(work, 'pre-pce.nds')
    open(i, 'wb').write(rom)
    if g == 4:
        o = os.path.join(work, 'pce.nds')
        if os.path.exists(o):
            os.remove(o)
        pkl = os.environ.get('PCE_PKL', os.path.join(ROOT, 'PKHaX', 'PKHeX.Core', 'Resources', 'legality', 'mgdb', 'wc4.pkl'))
        cmd = [sys.executable, os.path.join(BUILDERS, 'pcevents4', 'build_pce4.py'), i, '--out', o, '--pkl', pkl, '--lang', 'ENG',
               '--table-out', os.path.join(work, 'pce.tsv')]
        if os.environ.get('PCE_EVENTS'):
            cmd += ['--events', os.environ['PCE_EVENTS']]
        subprocess.check_call(cmd)
        return open(o, 'rb').read()
    game = {'black2': 'b2us', 'white2': 'w2us'}[HACKS[key]['gym']]
    pd = os.path.join(work, 'pce')
    pgf = os.environ.get('PCE_PGF', os.path.join(ROOT, 'PKHaX', 'PKHeX.Core', 'Resources', 'legality', 'mgdb', 'pgf.pkl'))
    tsv = os.path.join(os.environ.get('PCE_EVENTS', '/home/gyarados/AI/is2l-cloud/results-logs/v105/events'), 'events-black2-white2.tsv')
    subprocess.check_call(['sh', os.path.join(BUILDERS, 'pcevents-gen5', 'build.sh'), pd, i, tsv], env=dict(os.environ, GAME=game, PGF=pgf))
    return open(os.path.join(pd, game + '-release.nds'), 'rb').read()


def main():
    if len(sys.argv) != 5 or sys.argv[1] not in HACKS:
        raise SystemExit('usage: hacks.py <%s> <plain hack ROM> <work dir> <out ROM>' % '|'.join(HACKS))
    key, src, work, out = sys.argv[1:]
    if os.path.exists(out):
        raise SystemExit('refusing to overwrite %s' % out)
    os.makedirs(work, exist_ok=True)
    rom = open(src, 'rb').read()
    if sha1(rom) != HACKS[key]['plain']:
        raise SystemExit('%s: plain ROM %s, expected %s' % (key, sha1(rom), HACKS[key]['plain']))
    print('plain', sha1(rom))
    if HACKS[key]['gen'] == 'ohg':
        sys.path.insert(0, os.path.join(PG, 'ohg-q16'))
        import ohg_caps as O
        blks = [b for b in O.BLOCKS if b in STEPS]
        os.makedirs(os.path.join(work, 'build'), exist_ok=True)
        rom, plan, info = O.build(rom, blks, os.path.join(work, 'build'))
        rom = bytes(rom)
        print(','.join(blks), sha1(rom))
        open(out, 'wb').write(rom)
        print('final', sha1(rom), len(rom))
        return
    if 'UNNERF' in STEPS:
        rom = unnerf(key, rom, work)
        print('UNNERF', sha1(rom))
    if 'PIECES' in STEPS:
        rom = pieces(key, rom)
        print('PIECES', sha1(rom))
    n0 = trainer_count(key, rom)
    blks = [b for b in BLOCK_STEPS if b in STEPS]
    if blks:
        rom = blocks(key, rom, blks, 'POSTCREATE' in STEPS, os.path.join(work, 'build'))
        print(','.join(blks), sha1(rom))
    if 'GYMTEAMS' in STEPS:
        pre = rom
        rom = gymteams(key, rom, work)
        rom = gym_keep(key, rom, pre, n0)
        print('GYMTEAMS', sha1(rom))
    if 'GYMTEAMS_ALTS' in STEPS:
        rom = gym_alts(key, rom)
        print('GYMTEAMS_ALTS', sha1(rom))
    if 'PCEVENTS' in STEPS and HACKS[key].get('pce'):
        rom = pcevents(key, rom, work)
        print('PCEVENTS', sha1(rom))
    open(out, 'wb').write(rom)
    print('final', sha1(rom), len(rom))


if __name__ == '__main__':
    main()
