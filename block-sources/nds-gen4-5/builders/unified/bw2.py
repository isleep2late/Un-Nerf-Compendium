#!/usr/bin/env python3
"""Black 2 / White 2 UNC default, built in one pass from the clean dumps.

    python3 bw2.py black2|white2 <own clean dump> <other version's clean dump> <out.nds> --tsv events-black2-white2.tsv [--work DIR] [--python VENV_PY]

STEPS runs in order; drop a line to leave that feature out.
"""
import argparse, hashlib, json, os, shutil, struct, subprocess, sys

STEPS = [
    "UNNERF_POKESTAR",
    "CATCH_EVERY",
    "TAKE_ALL",
    "POSTGAME",
    "OTHERLEGEND",
    "PCEVENTS",
    "LEVEL255",
    "EVTOTAL",
    "REMATCH",
    "FACILITY255",
    "FACILITYHACKMONS",
    "GYMTEAMS",
]

LIVE_BLOCKS = ["LEVEL255", "EVTOTAL", "REMATCH", "FACILITY255", "FACILITYHACKMONS"]
PCEVENT_SPECIES = ["Genesect", "Meloetta", "Keldeo"]
KEEP_OVERLAYS = "36,166,330"

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.abspath(os.path.join(HERE, '..'))
BS = os.path.abspath(os.path.join(B, '..', '..'))
REPO = os.path.abspath(os.path.join(BS, '..'))
PGF_DEFAULT = os.path.join(REPO, 'PKHaX', 'PKHeX.Core', 'Resources', 'legality', 'mgdb', 'pgf.pkl')
GAME = {'black2': ('b2us', 'white2'), 'white2': ('w2us', 'black2')}


def sha1(p):
    return hashlib.sha1(open(p, 'rb').read()).hexdigest()


def run(cmd, env=None, log=None):
    print('+', ' '.join(cmd), flush=True)
    r = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if log:
        open(log, 'a').write('+ %s\n%s\n' % (' '.join(cmd), r.stdout))
    if r.returncode:
        sys.stdout.write(r.stdout[-4000:])
        raise SystemExit('step failed: %s' % cmd[1] if len(cmd) > 1 else cmd[0])
    return r.stdout


def layout(path):
    d = open(path, 'rb').read()
    fo, fs = struct.unpack_from('<II', d, 0x48)
    twl = struct.unpack_from('<I', d, 0x1C0)[0] if d[0x12] & 2 else 0
    ends = [struct.unpack_from('<II', d, fo + 8 * i) for i in range(fs // 8)]
    past = [i for i, (s, e) in enumerate(ends) if e > s and twl and e > twl]
    if past:
        raise SystemExit('files past the DSi area start: %s' % past)
    top = max([e for s, e in ends] + [struct.unpack_from('<I', d, 0x80)[0]])
    free = 0x11800000 - top
    if free < 0x180000:
        raise SystemExit('only %d bytes free below 0x11800000' % free)
    return free


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('game', choices=sorted(GAME))
    ap.add_argument('clean')
    ap.add_argument('other_clean')
    ap.add_argument('out')
    ap.add_argument('--work')
    ap.add_argument('--python', default=sys.executable)
    ap.add_argument('--tsv', required=True)
    ap.add_argument('--pgf', default=PGF_DEFAULT)
    ap.add_argument('--repo', default=REPO)
    a = ap.parse_args()
    code, other = GAME[a.game]
    work = os.path.abspath(a.work or a.out + '.work')
    os.makedirs(work, exist_ok=True)
    log = os.path.join(work, 'build.log')
    open(log, 'w').close()
    cur = os.path.abspath(a.clean)
    trail = [('CLEAN', sha1(cur))]
    n = 0

    def nxt(tag):
        nonlocal n
        n += 1
        return os.path.join(work, '%02d-%s.nds' % (n, tag))

    if 'UNNERF_POKESTAR' in STEPS:
        o = nxt('unnerf')
        run([a.python, os.path.join(a.repo, 'gen5_bw2', 'bw2_nobanlist.py'), cur, '--out', o], log=log)
        cur = o
        trail.append(('UNNERF_POKESTAR', sha1(cur)))
    if 'CATCH_EVERY' in STEPS:
        o = nxt('catch')
        run([sys.executable, '-I', os.path.join(B, 'exclusives-gen5', 'exclusives5.py'), a.game, a.clean, a.other_clean, cur, o,
             os.path.join(work, 'catch-every.json')], log=log)
        cur = o
        trail.append(('CATCH_EVERY', sha1(cur)))
    if 'TAKE_ALL' in STEPS:
        o = nxt('takeall')
        run([sys.executable, '-I', os.path.join(B, 'takeall-gen5', 'takeall5.py'), cur, o, os.path.join(work, 'takeall.json')], log=log)
        cur = o
        trail.append(('TAKE_ALL', sha1(cur)))
    if 'POSTGAME' in STEPS:
        o = nxt('postgame')
        skip = []
        if 'PCEVENTS' in STEPS:
            for s in PCEVENT_SPECIES:
                skip += ['--skip-placement', s]
        run([sys.executable, '-I', os.path.join(B, 'postgame', 'gen5', 'gen5_postgame.py'), cur, '--out', o, '--no-choices',
             '--report', os.path.join(work, 'postgame.json')] + skip, log=log)
        cur = o
        trail.append(('POSTGAME', sha1(cur)))
    if 'OTHERLEGEND' in STEPS:
        o = nxt('otherlegend')
        run([sys.executable, '-I', os.path.join(B, 'exclusives-gen5', 'other_legend5.py'), cur, o, '--report',
             os.path.join(work, 'otherlegend.json')], log=log)
        cur = o
        trail.append(('OTHERLEGEND', sha1(cur)))
    if 'PCEVENTS' in STEPS:
        pd = os.path.join(work, 'pcevents')
        env = dict(os.environ, GAME=code, PGF=a.pgf)
        tsv = a.tsv
        other = os.path.join(os.path.dirname(tsv), 'events-black-white.tsv')
        if ',' not in tsv and os.path.exists(other) and os.path.abspath(other) != os.path.abspath(tsv):
            tsv += ',' + other
        run(['sh', os.path.join(B, 'pcevents-gen5', 'build.sh'), pd, cur, tsv], env=env, log=log)
        o = nxt('pcevents')
        shutil.copyfile(os.path.join(pd, code + '-release.nds'), o)
        cur = o
        trail.append(('PCEVENTS', sha1(cur)))
    blocks = [s for s in LIVE_BLOCKS if s in STEPS]
    if blocks:
        o = nxt('blocks')
        run([sys.executable, os.path.join(B, 'postgame', 'w3-live45', 'gen5', 'live_gen5.py'), cur, '--out', o,
             '--blocks', ','.join(blocks), '--source', 'LIVE'], env=dict(os.environ, CAPS_KEEP_OVERLAYS=KEEP_OVERLAYS, E2_SHARE_TEXT='1'), log=log)
        cur = o
        trail.append((','.join(blocks), sha1(cur)))
    if 'GYMTEAMS' in STEPS:
        o = nxt('gymteams')
        run([sys.executable, os.path.join(BS, 'shared', 'gymteams', 'apply.py'), a.game, cur, o], log=log)
        cur = o
        trail.append(('GYMTEAMS', sha1(cur)))
    free = layout(cur)
    shutil.copyfile(cur, a.out)
    json.dump(dict(game=a.game, steps=STEPS, trail=trail, out_sha1=sha1(a.out), free_below_0x11800000=free), open(os.path.join(work, 'trail.json'), 'w'), indent=1)
    for t, h in trail:
        print(t, h)


if __name__ == '__main__':
    main()
